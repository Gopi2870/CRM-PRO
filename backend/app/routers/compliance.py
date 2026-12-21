from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from pymongo import DESCENDING
from pymongo.database import Database

from app.core.deps import get_db, require_permission
from app.services.discovery_service import normalize_phone
from app.utils.helpers import log_audit, parse_object_id, serialize_doc, serialize_docs, utc_now

router = APIRouter(prefix="/compliance", tags=["Compliance & Consent"])


class ConsentCreate(BaseModel):
    lead_id: str
    purpose: str = Field(..., min_length=2, max_length=200)
    source: str = Field(..., min_length=2, max_length=120)
    granted: bool = True


class SuppressionAdd(BaseModel):
    phone: str
    reason: str = Field(default="Opt-out / DND")


@router.post("/consent", status_code=status.HTTP_201_CREATED)
def record_consent(
    payload: ConsentCreate,
    current_user: dict = Depends(require_permission("compliance:update")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    lead_oid = parse_object_id(payload.lead_id, "lead ID")
    lead = db.leads.find_one({"_id": lead_oid, "organization_id": org_id})
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found")

    now = utc_now()
    res = db.consent_records.insert_one({
        "organization_id": org_id,
        "lead_id": payload.lead_id,
        "purpose": payload.purpose,
        "source": payload.source,
        "granted": payload.granted,
        "recorded_by": current_user["id"],
        "created_at": now,
    })

    # Update lead calling eligibility
    phone = normalize_phone(lead.get("phone"))
    is_suppressed = bool(phone and db.suppression_lists.find_one({"organization_id": org_id, "phone": phone}))
    eligible = payload.granted and not is_suppressed

    db.leads.update_one(
        {"_id": lead_oid},
        {
            "$set": {
                "consent_status": "Granted" if payload.granted else "Revoked",
                "calling_eligible": eligible,
                "status": "Eligible" if eligible and lead.get("status") in ("New", "Verified") else lead.get("status"),
                "updated_at": now,
            }
        },
    )
    log_audit(db, org_id, current_user["id"], "record_consent", "lead", payload.lead_id, {"granted": payload.granted})
    return serialize_doc(db.consent_records.find_one({"_id": res.inserted_id}))


@router.post("/suppression", status_code=status.HTTP_201_CREATED)
def add_to_suppression(
    payload: SuppressionAdd,
    current_user: dict = Depends(require_permission("compliance:update")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    phone = normalize_phone(payload.phone)
    if not phone:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid phone number")

    now = utc_now()
    db.suppression_lists.update_one(
        {"organization_id": org_id, "phone": phone},
        {"$set": {"reason": payload.reason, "added_by": current_user["id"], "updated_at": now}, "$setOnInsert": {"created_at": now}},
        upsert=True,
    )
    # Immediately mark matching leads as Opted Out & ineligible
    db.leads.update_many(
        {"organization_id": org_id, "phone": phone},
        {"$set": {"calling_eligible": False, "status": "Opted Out", "consent_status": "Revoked", "updated_at": now}},
    )
    log_audit(db, org_id, current_user["id"], "add_suppression", "suppression", phone)
    return {"message": "Phone added to suppression list", "phone": phone}


@router.get("/suppression")
def list_suppression(
    current_user: dict = Depends(require_permission("compliance:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    docs = list(db.suppression_lists.find({"organization_id": org_id}).sort("created_at", DESCENDING).limit(100))
    return {"items": serialize_docs(docs)}


@router.get("/consent/{lead_id}")
def get_lead_consent_history(
    lead_id: str,
    current_user: dict = Depends(require_permission("compliance:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    docs = list(db.consent_records.find({"organization_id": org_id, "lead_id": lead_id}).sort("created_at", DESCENDING))
    return {"items": serialize_docs(docs)}


@router.get("/summary")
def get_compliance_summary(
    current_user: dict = Depends(require_permission("compliance:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    consents = db.consent_records.count_documents({"organization_id": org_id, "granted": True})
    suppressed = db.suppression_lists.count_documents({"organization_id": org_id})
    return {"granted_consents": consents, "suppressed_numbers": suppressed}
