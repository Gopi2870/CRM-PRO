import csv
import io
from typing import Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import StreamingResponse
from pymongo import ASCENDING, DESCENDING
from pymongo.database import Database

from app.core.deps import get_db, require_permission
from app.schemas.lead import LeadBulkUpdateRequest, LeadConvertRequest, LeadCreate, LeadUpdate
from app.utils.helpers import (
    create_notification,
    log_audit,
    parse_object_id,
    serialize_doc,
    serialize_docs,
    utc_now,
)

router = APIRouter(prefix="/leads", tags=["Leads"])

VALID_LEAD_STATUSES = {"New", "Contacted", "Qualified", "Proposal", "Negotiation", "Converted", "Lost"}


@router.get("")
def list_leads(
    search: Optional[str] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    source: Optional[str] = None,
    assigned_to: Optional[str] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: dict = Depends(require_permission("leads:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    query: dict = {"organization_id": org_id, "is_deleted": {"$ne": True}}

    if search:
        regex = {"$regex": search, "$options": "i"}
        query["$or"] = [{"name": regex}, {"email": regex}, {"company": regex}]
    if status_filter:
        query["status"] = status_filter
    if source:
        query["source"] = source
    if assigned_to:
        query["assigned_to"] = assigned_to

    sort_dir = DESCENDING if sort_order.lower() == "desc" else ASCENDING
    allowed_sort = {"created_at", "score", "estimated_value", "name", "status"}
    sort_field = sort_by if sort_by in allowed_sort else "created_at"

    total = db.leads.count_documents(query)
    skip = (page - 1) * limit
    docs = list(db.leads.find(query).sort(sort_field, sort_dir).skip(skip).limit(limit))

    return {
        "items": serialize_docs(docs),
        "total": total,
        "page": page,
        "limit": limit,
        "pages": max(1, (total + limit - 1) // limit),
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_lead(
    payload: LeadCreate,
    current_user: dict = Depends(require_permission("leads:create")),
    db: Database = Depends(get_db),
):
    if payload.status not in VALID_LEAD_STATUSES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid lead status")

    org_id = current_user["organization_id"]
    if payload.email:
        if db.leads.find_one({"organization_id": org_id, "email": payload.email.lower(), "is_deleted": {"$ne": True}}):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A lead with this email already exists")

    now = utc_now()
    doc = payload.model_dump()
    if doc.get("email"):
        doc["email"] = doc["email"].lower()
    doc.update({
        "organization_id": org_id,
        "created_by": current_user["id"],
        "is_deleted": False,
        "created_at": now,
        "updated_at": now,
    })

    res = db.leads.insert_one(doc)
    lead_id = str(res.inserted_id)

    if payload.assigned_to:
        create_notification(
            db, org_id, payload.assigned_to,
            "New Lead Assigned",
            f"You have been assigned lead: {payload.name}",
            category="lead",
            link="/leads",
        )

    log_audit(db, org_id, current_user["id"], "create", "lead", lead_id, {"name": payload.name})
    return serialize_doc(db.leads.find_one({"_id": res.inserted_id}))


@router.post("/bulk-update")
def bulk_update_leads(
    payload: LeadBulkUpdateRequest,
    current_user: dict = Depends(require_permission("leads:update")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    oids = [parse_object_id(lid, "lead ID") for lid in payload.lead_ids]
    updates: dict = {"updated_at": utc_now()}
    if payload.status:
        if payload.status not in VALID_LEAD_STATUSES:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid lead status")
        updates["status"] = payload.status
    if payload.assigned_to is not None:
        updates["assigned_to"] = payload.assigned_to

    result = db.leads.update_many(
        {"_id": {"$in": oids}, "organization_id": org_id, "is_deleted": {"$ne": True}},
        {"$set": updates},
    )
    return {"modified_count": result.modified_count}


@router.get("/stats")
def get_lead_stats(
    current_user: dict = Depends(require_permission("leads:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    base = {"organization_id": org_id, "is_deleted": {"$ne": True}}
    return {
        "total": db.leads.count_documents(base),
        "eligible": db.leads.count_documents({**base, "calling_eligible": True}),
        "converted": db.leads.count_documents({**base, "status": "Converted"}),
    }


@router.get("/sources")
def get_lead_sources(
    current_user: dict = Depends(require_permission("leads:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    pipeline = [
        {"$match": {"organization_id": org_id, "is_deleted": {"$ne": True}}},
        {"$group": {"_id": "$source", "count": {"$sum": 1}}},
    ]
    rows = list(db.leads.aggregate(pipeline))
    return {"items": [{"source": r["_id"] or "Unknown", "count": r["count"]} for r in rows]}


@router.get("/export/csv")
def export_leads_csv(
    current_user: dict = Depends(require_permission("leads:export")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    docs = list(db.leads.find({"organization_id": org_id, "is_deleted": {"$ne": True}}))

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Name", "Email", "Phone", "Company", "Source", "Status", "Score", "Estimated Value"])
    for d in docs:
        writer.writerow([
            d.get("name", ""),
            d.get("email", ""),
            d.get("phone", ""),
            d.get("company", ""),
            d.get("source", ""),
            d.get("status", ""),
            d.get("score", 0),
            d.get("estimated_value", 0),
        ])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=leads.csv"},
    )


@router.post("/import/csv")
async def import_leads_csv(
    file: UploadFile = File(...),
    current_user: dict = Depends(require_permission("leads:import")),
    db: Database = Depends(get_db),
):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only CSV files are supported")

    content = await file.read()
    text = content.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    org_id = current_user["organization_id"]
    if payload.email:
        if db.leads.find_one({"organization_id": org_id, "email": payload.email.lower(), "is_deleted": {"$ne": True}}):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A lead with this email already exists")

    now = utc_now()
    imported = 0

    for row in reader:
        name = (row.get("Name") or row.get("name") or "").strip()
        if not name:
            continue
        db.leads.insert_one({
            "organization_id": org_id,
            "name": name,
            "email": (row.get("Email") or row.get("email") or "").strip().lower() or None,
            "phone": (row.get("Phone") or row.get("phone") or "").strip() or None,
            "company": (row.get("Company") or row.get("company") or "").strip() or None,
            "source": (row.get("Source") or row.get("source") or "CSV Import").strip(),
            "status": "New",
            "score": 0,
            "estimated_value": 0.0,
            "created_by": current_user["id"],
            "is_deleted": False,
            "created_at": now,
            "updated_at": now,
        })
        imported += 1

    return {"imported": imported}


@router.put("/{lead_id}")
def update_lead(
    lead_id: str,
    payload: LeadUpdate,
    current_user: dict = Depends(require_permission("leads:update")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    oid = parse_object_id(lead_id, "lead ID")
    existing = db.leads.find_one({"_id": oid, "organization_id": org_id, "is_deleted": {"$ne": True}})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found")

    updates = {k: v for k, v in payload.model_dump(exclude_unset=True).items() if v is not None}
    if "status" in updates and updates["status"] not in VALID_LEAD_STATUSES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid lead status")
    if "email" in updates:
        updates["email"] = updates["email"].lower()
    updates["updated_at"] = utc_now()

    db.leads.update_one({"_id": oid, "organization_id": org_id}, {"$set": updates})
    if payload.assigned_to and payload.assigned_to != existing.get("assigned_to"):
        create_notification(
            db, org_id, payload.assigned_to,
            "Lead Assigned",
            f"Lead {existing.get('name')} has been assigned to you",
            category="lead",
            link="/leads",
        )
    log_audit(db, org_id, current_user["id"], "update", "lead", lead_id)
    return serialize_doc(db.leads.find_one({"_id": oid}))


@router.post("/{lead_id}/convert")
def convert_lead(
    lead_id: str,
    payload: LeadConvertRequest,
    current_user: dict = Depends(require_permission("leads:convert")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    oid = parse_object_id(lead_id, "lead ID")
    lead = db.leads.find_one({"_id": oid, "organization_id": org_id, "is_deleted": {"$ne": True}})
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found")

    if lead.get("status") == "Converted":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Lead is already converted")

    now = utc_now()
    # Check for existing customer with same email to avoid duplicates
    customer = None
    if lead.get("email"):
        customer = db.customers.find_one({
            "organization_id": org_id,
            "email": lead["email"].lower(),
            "is_deleted": {"$ne": True},
        })

    if not customer:
        cust_res = db.customers.insert_one({
            "organization_id": org_id,
            "name": lead["name"],
            "email": lead.get("email"),
            "phone": lead.get("phone"),
            "company": lead.get("company"),
            "classification": "Standard",
            "status": "Active",
            "source": lead.get("source", "Lead Conversion"),
            "tags": ["converted-lead"],
            "notes": lead.get("notes"),
            "lifetime_value": 0.0,
            "created_by": current_user["id"],
            "is_deleted": False,
            "created_at": now,
            "updated_at": now,
        })
        customer = db.customers.find_one({"_id": cust_res.inserted_id})

    customer_id = str(customer["_id"])
    deal_doc = None
    if payload.create_deal:
        deal_res = db.deals.insert_one({
            "organization_id": org_id,
            "title": payload.deal_title or f"{lead.get('company') or lead['name']} - Opportunity",
            "customer_id": customer_id,
            "value": payload.deal_value if payload.deal_value is not None else lead.get("estimated_value", 0.0),
            "stage": payload.deal_stage,
            "probability": 40,
            "assigned_to": lead.get("assigned_to") or current_user["id"],
            "notes": lead.get("notes"),
            "created_by": current_user["id"],
            "created_at": now,
            "updated_at": now,
        })
        deal_doc = db.deals.find_one({"_id": deal_res.inserted_id})

    db.leads.update_one(
        {"_id": oid},
        {"$set": {"status": "Converted", "converted_customer_id": customer_id, "updated_at": now}},
    )
    log_audit(db, org_id, current_user["id"], "convert", "lead", lead_id, {"customer_id": customer_id})

    return {
        "message": "Lead converted successfully",
        "customer": serialize_doc(customer),
        "deal": serialize_doc(deal_doc) if deal_doc else None,
    }


@router.post("/{lead_id}/assign")
def assign_lead(
    lead_id: str,
    assigned_to: str = Query(...),
    current_user: dict = Depends(require_permission("leads:update")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    oid = parse_object_id(lead_id, "lead ID")
    res = db.leads.update_one(
        {"_id": oid, "organization_id": org_id, "is_deleted": {"$ne": True}},
        {"$set": {"assigned_to": assigned_to, "updated_at": utc_now()}},
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found")
    return {"status": "assigned", "lead_id": lead_id, "assigned_to": assigned_to}


@router.get("/{lead_id}/timeline")
def get_lead_timeline(
    lead_id: str,
    current_user: dict = Depends(require_permission("leads:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    oid = parse_object_id(lead_id, "lead ID")
    lead = db.leads.find_one({"_id": oid, "organization_id": org_id, "is_deleted": {"$ne": True}})
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found")

    activities = list(db.activities.find({"organization_id": org_id, "entity_type": "lead", "entity_id": lead_id}).sort("created_at", DESCENDING))
    calls = list(db.call_records.find({"organization_id": org_id, "lead_id": lead_id}).sort("created_at", DESCENDING))
    return {"activities": serialize_docs(activities), "calls": serialize_docs(calls)}


@router.delete("/{lead_id}")
def delete_lead(
    lead_id: str,
    current_user: dict = Depends(require_permission("leads:delete")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    oid = parse_object_id(lead_id, "lead ID")
    res = db.leads.update_one(
        {"_id": oid, "organization_id": org_id, "is_deleted": {"$ne": True}},
        {"$set": {"is_deleted": True, "updated_at": utc_now()}},
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found")
    log_audit(db, org_id, current_user["id"], "delete", "lead", lead_id)
    return {"message": "Lead deleted successfully"}
