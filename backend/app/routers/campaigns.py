from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from pymongo import DESCENDING
from pymongo.database import Database

from app.core.deps import get_db, require_permission
from app.services.telephony_service import check_calling_eligibility
from app.utils.helpers import log_audit, parse_object_id, serialize_doc, serialize_docs, utc_now

router = APIRouter(prefix="/campaigns", tags=["Calling Campaigns"])


class CampaignCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    description: Optional[str] = None
    script: str = Field(..., min_length=10)
    lead_ids: List[str] = Field(default_factory=list)
    calling_hours_start: str = "09:00"
    calling_hours_end: str = "18:00"
    max_attempts: int = Field(default=3, ge=1, le=10)
    concurrency_limit: int = Field(default=2, ge=1, le=20)


@router.get("/summary")
def get_campaigns_summary(
    current_user: dict = Depends(require_permission("campaigns:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    return {
        "total": db.calling_campaigns.count_documents({"organization_id": org_id}),
        "running": db.calling_campaigns.count_documents({"organization_id": org_id, "status": "Running"}),
    }


@router.get("")
def list_campaigns(
    current_user: dict = Depends(require_permission("campaigns:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    docs = list(db.calling_campaigns.find({"organization_id": org_id}).sort("created_at", DESCENDING))
    return {"items": serialize_docs(docs)}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_campaign(
    payload: CampaignCreate,
    current_user: dict = Depends(require_permission("campaigns:create")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    now = utc_now()
    doc = payload.model_dump()
    doc.update({
        "organization_id": org_id,
        "status": "Draft",
        "created_by": current_user["id"],
        "created_at": now,
        "updated_at": now,
    })
    res = db.calling_campaigns.insert_one(doc)
    log_audit(db, org_id, current_user["id"], "create", "campaign", str(res.inserted_id))
    return serialize_doc(db.calling_campaigns.find_one({"_id": res.inserted_id}))


@router.post("/{campaign_id}/action/{action}")
def campaign_lifecycle_action(
    campaign_id: str,
    action: str,  # start, pause, resume, stop
    current_user: dict = Depends(require_permission("campaigns:update")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    oid = parse_object_id(campaign_id, "campaign ID")
    campaign = db.calling_campaigns.find_one({"_id": oid, "organization_id": org_id})
    if not campaign:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found")

    action_map = {"start": "Running", "pause": "Paused", "resume": "Running", "stop": "Completed"}
    if action not in action_map:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid campaign action")

    new_status = action_map[action]
    now = utc_now()

    queued_count = 0
    if action == "start":
        for lid in campaign.get("lead_ids", []):
            lead = db.leads.find_one({"_id": parse_object_id(lid, "lead ID"), "organization_id": org_id})
            if not lead:
                continue
            eligible, _ = check_calling_eligibility(db, org_id, lead)
            if not eligible:
                continue
            db.calling_queue.update_one(
                {"organization_id": org_id, "campaign_id": campaign_id, "lead_id": lid},
                {"$setOnInsert": {"status": "queued", "attempts": 0, "created_at": now}},
                upsert=True,
            )
            queued_count += 1

    db.calling_campaigns.update_one({"_id": oid}, {"$set": {"status": new_status, "updated_at": now}})
    log_audit(db, org_id, current_user["id"], f"campaign_{action}", "campaign", campaign_id)
    return {"status": new_status, "queued_eligible_leads": queued_count}


@router.get("/{campaign_id}/stats")
def get_campaign_stats(
    campaign_id: str,
    current_user: dict = Depends(require_permission("campaigns:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    oid = parse_object_id(campaign_id, "campaign ID")
    campaign = db.calling_campaigns.find_one({"_id": oid, "organization_id": org_id})
    if not campaign:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found")

    queued = db.calling_queue.count_documents({"organization_id": org_id, "campaign_id": campaign_id, "status": "queued"})
    total_calls = db.call_records.count_documents({"organization_id": org_id, "campaign_id": campaign_id})
    completed = db.call_records.count_documents({"organization_id": org_id, "campaign_id": campaign_id, "status": "completed"})
    failed = db.call_records.count_documents({"organization_id": org_id, "campaign_id": campaign_id, "status": {"$in": ["failed", "no-answer"]}})

    return {
        "campaign_id": campaign_id,
        "status": campaign.get("status"),
        "queued": queued,
        "total_calls": total_calls,
        "completed": completed,
        "failed": failed,
    }


@router.get("/{campaign_id}")
def get_campaign(
    campaign_id: str,
    current_user: dict = Depends(require_permission("campaigns:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    oid = parse_object_id(campaign_id, "campaign ID")
    doc = db.calling_campaigns.find_one({"_id": oid, "organization_id": org_id})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found")
    return serialize_doc(doc)


@router.delete("/{campaign_id}")
def delete_campaign(
    campaign_id: str,
    current_user: dict = Depends(require_permission("campaigns:update")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    oid = parse_object_id(campaign_id, "campaign ID")
    res = db.calling_campaigns.delete_one({"_id": oid, "organization_id": org_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found")
    return {"message": "Campaign deleted"}
