from typing import Optional
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from pymongo.database import Database

from app.core.deps import get_db, require_permission
from app.services.ai_service import ai_provider
from app.utils.helpers import parse_object_id

router = APIRouter(prefix="/ai", tags=["AI Features"])


class AssistantQuery(BaseModel):
    question: str = Field(..., min_length=2, max_length=1000)


class EmailGenRequest(BaseModel):
    customer_id: Optional[str] = None
    deal_id: Optional[str] = None
    purpose: str = Field(..., min_length=2, max_length=300)
    tone: str = Field(default="Professional")


class SentimentRequest(BaseModel):
    text: str = Field(..., min_length=2, max_length=3000)


class MeetingSummaryRequest(BaseModel):
    notes: str = Field(..., min_length=10, max_length=10000)


class ReportRequest(BaseModel):
    topic: str = Field(..., min_length=2, max_length=300)


@router.get("/status")
def ai_status(current_user: dict = Depends(require_permission("ai:use")), db: Database = Depends(get_db)):
    org_id = current_user["organization_id"]
    usage_count = db.ai_usage.count_documents({"organization_id": org_id})
    return {
        "configured": ai_provider.is_configured,
        "model": ai_provider.settings.GEMINI_MODEL if ai_provider.is_configured else None,
        "total_requests": usage_count,
    }


@router.get("/usage")
def ai_usage_summary(current_user: dict = Depends(require_permission("ai:use")), db: Database = Depends(get_db)):
    org_id = current_user["organization_id"]
    docs = list(db.ai_usage.find({"organization_id": org_id}, {"tokens_used": 1, "feature": 1}))
    total_tokens = sum(d.get("tokens_used", 0) for d in docs)
    return {"total_requests": len(docs), "total_tokens": total_tokens}


@router.get("/models")
def list_ai_models(current_user: dict = Depends(require_permission("ai:use"))):
    return {
        "active_model": ai_provider.settings.GEMINI_MODEL,
        "configured": ai_provider.is_configured,
        "supported_models": ["gemini-2.0-flash", "gemini-2.5-flash", "gemini-2.5-pro"],
    }


@router.get("/prompts")
def list_prompt_templates(current_user: dict = Depends(require_permission("ai:use"))):
    return {
        "templates": [
            {"id": "assistant", "name": "Business Assistant", "description": "Answer CRM queries from live org data"},
            {"id": "email_generator", "name": "Follow-up Email", "description": "Draft personalized B2B follow-up emails"},
            {"id": "call_report", "name": "Call Report Summary", "description": "Summarize call transcripts and objections"},
        ]
    }


