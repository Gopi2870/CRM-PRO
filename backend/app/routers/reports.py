import csv
import io
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from pymongo import DESCENDING
from pymongo.database import Database

from app.core.deps import get_db, require_permission
from app.services.ai_service import ai_provider
from app.utils.helpers import parse_object_id, serialize_doc, serialize_docs, utc_now

router = APIRouter(prefix="/reports", tags=["AI Call Reports"])


@router.get("/calls/summary")
def get_call_reports_summary(
    current_user: dict = Depends(require_permission("reports:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    total = db.call_reports.count_documents({"organization_id": org_id})
    interested = db.call_reports.count_documents({"organization_id": org_id, "outcome": "Interested"})
    return {"total_reports": total, "interested_count": interested}


@router.get("/calls")
def list_call_reports(
    outcome: Optional[str] = None,
    current_user: dict = Depends(require_permission("reports:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    query: dict = {"organization_id": org_id}
    if outcome:
        query["outcome"] = outcome
    docs = list(db.call_reports.find(query).sort("created_at", DESCENDING).limit(100))
    return {"items": serialize_docs(docs)}


@router.get("/calls/{report_id}")
def get_call_report(
    report_id: str,
    current_user: dict = Depends(require_permission("reports:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    oid = parse_object_id(report_id, "report ID")
    doc = db.call_reports.find_one({"_id": oid, "organization_id": org_id})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")
    return serialize_doc(doc)


@router.post("/calls/{call_id}/generate")
def generate_call_report(
    call_id: str,
    current_user: dict = Depends(require_permission("reports:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    call_oid = parse_object_id(call_id, "call ID")
    call = db.call_records.find_one({"_id": call_oid, "organization_id": org_id})
    if not call:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Call record not found")

    transcript_doc = db.call_transcripts.find_one({"organization_id": org_id, "call_id": call_id})
    transcript_text = transcript_doc.get("text", "") if transcript_doc else ""

    summary = "No transcript available for AI summarization."
    if transcript_text:
        ai_res = ai_provider.generate_text(
            prompt=f"Summarize this sales call transcript, classify sentiment (Positive/Neutral/Negative), and recommend next action:\n{transcript_text}",
            system_instruction="You are a B2B sales call analyst.",
            db=db,
            organization_id=org_id,
            user_id=current_user["id"],
            feature="call_report",
        )
        if ai_res["content"]:
            summary = ai_res["content"]

    now = utc_now()
    report_doc = {
        "organization_id": org_id,
        "call_id": call_id,
        "lead_id": call.get("lead_id"),
        "business_name": call.get("business_name"),
        "phone_number": call.get("phone_number"),
        "campaign_id": call.get("campaign_id"),
        "duration_seconds": call.get("duration_seconds", 0),
        "call_status": call.get("status"),
        "outcome": call.get("outcome") or "Follow-up Required",
        "transcript": transcript_text,
        "ai_summary": summary,
        "sentiment": "Neutral",
        "created_at": now,
    }
    res = db.call_reports.insert_one(report_doc)
    return serialize_doc(db.call_reports.find_one({"_id": res.inserted_id}))


@router.get("/calls/export/csv")
def export_call_reports_csv(
    current_user: dict = Depends(require_permission("reports:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    docs = list(db.call_reports.find({"organization_id": org_id}).sort("created_at", DESCENDING))

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Call ID", "Business Name", "Phone", "Duration (s)", "Status", "Outcome", "Sentiment", "AI Summary"])
    for d in docs:
        writer.writerow([
            d.get("call_id", ""),
            d.get("business_name", ""),
            d.get("phone_number", ""),
            d.get("duration_seconds", 0),
            d.get("call_status", ""),
            d.get("outcome", ""),
            d.get("sentiment", ""),
            d.get("ai_summary", ""),
        ])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=call_reports.csv"},
    )
