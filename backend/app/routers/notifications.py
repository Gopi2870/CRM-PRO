from fastapi import APIRouter, Depends
from pymongo import DESCENDING
from pymongo.database import Database

from app.core.deps import get_current_user, get_db
from app.utils.helpers import parse_object_id, serialize_docs

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("/unread-count")
def get_unread_count(
    current_user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    count = db.notifications.count_documents({
        "organization_id": current_user["organization_id"],
        "user_id": current_user["id"],
        "is_read": False,
    })
    return {"unread_count": count}


@router.get("")
def list_notifications(
    current_user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    user_id = current_user["id"]
    docs = list(
        db.notifications.find({"organization_id": org_id, "user_id": user_id})
        .sort("created_at", DESCENDING)
        .limit(50)
    )
    unread_count = db.notifications.count_documents({"organization_id": org_id, "user_id": user_id, "is_read": False})
    return {"items": serialize_docs(docs), "unread_count": unread_count}


@router.put("/{notification_id}/read")
def mark_read(
    notification_id: str,
    current_user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    oid = parse_object_id(notification_id, "notification ID")
    db.notifications.update_one(
        {"_id": oid, "user_id": current_user["id"]},
        {"$set": {"is_read": True}},
    )
    return {"message": "Marked as read"}


@router.put("/read-all")
def mark_all_read(
    current_user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    db.notifications.update_many(
        {"organization_id": current_user["organization_id"], "user_id": current_user["id"], "is_read": False},
        {"$set": {"is_read": True}},
    )
    return {"message": "All notifications marked as read"}