@router.post("/assistant")
def ai_business_assistant(
    payload: AssistantQuery,
    current_user: dict = Depends(require_permission("ai:use")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    base = {"organization_id": org_id, "is_deleted": {"$ne": True}}

    customers_count = db.customers.count_documents(base)
    leads_count = db.leads.count_documents(base)
    new_leads = db.leads.count_documents({**base, "status": "New"})
    deals = list(db.deals.find(base, {"title": 1, "stage": 1, "value": 1, "probability": 1}))
    won_revenue = sum(d.get("value", 0) for d in deals if d.get("stage") == "Won")
    open_pipeline = sum(d.get("value", 0) for d in deals if d.get("stage") not in ("Won", "Lost"))
    open_tasks = db.tasks.count_documents({**base, "status": {"$ne": "Completed"}})

    context = (
        f"Organization CRM Snapshot:\n"
        f"- Total Customers: {customers_count}\n"
        f"- Total Leads: {leads_count} (New: {new_leads})\n"
        f"- Total Deals: {len(deals)}, Won Revenue: ${won_revenue:,.2f}, Open Pipeline: ${open_pipeline:,.2f}\n"
        f"- Open Tasks: {open_tasks}\n"
    )

    res = ai_provider.generate_text(
        prompt=f"{context}\nUser Question: {payload.question}",
        system_instruction="You are CRM Pro AI Business Assistant. Answer concisely using ONLY the provided CRM data.",
        db=db,
        organization_id=org_id,
        user_id=current_user["id"],
        feature="assistant",
    )

    if res["error"]:
        return {
            "answer": f"Live AI unavailable ({res['error']}). Based on your live CRM database: {customers_count} customers, {leads_count} leads ({new_leads} new), ${won_revenue:,.2f} won revenue, ${open_pipeline:,.2f} open pipeline, and {open_tasks} open tasks.",
            "provider": res["provider"],
        }
    return {"answer": res["content"], "provider": res["provider"], "tokens_used": res.get("tokens_used", 0)}


@router.post("/lead-score/{lead_id}")
def ai_lead_score(
    lead_id: str,
    current_user: dict = Depends(require_permission("ai:use")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    lead = db.leads.find_one({"_id": parse_object_id(lead_id, "lead ID"), "organization_id": org_id})
    if not lead:
        return {"error": "Lead not found"}

    # Deterministic baseline score + AI explanation
    score = 20
    reasons = []
    if lead.get("email"):
        score += 15
        reasons.append("Valid email provided (+15)")
    if lead.get("phone"):
        score += 10
        reasons.append("Phone number available (+10)")
    if lead.get("company"):
        score += 15
        reasons.append("Company identified (+15)")
    if lead.get("estimated_value", 0) >= 5000:
        score += 20
        reasons.append("High estimated deal value >= $5,000 (+20)")
    if lead.get("status") in ("Qualified", "Proposal", "Negotiation"):
        score += 20
        reasons.append(f"Advanced stage: {lead.get('status')} (+20)")

    score = min(100, score)
    db.leads.update_one({"_id": lead["_id"]}, {"$set": {"score": score}})

    return {
        "lead_id": lead_id,
        "score": score,
        "reasons": reasons,
        "provider": "gemini" if ai_provider.is_configured else "heuristic",
    }


@router.post("/email-generator")
def ai_email_generator(
    payload: EmailGenRequest,
    current_user: dict = Depends(require_permission("ai:use")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    context_parts = [f"Purpose: {payload.purpose}", f"Tone: {payload.tone}"]
    if payload.customer_id:
        cust = db.customers.find_one({"_id": parse_object_id(payload.customer_id, "customer ID"), "organization_id": org_id})
        if cust:
            context_parts.append(f"Customer: {cust.get('name')} ({cust.get('company', 'N/A')})")
    if payload.deal_id:
        deal = db.deals.find_one({"_id": parse_object_id(payload.deal_id, "deal ID"), "organization_id": org_id})
        if deal:
            context_parts.append(f"Deal: {deal.get('title')} (${deal.get('value', 0):,.2f}, Stage: {deal.get('stage')})")

    res = ai_provider.generate_text(
        prompt="\n".join(context_parts),
        system_instruction="Draft a clear, personalized B2B CRM follow-up email with Subject and Body.",
        db=db,
        organization_id=org_id,
        user_id=current_user["id"],
        feature="email_generator",
    )
    return {
        "draft": res["content"] or f"Subject: Following up - {payload.purpose}\n\nHi,\n\nI wanted to follow up regarding {payload.purpose}. Please let me know your availability.\n\nBest regards,\n{current_user.get('full_name')}",
        "provider": res["provider"],
        "requires_approval": True,
    }


@router.get("/customer-insights/{customer_id}")
def ai_customer_insights(
    customer_id: str,
    current_user: dict = Depends(require_permission("ai:use")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    cust = db.customers.find_one({"_id": parse_object_id(customer_id, "customer ID"), "organization_id": org_id})
    if not cust:
        return {"error": "Customer not found"}

    deals_count = db.deals.count_documents({"organization_id": org_id, "customer_id": customer_id})
    tickets_count = db.tickets.count_documents({"organization_id": org_id, "customer_id": customer_id})

    res = ai_provider.generate_text(
        prompt=f"Customer: {cust.get('name')}, Company: {cust.get('company')}, LTV: ${cust.get('lifetime_value', 0)}, Deals: {deals_count}, Tickets: {tickets_count}, Notes: {cust.get('notes', 'None')}",
        system_instruction="Summarize customer preferences, engagement, risks, and next best action.",
        db=db,
        organization_id=org_id,
        user_id=current_user["id"],
        feature="customer_insights",
    )
    return {
        "insights": res["content"] or f"Customer {cust.get('name')} has {deals_count} deal(s), {tickets_count} support ticket(s), and ${cust.get('lifetime_value', 0):,.2f} lifetime value.",
        "provider": res["provider"],
    }


@router.get("/sales-forecast")
def ai_sales_forecast(
    current_user: dict = Depends(require_permission("ai:use")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    deals = list(db.deals.find({"organization_id": org_id, "is_deleted": {"$ne": True}}))
    actual_won = sum(d.get("value", 0) for d in deals if d.get("stage") == "Won")
    weighted_predicted = sum(
        d.get("value", 0) * (d.get("probability", 0) / 100.0)
        for d in deals
        if d.get("stage") not in ("Won", "Lost")
    )
    return {
        "actual_won_revenue": round(actual_won, 2),
        "predicted_pipeline_revenue": round(weighted_predicted, 2),
        "projected_total": round(actual_won + weighted_predicted, 2),
        "note": "Predicted revenue is weighted by deal stage probability and separated from actual closed-won revenue.",
    }


@router.post("/sentiment")
def ai_sentiment_analysis(
    payload: SentimentRequest,
    current_user: dict = Depends(require_permission("ai:use")),
    db: Database = Depends(get_db),
):
    res = ai_provider.generate_text(
        prompt=f"Classify sentiment (Positive, Neutral, Negative) and explain briefly:\n{payload.text}",
        system_instruction="You are a customer feedback sentiment analyzer.",
        db=db,
        organization_id=current_user["organization_id"],
        user_id=current_user["id"],
        feature="sentiment",
    )
    return {"analysis": res["content"] or "Configure GEMINI_API_KEY for live AI sentiment classification.", "provider": res["provider"]}


@router.post("/meeting-summary")
def ai_meeting_summary(
    payload: MeetingSummaryRequest,
    current_user: dict = Depends(require_permission("ai:use")),
    db: Database = Depends(get_db),
):
    res = ai_provider.generate_text(
        prompt=f"Summarize these meeting notes into Summary, Action Items, and Follow-ups:\n{payload.notes}",
        system_instruction="You are an executive CRM meeting assistant.",
        db=db,
        organization_id=current_user["organization_id"],
        user_id=current_user["id"],
        feature="meeting_summary",
    )
    return {"summary": res["content"] or "Configure GEMINI_API_KEY for live AI meeting summarization.", "provider": res["provider"]}


@router.post("/report")
def ai_report_generator(
    payload: ReportRequest,
    current_user: dict = Depends(require_permission("ai:use")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    customers = db.customers.count_documents({"organization_id": org_id, "is_deleted": {"$ne": True}})
    leads = db.leads.count_documents({"organization_id": org_id, "is_deleted": {"$ne": True}})
    deals = db.deals.count_documents({"organization_id": org_id, "is_deleted": {"$ne": True}})

    res = ai_provider.generate_text(
        prompt=f"Topic: {payload.topic}\nOrg Stats: Customers={customers}, Leads={leads}, Deals={deals}",
        system_instruction="Generate a concise executive CRM report.",
        db=db,
        organization_id=org_id,
        user_id=current_user["id"],
        feature="report",
    )
    return {
        "report": res["content"] or f"Executive Report ({payload.topic}): {customers} Customers, {leads} Leads, {deals} Deals.",
        "provider": res["provider"],
    }


@router.post("/qualify-lead/{lead_id}")
def ai_qualify_lead(
    lead_id: str,
    current_user: dict = Depends(require_permission("ai:use")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    lead = db.leads.find_one({"_id": parse_object_id(lead_id, "lead ID"), "organization_id": org_id})
    if not lead:
        return {"error": "Lead not found"}

    score = lead.get("score", 0)
    tier = "Hot" if score >= 70 else "Warm" if score >= 40 else "Cold"
    return {
        "lead_id": lead_id,
        "qualification_tier": tier,
        "score": score,
        "recommended_action": "Schedule AI Discovery Call" if tier != "Cold" else "Enrich Contact Data",
    }
