from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo import DESCENDING
from pymongo.database import Database

from app.core.deps import get_db, require_permission
from app.schemas.deal import DealCreate, DealUpdate
from app.utils.helpers import (
    create_notification,
    log_audit,
    parse_object_id,
    serialize_doc,
    serialize_docs,
    utc_now,
)

router = APIRouter(prefix="/deals", tags=["Deals"])

STAGE_DEFAULT_PROB = {
    "Prospecting": 15,
    "Qualification": 35,
    "Proposal": 60,
    "Negotiation": 80,
    "Won": 100,
    "Lost": 0,
}


@router.get("/stages")
def get_deal_stages(current_user: dict = Depends(require_permission("deals:read"))):
    return {
        "stages": [
            {"name": stage, "default_probability": prob}
            for stage, prob in STAGE_DEFAULT_PROB.items()
        ]
    }


@router.get("/forecast")
def get_deals_forecast(
    current_user: dict = Depends(require_permission("deals:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    deals = list(db.deals.find({"organization_id": org_id, "is_deleted": {"$ne": True}}))
    actual_won = sum(d.get("value", 0) for d in deals if d.get("stage") == "Won")
    weighted_pipeline = sum(
        d.get("value", 0) * (d.get("probability", 0) / 100.0)
        for d in deals
        if d.get("stage") not in ("Won", "Lost")
    )
    return {
        "actual_won": round(actual_won, 2),
        "weighted_pipeline": round(weighted_pipeline, 2),
        "total_projected": round(actual_won + weighted_pipeline, 2),
    }


@router.get("")
def list_deals(
    stage: Optional[str] = None,
    customer_id: Optional[str] = None,
    assigned_to: Optional[str] = None,
    search: Optional[str] = None,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=100, ge=1, le=200),
    current_user: dict = Depends(require_permission("deals:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    query: dict = {"organization_id": org_id, "is_deleted": {"$ne": True}}

    if stage:
        query["stage"] = stage
    if customer_id:
        query["customer_id"] = customer_id
    if assigned_to:
        query["assigned_to"] = assigned_to
    if search:
        query["title"] = {"$regex": search, "$options": "i"}

    total = db.deals.count_documents(query)
    skip = (page - 1) * limit
    docs = list(db.deals.find(query).sort("created_at", DESCENDING).skip(skip).limit(limit))

    # Compute pipeline summary
    pipeline_value = sum(d.get("value", 0) for d in docs if d.get("stage") not in ("Won", "Lost"))
    weighted_forecast = sum(
        d.get("value", 0) * (d.get("probability", 0) / 100.0)
        for d in docs
        if d.get("stage") != "Lost"
    )

    return {
        "items": serialize_docs(docs),
        "total": total,
        "page": page,
        "limit": limit,
        "pipeline_value": round(pipeline_value, 2),
        "weighted_forecast": round(weighted_forecast, 2),
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_deal(
    payload: DealCreate,
    current_user: dict = Depends(require_permission("deals:create")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    now = utc_now()
    doc = payload.model_dump()
    doc.update({
        "organization_id": org_id,
        "created_by": current_user["id"],
        "is_deleted": False,
        "created_at": now,
        "updated_at": now,
    })

    res = db.deals.insert_one(doc)
    deal_id = str(res.inserted_id)

    if payload.assigned_to and payload.assigned_to != current_user["id"]:
        create_notification(
            db, org_id, payload.assigned_to,
            "New Deal Assigned",
            f"Deal '{payload.title}' (${payload.value:,.2f}) assigned to you",
            category="deal",
            link="/deals",
        )

    log_audit(db, org_id, current_user["id"], "create", "deal", deal_id, {"title": payload.title})
    return serialize_doc(db.deals.find_one({"_id": res.inserted_id}))


@router.put("/{deal_id}")
def update_deal(
    deal_id: str,
    payload: DealUpdate,
    current_user: dict = Depends(require_permission("deals:update")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    oid = parse_object_id(deal_id, "deal ID")
    existing = db.deals.find_one({"_id": oid, "organization_id": org_id, "is_deleted": {"$ne": True}})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deal not found")

    updates = {k: v for k, v in payload.model_dump(exclude_unset=True).items() if v is not None}
    if "stage" in updates and "probability" not in updates:
        if updates["stage"] in STAGE_DEFAULT_PROB:
            updates["probability"] = STAGE_DEFAULT_PROB[updates["stage"]]
    updates["updated_at"] = utc_now()

    db.deals.update_one({"_id": oid, "organization_id": org_id}, {"$set": updates})

    # If deal moved to Won, update customer lifetime_value
    if updates.get("stage") == "Won" and existing.get("stage") != "Won" and existing.get("customer_id"):
        cust_oid = parse_object_id(existing["customer_id"], "customer ID")
        deal_val = updates.get("value", existing.get("value", 0))
        db.customers.update_one(
            {"_id": cust_oid, "organization_id": org_id},
            {"$inc": {"lifetime_value": deal_val}},
        )

    log_audit(db, org_id, current_user["id"], "update", "deal", deal_id, {"stage": updates.get("stage")})
    return serialize_doc(db.deals.find_one({"_id": oid}))


@router.delete("/{deal_id}")
def delete_deal(
    deal_id: str,
    current_user: dict = Depends(require_permission("deals:delete")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    oid = parse_object_id(deal_id, "deal ID")
    res = db.deals.update_one(
        {"_id": oid, "organization_id": org_id, "is_deleted": {"$ne": True}},
        {"$set": {"is_deleted": True, "updated_at": utc_now()}},
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deal not found")
    log_audit(db, org_id, current_user["id"], "delete", "deal", deal_id)
    return {"message": "Deal deleted successfully"}
