from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field
from pymongo import DESCENDING
from pymongo.database import Database

from app.core.deps import get_db, require_permission
from app.utils.helpers import serialize_doc, serialize_docs, utc_now

router = APIRouter(prefix="/activities", tags=["Activities & Communication"])


class ActivityCreate(BaseModel):
    entity_type: str = Field(..., description="customer, lead, deal, ticket")
    entity_id: str
    activity_type: str = Field(default="note", description="call, meeting, email, note, follow_up")
    subject: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    outcome: Optional[str] = None
    duration_minutes: Optional[int] = Field(default=None, ge=0)
    provider_status: Optional[str] = Field(default="logged")  # logged, draft, queued (never fake sent)


@router.get("/summary")
def get_activities_summary(
    current_user: dict = Depends(require_permission("activities:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    pipeline = [
        {"$match": {"organization_id": org_id}},
        {"$group": {"_id": "$activity_type", "count": {"$sum": 1}}},
    ]
    rows = list(db.activities.aggregate(pipeline))
    return {"items": [{"type": r["_id"] or "note", "count": r["count"]} for r in rows]}


@router.get("")
def list_activities(
    entity_type: Optional[str] = None,
    entity_id: Optional[str] = None,
    activity_type: Optional[str] = None,
    limit: int = Query(default=50, ge=1, le=200),
    current_user: dict = Depends(require_permission("activities:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    query: dict = {"organization_id": org_id}
    if entity_type:
        query["entity_type"] = entity_type
    if entity_id:
        query["entity_id"] = entity_id
    if activity_type:
        query["activity_type"] = activity_type

    docs = list(db.activities.find(query).sort("created_at", DESCENDING).limit(limit))
    return {"items": serialize_docs(docs), "total": len(docs)}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_activity(
    payload: ActivityCreate,
    current_user: dict = Depends(require_permission("activities:create")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    now = utc_now()
    doc = payload.model_dump()
    doc.update({
        "organization_id": org_id,
        "created_by": current_user["id"],
        "created_by_name": current_user.get("full_name", "User"),
        "created_at": now,
    })
    res = db.activities.insert_one(doc)
    return serialize_doc(db.activities.find_one({"_id": res.inserted_id}))
