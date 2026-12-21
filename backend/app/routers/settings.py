from typing import Any, Dict, Optional
from bson import ObjectId
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from pymongo import DESCENDING
from pymongo.database import Database

from app.core.deps import get_db, require_permission
from app.core.permissions import ROLE_PERMISSIONS
from app.utils.helpers import log_audit, serialize_doc, serialize_docs, utc_now

router = APIRouter(prefix="/settings", tags=["Settings & Administration"])


class OrgSettingsUpdate(BaseModel):
    name: Optional[str] = None
    settings: Optional[Dict[str, Any]] = None


@router.get("/organization")
def get_organization_settings(
    current_user: dict = Depends(require_permission("org:read")),
    db: Database = Depends(get_db),
):
    org = db.organizations.find_one({"_id": ObjectId(current_user["organization_id"])})
    return serialize_doc(org)


@router.put("/organization")
def update_organization_settings(
    payload: OrgSettingsUpdate,
    current_user: dict = Depends(require_permission("settings:update")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    updates: Dict[str, Any] = {"updated_at": utc_now()}
    if payload.name:
        updates["name"] = payload.name.strip()
    if payload.settings is not None:
        updates["settings"] = payload.settings

    db.organizations.update_one({"_id": ObjectId(org_id)}, {"$set": updates})
    log_audit(db, org_id, current_user["id"], "update", "settings", org_id)
    return serialize_doc(db.organizations.find_one({"_id": ObjectId(org_id)}))


@router.get("/audit-logs")
def get_audit_logs(
    current_user: dict = Depends(require_permission("audit:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    docs = list(db.audit_logs.find({"organization_id": org_id}).sort("created_at", DESCENDING).limit(100))
    return {"items": serialize_docs(docs)}


@router.get("/roles")
def list_roles(current_user: dict = Depends(require_permission("org:read"))):
    return {
        "roles": [
            {"role": role.value, "permissions": sorted(list(perms))}
            for role, perms in ROLE_PERMISSIONS.items()
        ]
    }


class ProviderConfigUpdate(BaseModel):
    provider_type: str = "sandbox"  # sandbox, twilio, exotel
    is_active: bool = True


@router.put("/providers")
def configure_telephony_provider(
    payload: ProviderConfigUpdate,
    current_user: dict = Depends(require_permission("settings:update")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    now = utc_now()
    db.telephony_providers.update_one(
        {"organization_id": org_id},
        {"$set": {"provider_type": payload.provider_type, "is_active": payload.is_active, "updated_at": now}, "$setOnInsert": {"created_at": now}},
        upsert=True,
    )
    log_audit(db, org_id, current_user["id"], "update_provider", "settings", org_id, {"provider_type": payload.provider_type})
    return {"status": "updated", "provider_type": payload.provider_type, "is_active": payload.is_active}


@router.get("/export")
def export_organization_summary(
    current_user: dict = Depends(require_permission("org:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    return {
        "organization_id": org_id,
        "customers": db.customers.count_documents({"organization_id": org_id, "is_deleted": {"$ne": True}}),
        "leads": db.leads.count_documents({"organization_id": org_id, "is_deleted": {"$ne": True}}),
        "deals": db.deals.count_documents({"organization_id": org_id, "is_deleted": {"$ne": True}}),
        "calls": db.call_records.count_documents({"organization_id": org_id}),
    }
