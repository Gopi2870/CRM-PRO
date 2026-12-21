from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo import ASCENDING
from pymongo.database import Database

from app.core.deps import get_db, require_permission
from app.schemas.task import TaskCreate, TaskUpdate
from app.utils.helpers import (
    create_notification,
    log_audit,
    parse_object_id,
    serialize_doc,
    serialize_docs,
    utc_now,
)

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.get("/stats")
def get_task_stats(
    current_user: dict = Depends(require_permission("tasks:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    base = {"organization_id": org_id, "is_deleted": {"$ne": True}}
    return {
        "total": db.tasks.count_documents(base),
        "completed": db.tasks.count_documents({**base, "status": "Completed"}),
        "pending": db.tasks.count_documents({**base, "status": {"$ne": "Completed"}}),
    }


@router.get("/overdue")
def list_overdue_tasks(
    current_user: dict = Depends(require_permission("tasks:read")),
    db: Database = Depends(get_db),
):
    return list_tasks(overdue_only=True, current_user=current_user, db=db)


@router.get("")
def list_tasks(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    priority: Optional[str] = None,
    assigned_to: Optional[str] = None,
    related_type: Optional[str] = None,
    related_id: Optional[str] = None,
    overdue_only: bool = False,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: dict = Depends(require_permission("tasks:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    query: dict = {"organization_id": org_id, "is_deleted": {"$ne": True}}

    if status_filter:
        query["status"] = status_filter
    if priority:
        query["priority"] = priority
    if assigned_to:
        query["assigned_to"] = assigned_to
    if related_type:
        query["related_type"] = related_type
    if related_id:
        query["related_id"] = related_id

    docs = list(db.tasks.find(query).sort("due_date", ASCENDING))
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    items = serialize_docs(docs)
    for item in items:
        due = item.get("due_date")
        item["is_overdue"] = bool(due and due < now_iso and item.get("status") not in ("Completed", "Cancelled"))

    if overdue_only:
        items = [i for i in items if i["is_overdue"]]

    total = len(items)
    start = (page - 1) * limit
    paginated = items[start : start + limit]

    return {
        "items": paginated,
        "total": total,
        "page": page,
        "limit": limit,
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TaskCreate,
    current_user: dict = Depends(require_permission("tasks:create")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    now = utc_now()
    doc = payload.model_dump()
    doc.update({
        "organization_id": org_id,
        "created_by": current_user["id"],
        "assigned_to": payload.assigned_to or current_user["id"],
        "is_deleted": False,
        "created_at": now,
        "updated_at": now,
    })

    res = db.tasks.insert_one(doc)
    task_id = str(res.inserted_id)

    if doc["assigned_to"] != current_user["id"]:
        create_notification(
            db, org_id, doc["assigned_to"],
            "New Task Assigned",
            f"Task '{payload.title}' has been assigned to you",
            category="task",
            link="/tasks",
        )

    log_audit(db, org_id, current_user["id"], "create", "task", task_id, {"title": payload.title})
    return serialize_doc(db.tasks.find_one({"_id": res.inserted_id}))


@router.post("/follow-up", status_code=status.HTTP_201_CREATED)
def schedule_follow_up(
    payload: TaskCreate,
    current_user: dict = Depends(require_permission("tasks:create")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    if payload.related_id and payload.due_date:
        existing = db.tasks.find_one({
            "organization_id": org_id,
            "related_id": payload.related_id,
            "due_date": payload.due_date,
            "status": {"$ne": "Completed"},
            "is_deleted": {"$ne": True},
        })
        if existing:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A follow-up is already scheduled for this lead on that date")

    return create_task(payload, current_user, db)


@router.put("/{task_id}")
def update_task(
    task_id: str,
    payload: TaskUpdate,
    current_user: dict = Depends(require_permission("tasks:update")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    oid = parse_object_id(task_id, "task ID")
    existing = db.tasks.find_one({"_id": oid, "organization_id": org_id, "is_deleted": {"$ne": True}})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    updates = {k: v for k, v in payload.model_dump(exclude_unset=True).items() if v is not None}
    if updates.get("status") == "Completed" and existing.get("status") != "Completed":
        updates["completed_at"] = utc_now()
    updates["updated_at"] = utc_now()

    db.tasks.update_one({"_id": oid, "organization_id": org_id}, {"$set": updates})
    log_audit(db, org_id, current_user["id"], "update", "task", task_id)
    return serialize_doc(db.tasks.find_one({"_id": oid}))


@router.post("/{task_id}/remind")
def send_task_reminder(
    task_id: str,
    current_user: dict = Depends(require_permission("tasks:update")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    oid = parse_object_id(task_id, "task ID")
    task = db.tasks.find_one({"_id": oid, "organization_id": org_id, "is_deleted": {"$ne": True}})
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    target_user = task.get("assigned_to") or current_user["id"]
    create_notification(
        db, org_id, target_user,
        "Task Reminder",
        f"Reminder: '{task.get('title')}' is due {task.get('due_date') or 'soon'}",
        category="task",
        link="/tasks",
    )
    return {"message": "Reminder notification sent"}


@router.delete("/{task_id}")
def delete_task(
    task_id: str,
    current_user: dict = Depends(require_permission("tasks:delete")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    oid = parse_object_id(task_id, "task ID")
    res = db.tasks.update_one(
        {"_id": oid, "organization_id": org_id, "is_deleted": {"$ne": True}},
        {"$set": {"is_deleted": True, "updated_at": utc_now()}},
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    log_audit(db, org_id, current_user["id"], "delete", "task", task_id)
    return {"message": "Task deleted successfully"}
