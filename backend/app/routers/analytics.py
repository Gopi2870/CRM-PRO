from collections import defaultdict
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, Query
from pymongo import DESCENDING
from pymongo.database import Database

from app.core.deps import get_db, require_permission
from app.utils.helpers import serialize_docs

router = APIRouter(prefix="/analytics", tags=["Analytics & Dashboard"])


@router.get("/dashboard")
def get_dashboard_metrics(
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    current_user: dict = Depends(require_permission("analytics:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    base_filter: dict = {"organization_id": org_id, "is_deleted": {"$ne": True}}
    if start_date or end_date:
        date_q: dict = {}
        if start_date:
            date_q["$gte"] = datetime.fromisoformat(start_date)
        if end_date:
            date_q["$lte"] = datetime.fromisoformat(end_date)
        base_filter["created_at"] = date_q

    total_customers = db.customers.count_documents(base_filter)
    total_businesses = db.business_records.count_documents({"organization_id": org_id})
    total_leads = db.leads.count_documents(base_filter)
    new_leads = db.leads.count_documents({**base_filter, "status": "New"})
    qualified_leads = db.leads.count_documents({**base_filter, "status": "Qualified"})
    interested_leads = db.leads.count_documents({**base_filter, "status": "Interested"})
    converted_leads = db.leads.count_documents({**base_filter, "status": "Converted"})

    total_calls = db.call_records.count_documents({"organization_id": org_id})
    successful_calls = db.call_records.count_documents({"organization_id": org_id, "status": "completed"})
    failed_calls = db.call_records.count_documents({"organization_id": org_id, "status": {"$in": ["failed", "no-answer"]}})
    pending_follow_ups = db.tasks.count_documents({**base_filter, "status": {"$ne": "Completed"}})

    deals = list(db.deals.find(base_filter))
    total_deals = len(deals)
    won_deals = [d for d in deals if d.get("stage") == "Won"]
    lost_deals = [d for d in deals if d.get("stage") == "Lost"]
    open_deals = [d for d in deals if d.get("stage") not in ("Won", "Lost")]

    total_revenue = round(sum(d.get("value", 0) for d in won_deals), 2)
    pipeline_value = round(sum(d.get("value", 0) for d in open_deals), 2)
    conversion_rate = round((converted_leads / total_leads * 100), 1) if total_leads > 0 else 0.0

    # Lead sources breakdown
    source_counts: dict = defaultdict(int)
    for lead in db.leads.find(base_filter, {"source": 1}):
        source_counts[lead.get("source") or "Unknown"] += 1
    lead_sources = [{"name": k, "value": v} for k, v in source_counts.items()]

    # Deals by stage
    stage_counts: dict = defaultdict(lambda: {"count": 0, "value": 0.0})
    for d in deals:
        st = d.get("stage", "Prospecting")
        stage_counts[st]["count"] += 1
        stage_counts[st]["value"] += d.get("value", 0)
    pipeline_stages = [
        {"stage": k, "count": v["count"], "value": round(v["value"], 2)}
        for k, v in stage_counts.items()
    ]

    # Upcoming tasks & recent activities
    upcoming_tasks = list(
        db.tasks.find({**base_filter, "status": {"$ne": "Completed"}}).sort("due_date", 1).limit(5)
    )
    recent_activities = list(
        db.activities.find({"organization_id": org_id}).sort("created_at", DESCENDING).limit(8)
    )
    open_tickets = db.tickets.count_documents({**base_filter, "status": {"$in": ["Open", "In Progress"]}})

    return {
        "kpis": {
            "total_customers": total_customers,
            "total_businesses": total_businesses,
            "total_leads": total_leads,
            "new_leads": new_leads,
            "qualified_leads": qualified_leads,
            "interested_leads": interested_leads,
            "total_calls": total_calls,
            "successful_calls": successful_calls,
            "failed_calls": failed_calls,
            "pending_follow_ups": pending_follow_ups,
            "total_deals": total_deals,
            "won_deals": len(won_deals),
            "lost_deals": len(lost_deals),
            "total_revenue": total_revenue,
            "pipeline_value": pipeline_value,
            "conversion_rate": conversion_rate,
            "open_tickets": open_tickets,
        },
        "lead_sources": lead_sources,
        "pipeline_stages": pipeline_stages,
        "upcoming_tasks": serialize_docs(upcoming_tasks),
        "recent_activities": serialize_docs(recent_activities),
    }


@router.get("/employees")
def get_employee_analytics(
    current_user: dict = Depends(require_permission("analytics:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    users = list(db.users.find({"organization_id": org_id}, {"full_name": 1, "role": 1}))
    items = []
    for u in users:
        uid = str(u["_id"])
        items.append({
            "employee_id": uid,
            "full_name": u.get("full_name"),
            "role": u.get("role"),
            "assigned_leads": db.leads.count_documents({"organization_id": org_id, "assigned_to": uid, "is_deleted": {"$ne": True}}),
            "won_deals": db.deals.count_documents({"organization_id": org_id, "assigned_to": uid, "stage": "Won", "is_deleted": {"$ne": True}}),
        })
    return {"items": items}


@router.get("/campaigns")
def get_campaign_analytics(
    current_user: dict = Depends(require_permission("analytics:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    camps = list(db.calling_campaigns.find({"organization_id": org_id}, {"name": 1, "status": 1}))
    items = []
    for c in camps:
        cid = str(c["_id"])
        items.append({
            "campaign_id": cid,
            "name": c.get("name"),
            "status": c.get("status"),
            "calls": db.call_records.count_documents({"organization_id": org_id, "campaign_id": cid}),
        })
    return {"items": items}


@router.get("/discovery")
def get_discovery_analytics(
    current_user: dict = Depends(require_permission("analytics:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    total = db.business_records.count_documents({"organization_id": org_id})
    verified = db.business_records.count_documents({"organization_id": org_id, "verification_status": "Verified"})
    promoted = db.business_records.count_documents({"organization_id": org_id, "converted_to_lead": True})
    return {"total_discovered": total, "verified": verified, "promoted_to_leads": promoted}
