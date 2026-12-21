from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from pymongo import ASCENDING
from pymongo.database import Database

from app.core.deps import get_db, require_permission
from app.core.permissions import Role
from app.utils.helpers import log_audit, parse_object_id, serialize_doc, serialize_docs, utc_now

router = APIRouter(prefix="/employees", tags=["Employees"])


class EmployeeUpdate(BaseModel):
    full_name: Optional[str] = None
    role: Optional[str] = None
    department: Optional[str] = None
    designation: Optional[str] = None
    phone: Optional[str] = None
    is_active: Optional[bool] = None


@router.get("/performance")
def get_employees_performance(
    current_user: dict = Depends(require_permission("employees:read")),
    db: Database = Depends(get_db),
):
    return list_employees(current_user=current_user, db=db)


@router.get("")
def list_employees(
    search: Optional[str] = None,
    department: Optional[str] = None,
    role: Optional[str] = None,
    current_user: dict = Depends(require_permission("employees:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    query: dict = {"organization_id": org_id}
    if search:
        regex = {"$regex": search, "$options": "i"}
        query["$or"] = [{"full_name": regex}, {"email": regex}, {"designation": regex}]
    if department:
        query["department"] = department
    if role:
        query["role"] = role

    users = list(db.users.find(query, {"password_hash": 0}).sort("full_name", ASCENDING))
    items = serialize_docs(users)

    # Enrich with performance metrics
    for emp in items:
        emp_id = emp["id"]
        emp["open_tasks"] = db.tasks.count_documents({
            "organization_id": org_id, "assigned_to": emp_id, "status": {"$ne": "Completed"}, "is_deleted": {"$ne": True}
        })
        won_deals = list(db.deals.find({
            "organization_id": org_id, "assigned_to": emp_id, "stage": "Won", "is_deleted": {"$ne": True}
        }))
        emp["won_deals_count"] = len(won_deals)
        emp["won_revenue"] = round(sum(d.get("value", 0) for d in won_deals), 2)

    return {"items": items, "total": len(items)}


@router.put("/{employee_id}")
def update_employee(
    employee_id: str,
    payload: EmployeeUpdate,
    current_user: dict = Depends(require_permission("employees:update")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    oid = parse_object_id(employee_id, "employee ID")
    existing = db.users.find_one({"_id": oid, "organization_id": org_id})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")

    updates = {k: v for k, v in payload.model_dump(exclude_unset=True).items() if v is not None}
    if "role" in updates:
        try:
            Role(updates["role"])
        except ValueError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid role")
    updates["updated_at"] = utc_now()

    db.users.update_one({"_id": oid, "organization_id": org_id}, {"$set": updates})
    log_audit(db, org_id, current_user["id"], "update", "employee", employee_id)
    updated = db.users.find_one({"_id": oid}, {"password_hash": 0})
    return serialize_doc(updated)
