from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from pymongo import DESCENDING
from pymongo.database import Database

from app.core.deps import get_db, require_permission
from app.utils.helpers import (
    create_notification,
    log_audit,
    parse_object_id,
    serialize_doc,
    serialize_docs,
    utc_now,
)

router = APIRouter(prefix="/tickets", tags=["Support Tickets"])

VALID_TICKET_STATUSES = {"Open", "In Progress", "Waiting", "Resolved", "Closed"}


class TicketCreate(BaseModel):
    subject: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1)
    customer_id: Optional[str] = None
    priority: str = Field(default="Medium")  # Low, Medium, High, Urgent
    category: str = Field(default="General")
    assigned_to: Optional[str] = None


class TicketUpdate(BaseModel):
    subject: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[str] = None
    category: Optional[str] = None
    status: Optional[str] = None
    assigned_to: Optional[str] = None
    resolution_notes: Optional[str] = None


class TicketComment(BaseModel):
    comment: str = Field(..., min_length=1)
    is_internal: bool = True


@router.get("/stats")
def get_ticket_stats(
    current_user: dict = Depends(require_permission("tickets:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    base = {"organization_id": org_id, "is_deleted": {"$ne": True}}
    open_count = db.tickets.count_documents({**base, "status": "Open"})
    in_progress = db.tickets.count_documents({**base, "status": "In Progress"})
    resolved = db.tickets.count_documents({**base, "status": {"$in": ["Resolved", "Closed"]}})
    return {"open": open_count, "in_progress": in_progress, "resolved": resolved}


@router.get("")
def list_tickets(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    priority: Optional[str] = None,
    customer_id: Optional[str] = None,
    search: Optional[str] = None,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: dict = Depends(require_permission("tickets:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    query: dict = {"organization_id": org_id, "is_deleted": {"$ne": True}}
    if status_filter:
        query["status"] = status_filter
    if priority:
        query["priority"] = priority
    if customer_id:
        query["customer_id"] = customer_id
    if search:
        regex = {"$regex": search, "$options": "i"}
        query["$or"] = [{"subject": regex}, {"description": regex}]

    total = db.tickets.count_documents(query)
    skip = (page - 1) * limit
    docs = list(db.tickets.find(query).sort("created_at", DESCENDING).skip(skip).limit(limit))
    return {"items": serialize_docs(docs), "total": total, "page": page, "limit": limit}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_ticket(
    payload: TicketCreate,
    current_user: dict = Depends(require_permission("tickets:create")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    now = utc_now()
    doc = payload.model_dump()
    doc.update({
        "organization_id": org_id,
        "status": "Open",
        "comments": [],
        "created_by": current_user["id"],
        "is_deleted": False,
        "created_at": now,
        "updated_at": now,
    })
    res = db.tickets.insert_one(doc)
    ticket_id = str(res.inserted_id)

    if payload.assigned_to:
        create_notification(
            db, org_id, payload.assigned_to,
            "Support Ticket Assigned",
            f"Ticket '{payload.subject}' assigned to you",
            category="ticket",
            link="/support",
        )
    log_audit(db, org_id, current_user["id"], "create", "ticket", ticket_id)
    return serialize_doc(db.tickets.find_one({"_id": res.inserted_id}))


@router.put("/{ticket_id}")
def update_ticket(
    ticket_id: str,
    payload: TicketUpdate,
    current_user: dict = Depends(require_permission("tickets:update")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    oid = parse_object_id(ticket_id, "ticket ID")
    existing = db.tickets.find_one({"_id": oid, "organization_id": org_id, "is_deleted": {"$ne": True}})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    updates = {k: v for k, v in payload.model_dump(exclude_unset=True).items() if v is not None}
    if "status" in updates:
        if updates["status"] not in VALID_TICKET_STATUSES:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid ticket status")
        if updates["status"] in ("Resolved", "Closed") and existing.get("status") not in ("Resolved", "Closed"):
            updates["resolved_at"] = utc_now()
    updates["updated_at"] = utc_now()

    db.tickets.update_one({"_id": oid, "organization_id": org_id}, {"$set": updates})
    log_audit(db, org_id, current_user["id"], "update", "ticket", ticket_id)
    return serialize_doc(db.tickets.find_one({"_id": oid}))


@router.post("/{ticket_id}/comments")
def add_ticket_comment(
    ticket_id: str,
    payload: TicketComment,
    current_user: dict = Depends(require_permission("tickets:update")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    oid = parse_object_id(ticket_id, "ticket ID")
    comment_doc = {
        "author_id": current_user["id"],
        "author_name": current_user.get("full_name", "Agent"),
        "comment": payload.comment,
        "is_internal": payload.is_internal,
        "created_at": utc_now().isoformat(),
    }
    res = db.tickets.update_one(
        {"_id": oid, "organization_id": org_id, "is_deleted": {"$ne": True}},
        {"$push": {"comments": comment_doc}, "$set": {"updated_at": utc_now()}},
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    return serialize_doc(db.tickets.find_one({"_id": oid}))
