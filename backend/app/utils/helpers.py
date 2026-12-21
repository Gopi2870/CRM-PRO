from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from bson import ObjectId
from fastapi import HTTPException, status
from pymongo.database import Database


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def parse_object_id(id_str: str, label: str = "ID") -> ObjectId:
    try:
        return ObjectId(id_str)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid {label} format",
        )


def serialize_doc(doc: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if doc is None:
        return None
    result: Dict[str, Any] = {}
    for k, v in doc.items():
        if k == "_id":
            result["id"] = str(v)
        elif isinstance(v, ObjectId):
            result[k] = str(v)
        elif isinstance(v, datetime):
            result[k] = v.isoformat()
        elif isinstance(v, list):
            result[k] = [str(item) if isinstance(item, ObjectId) else item for item in v]
        else:
            result[k] = v
    return result


def serialize_docs(docs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [serialize_doc(d) for d in docs if d is not None]


def log_audit(
    db: Database,
    organization_id: str,
    user_id: str,
    action: str,
    entity_type: str,
    entity_id: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
) -> None:
    db.audit_logs.insert_one({
        "organization_id": organization_id,
        "user_id": user_id,
        "action": action,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "details": details or {},
        "created_at": utc_now(),
    })


def create_notification(
    db: Database,
    organization_id: str,
    user_id: str,
    title: str,
    message: str,
    category: str = "system",
    link: Optional[str] = None,
) -> None:
    db.notifications.insert_one({
        "organization_id": organization_id,
        "user_id": user_id,
        "title": title,
        "message": message,
        "category": category,
        "link": link,
        "is_read": False,
        "created_at": utc_now(),
    })
