import csv
import io
from typing import Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import StreamingResponse
from pymongo import ASCENDING, DESCENDING
from pymongo.database import Database

from app.core.deps import get_db, require_permission
from app.schemas.customer import CustomerCreate, CustomerUpdate
from app.utils.helpers import log_audit, parse_object_id, serialize_doc, serialize_docs, utc_now

router = APIRouter(prefix="/customers", tags=["Customers"])


@router.get("/stats")
def get_customer_stats(
    current_user: dict = Depends(require_permission("customers:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    base = {"organization_id": org_id, "is_deleted": {"$ne": True}}
    total = db.customers.count_documents(base)
    active = db.customers.count_documents({**base, "status": "Active"})
    return {"total": total, "active": active}


@router.get("")
def list_customers(
    search: Optional[str] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    classification: Optional[str] = None,
    source: Optional[str] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: dict = Depends(require_permission("customers:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    query: dict = {"organization_id": org_id, "is_deleted": {"$ne": True}}

    if search:
        regex = {"$regex": search, "$options": "i"}
        query["$or"] = [{"name": regex}, {"email": regex}, {"company": regex}, {"phone": regex}]
    if status_filter:
        query["status"] = status_filter
    if classification:
        query["classification"] = classification
    if source:
        query["source"] = source

    sort_dir = DESCENDING if sort_order.lower() == "desc" else ASCENDING
    allowed_sort = {"created_at", "name", "company", "lifetime_value", "status"}
    sort_field = sort_by if sort_by in allowed_sort else "created_at"

    total = db.customers.count_documents(query)
    skip = (page - 1) * limit
    docs = list(db.customers.find(query).sort(sort_field, sort_dir).skip(skip).limit(limit))

    return {
        "items": serialize_docs(docs),
        "total": total,
        "page": page,
        "limit": limit,
        "pages": max(1, (total + limit - 1) // limit),
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_customer(
    payload: CustomerCreate,
    current_user: dict = Depends(require_permission("customers:create")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    if payload.email:
        existing = db.customers.find_one({
            "organization_id": org_id,
            "email": payload.email.lower(),
            "is_deleted": {"$ne": True},
        })
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A customer with this email already exists in your organization",
            )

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

    res = db.customers.insert_one(doc)
    cust_id = str(res.inserted_id)
    log_audit(db, org_id, current_user["id"], "create", "customer", cust_id, {"name": payload.name})
    created = db.customers.find_one({"_id": res.inserted_id})
    return serialize_doc(created)


@router.get("/export/csv")
def export_customers_csv(
    current_user: dict = Depends(require_permission("customers:export")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    docs = list(db.customers.find({"organization_id": org_id, "is_deleted": {"$ne": True}}))

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Name", "Email", "Phone", "Company", "Industry", "Classification", "Status", "Source", "Lifetime Value"])
    for d in docs:
        writer.writerow([
            d.get("name", ""),
            d.get("email", ""),
            d.get("phone", ""),
            d.get("company", ""),
            d.get("industry", ""),
            d.get("classification", ""),
            d.get("status", ""),
            d.get("source", ""),
            d.get("lifetime_value", 0),
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=customers.csv"},
    )


@router.post("/import/csv")
async def import_customers_csv(
    file: UploadFile = File(...),
    current_user: dict = Depends(require_permission("customers:import")),
    db: Database = Depends(get_db),
):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only CSV files are supported")

    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="CSV file exceeds 5MB limit")

    text = content.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    org_id = current_user["organization_id"]
    now = utc_now()
    imported = 0
    skipped = 0

    for row in reader:
        name = (row.get("Name") or row.get("name") or "").strip()
        if not name:
            skipped += 1
            continue
        email = (row.get("Email") or row.get("email") or "").strip().lower() or None
        if email and db.customers.find_one({"organization_id": org_id, "email": email, "is_deleted": {"$ne": True}}):
            skipped += 1
            continue

        db.customers.insert_one({
            "organization_id": org_id,
            "name": name,
            "email": email,
            "phone": (row.get("Phone") or row.get("phone") or "").strip() or None,
            "company": (row.get("Company") or row.get("company") or "").strip() or None,
            "industry": (row.get("Industry") or row.get("industry") or "").strip() or None,
            "classification": (row.get("Classification") or row.get("classification") or "Standard").strip(),
            "status": (row.get("Status") or row.get("status") or "Active").strip(),
            "source": (row.get("Source") or row.get("source") or "CSV Import").strip(),
            "tags": [],
            "lifetime_value": 0.0,
            "created_by": current_user["id"],
            "is_deleted": False,
            "created_at": now,
            "updated_at": now,
        })
        imported += 1

    log_audit(db, org_id, current_user["id"], "import_csv", "customer", details={"imported": imported, "skipped": skipped})
    return {"imported": imported, "skipped": skipped}


@router.get("/{customer_id}")
def get_customer_profile(
    customer_id: str,
    current_user: dict = Depends(require_permission("customers:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    oid = parse_object_id(customer_id, "customer ID")
    customer = db.customers.find_one({"_id": oid, "organization_id": org_id, "is_deleted": {"$ne": True}})
    if not customer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")

    deals = list(db.deals.find({"organization_id": org_id, "customer_id": customer_id}).sort("created_at", DESCENDING))
    tasks = list(db.tasks.find({"organization_id": org_id, "related_type": "customer", "related_id": customer_id}).sort("due_date", ASCENDING))
    activities = list(db.activities.find({"organization_id": org_id, "entity_type": "customer", "entity_id": customer_id}).sort("created_at", DESCENDING).limit(50))
    tickets = list(db.tickets.find({"organization_id": org_id, "customer_id": customer_id}).sort("created_at", DESCENDING))

    return {
        "customer": serialize_doc(customer),
        "deals": serialize_docs(deals),
        "tasks": serialize_docs(tasks),
        "activities": serialize_docs(activities),
        "tickets": serialize_docs(tickets),
    }


@router.put("/{customer_id}")
def update_customer(
    customer_id: str,
    payload: CustomerUpdate,
    current_user: dict = Depends(require_permission("customers:update")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    oid = parse_object_id(customer_id, "customer ID")
    existing = db.customers.find_one({"_id": oid, "organization_id": org_id, "is_deleted": {"$ne": True}})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")

    updates = {k: v for k, v in payload.model_dump(exclude_unset=True).items() if v is not None}
    if "email" in updates:
        updates["email"] = updates["email"].lower()
    updates["updated_at"] = utc_now()

    db.customers.update_one({"_id": oid, "organization_id": org_id}, {"$set": updates})
    log_audit(db, org_id, current_user["id"], "update", "customer", customer_id)
    updated = db.customers.find_one({"_id": oid})
    return serialize_doc(updated)


@router.delete("/{customer_id}")
def delete_customer(
    customer_id: str,
    current_user: dict = Depends(require_permission("customers:delete")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    oid = parse_object_id(customer_id, "customer ID")
    existing = db.customers.find_one({"_id": oid, "organization_id": org_id, "is_deleted": {"$ne": True}})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")

    # Soft delete to preserve referential integrity with deals/tickets
    db.customers.update_one(
        {"_id": oid, "organization_id": org_id},
        {"$set": {"is_deleted": True, "updated_at": utc_now()}},
    )
    log_audit(db, org_id, current_user["id"], "delete", "customer", customer_id)
    return {"message": "Customer deleted successfully"}
