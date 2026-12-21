from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from pymongo import DESCENDING
from pymongo.database import Database

from app.core.deps import get_db, require_permission
from app.services.telephony_service import check_calling_eligibility, telephony_provider
from app.utils.helpers import log_audit, parse_object_id, serialize_doc, serialize_docs, utc_now

router = APIRouter(prefix="/calling", tags=["AI Voice Calling"])


class OutboundCallRequest(BaseModel):
    lead_id: str
    campaign_id: Optional[str] = None
    script: str = Field(default="Hello, this is an AI assistant calling on behalf of our business.")
    language: str = Field(default="en-IN")
    record_call: bool = True


class WebhookStatusPayload(BaseModel):
    provider_event_id: str
    call_id: str
    status: str  # initiated, ringing, answered, completed, failed, no-answer
    duration_seconds: int = 0
    outcome: Optional[str] = None


class WebhookRecordingPayload(BaseModel):
    provider_event_id: str
    call_id: str
    provider_recording_id: str
    storage_key: str
    duration_seconds: int = 0


@router.post("/initiate")
def initiate_outbound_call(
    payload: OutboundCallRequest,
    current_user: dict = Depends(require_permission("calling:create")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    lead_oid = parse_object_id(payload.lead_id, "lead ID")
    lead = db.leads.find_one({"_id": lead_oid, "organization_id": org_id, "is_deleted": {"$ne": True}})
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found")

    eligible, reason = check_calling_eligibility(db, org_id, lead)
    if not eligible:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Calling blocked: {reason}")

    # Prevent duplicate simultaneous calls to the same lead
    active_call = db.call_records.find_one({
        "organization_id": org_id,
        "lead_id": payload.lead_id,
        "status": {"$in": ["queued", "initiated", "ringing", "in-progress"]},
    })
    if active_call:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An active call is already in progress for this lead")

    provider_cfg = db.telephony_providers.find_one({"organization_id": org_id, "is_active": True})
    provider_res = telephony_provider.initiate_call(
        provider_config=provider_cfg,
        to_number=lead["phone"],
        script=payload.script,
        callback_url="/api/v1/calling/webhooks/status",
        record=payload.record_call,
    )

    if not provider_res["accepted"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=provider_res["error"])

    now = utc_now()
    call_res = db.call_records.insert_one({
        "organization_id": org_id,
        "lead_id": payload.lead_id,
        "business_name": lead.get("company") or lead.get("name"),
        "phone_number": lead["phone"],
        "campaign_id": payload.campaign_id,
        "status": provider_res["status"],
        "provider_call_sid": provider_res["provider_call_sid"],
        "duration_seconds": 0,
        "initiated_by": current_user["id"],
        "created_at": now,
        "updated_at": now,
    })
    call_id = str(call_res.inserted_id)
    log_audit(db, org_id, current_user["id"], "initiate_call", "call", call_id, {"lead_id": payload.lead_id})
    return serialize_doc(db.call_records.find_one({"_id": call_res.inserted_id}))


@router.get("/history")
def list_call_history(
    campaign_id: Optional[str] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=25, ge=1, le=100),
    current_user: dict = Depends(require_permission("calling:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    query: dict = {"organization_id": org_id}
    if campaign_id:
        query["campaign_id"] = campaign_id
    if status_filter:
        query["status"] = status_filter

    total = db.call_records.count_documents(query)
    skip = (page - 1) * limit
    docs = list(db.call_records.find(query).sort("created_at", DESCENDING).skip(skip).limit(limit))
    return {"items": serialize_docs(docs), "total": total, "page": page, "limit": limit}


@router.get("/queue")
def list_calling_queue(
    campaign_id: Optional[str] = None,
    current_user: dict = Depends(require_permission("calling:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    query: dict = {"organization_id": org_id}
    if campaign_id:
        query["campaign_id"] = campaign_id
    docs = list(db.calling_queue.find(query).sort("created_at", DESCENDING).limit(100))
    return {"items": serialize_docs(docs), "total": len(docs)}


@router.get("/outcomes")
def get_call_outcomes(
    current_user: dict = Depends(require_permission("calling:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    pipeline = [
        {"$match": {"organization_id": org_id}},
        {"$group": {"_id": "$outcome", "count": {"$sum": 1}}},
    ]
    rows = list(db.call_records.aggregate(pipeline))
    return {"items": [{"outcome": r["_id"] or "Unknown", "count": r["count"]} for r in rows]}


@router.get("/stats")
def get_calling_stats(
    current_user: dict = Depends(require_permission("calling:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    total = db.call_records.count_documents({"organization_id": org_id})
    completed = db.call_records.count_documents({"organization_id": org_id, "status": "completed"})
    failed = db.call_records.count_documents({"organization_id": org_id, "status": {"$in": ["failed", "no-answer"]}})
    return {"total": total, "completed": completed, "failed": failed}


@router.get("/recordings")
def list_recordings(
    current_user: dict = Depends(require_permission("recordings:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    docs = list(db.call_recordings.find({"organization_id": org_id}).sort("created_at", DESCENDING).limit(50))
    return {"items": serialize_docs(docs)}


@router.get("/recordings/{recording_id}")
def get_recording(
    recording_id: str,
    current_user: dict = Depends(require_permission("recordings:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    oid = parse_object_id(recording_id, "recording ID")
    doc = db.call_recordings.find_one({"_id": oid, "organization_id": org_id})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recording not found")
    return serialize_doc(doc)


class TranscriptCreate(BaseModel):
    call_id: str
    text: str = Field(..., min_length=1)
    language: str = "en-IN"


@router.post("/transcripts", status_code=status.HTTP_201_CREATED)
def save_transcript(
    payload: TranscriptCreate,
    current_user: dict = Depends(require_permission("calling:create")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    now = utc_now()
    db.call_transcripts.update_one(
        {"organization_id": org_id, "call_id": payload.call_id},
        {"$set": {"text": payload.text, "language": payload.language, "updated_at": now}, "$setOnInsert": {"created_at": now}},
        upsert=True,
    )
    return {"status": "saved", "call_id": payload.call_id}


@router.get("/{call_id}/transcript")
def get_transcript(
    call_id: str,
    current_user: dict = Depends(require_permission("calling:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    doc = db.call_transcripts.find_one({"organization_id": org_id, "call_id": call_id})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transcript not found")
    return serialize_doc(doc)


@router.post("/webhooks/status")
def webhook_call_status(payload: WebhookStatusPayload, db: Database = Depends(get_db)):
    # Idempotency check
    if db.call_events.find_one({"provider_event_id": payload.provider_event_id}):
        return {"status": "duplicate_ignored"}

    call_oid = parse_object_id(payload.call_id, "call ID")
    call = db.call_records.find_one({"_id": call_oid})
    if not call:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Call record not found")

    now = utc_now()
    db.call_events.insert_one({
        "provider_event_id": payload.provider_event_id,
        "call_id": payload.call_id,
        "event_type": "status",
        "payload": payload.model_dump(),
        "created_at": now,
    })

    updates: dict = {"status": payload.status, "updated_at": now}
    if payload.duration_seconds:
        updates["duration_seconds"] = payload.duration_seconds
    if payload.outcome:
        updates["outcome"] = payload.outcome
    if payload.status in ("completed", "failed", "no-answer"):
        updates["ended_at"] = now

    db.call_records.update_one({"_id": call_oid}, {"$set": updates})
    return {"status": "processed"}


@router.post("/webhooks/recording")
def webhook_recording_ready(payload: WebhookRecordingPayload, db: Database = Depends(get_db)):
    if db.call_events.find_one({"provider_event_id": payload.provider_event_id}):
        return {"status": "duplicate_ignored"}

    call_oid = parse_object_id(payload.call_id, "call ID")
    call = db.call_records.find_one({"_id": call_oid})
    if not call:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Call record not found")

    now = utc_now()
    db.call_events.insert_one({
        "provider_event_id": payload.provider_event_id,
        "call_id": payload.call_id,
        "event_type": "recording",
        "created_at": now,
    })

    db.call_recordings.insert_one({
        "organization_id": call["organization_id"],
        "call_id": payload.call_id,
        "lead_id": call.get("lead_id"),
        "campaign_id": call.get("campaign_id"),
        "provider_recording_id": payload.provider_recording_id,
        "storage_key": payload.storage_key,
        "duration_seconds": payload.duration_seconds,
        "status": "available",
        "created_at": now,
    })
    return {"status": "recording_saved"}


class WebhookTranscriptPayload(BaseModel):
    provider_event_id: str
    call_id: str
    text: str
    language: str = "en-IN"


@router.post("/webhooks/transcript")
def webhook_transcript_ready(payload: WebhookTranscriptPayload, db: Database = Depends(get_db)):
    if db.call_events.find_one({"provider_event_id": payload.provider_event_id}):
        return {"status": "duplicate_ignored"}

    call_oid = parse_object_id(payload.call_id, "call ID")
    call = db.call_records.find_one({"_id": call_oid})
    if not call:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Call record not found")

    now = utc_now()
    db.call_events.insert_one({
        "provider_event_id": payload.provider_event_id,
        "call_id": payload.call_id,
        "event_type": "transcript",
        "created_at": now,
    })
    db.call_transcripts.update_one(
        {"organization_id": call["organization_id"], "call_id": payload.call_id},
        {"$set": {"text": payload.text, "language": payload.language, "updated_at": now}, "$setOnInsert": {"created_at": now}},
        upsert=True,
    )
    return {"status": "transcript_saved"}
