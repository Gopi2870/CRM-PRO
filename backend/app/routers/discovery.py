import csv
import io
from typing import List, Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from pydantic import BaseModel, Field
from pymongo import DESCENDING
from pymongo.database import Database

from app.core.deps import get_db, require_permission
from app.services.discovery_service import directory_adapter, ingest_business_records
from app.utils.helpers import log_audit, parse_object_id, serialize_doc, serialize_docs, utc_now

router = APIRouter(prefix="/discovery", tags=["Business Discovery"])


class DiscoverySearchRequest(BaseModel):
    country: Optional[str] = "IN"
    state: Optional[str] = None
    city: Optional[str] = None
    postal_code: Optional[str] = None
    business_category: Optional[str] = None
    industry: Optional[str] = None
    business_name: Optional[str] = None
    max_results: int = Field(default=25, ge=1, le=200)


class PromoteToLeadsRequest(BaseModel):
    record_ids: List[str]
    assigned_to: Optional[str] = None


@router.get("/records")
def list_business_records(
    search: Optional[str] = None,
    industry: Optional[str] = None,
    city: Optional[str] = None,
    verification_status: Optional[str] = None,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=25, ge=1, le=100),
    current_user: dict = Depends(require_permission("discovery:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    query: dict = {"organization_id": org_id}
    if search:
        regex = {"$regex": search, "$options": "i"}
        query["$or"] = [{"business_name": regex}, {"phone": regex}, {"email": regex}, {"city": regex}]
    if industry:
        query["industry"] = industry
    if city:
        query["city"] = city
    if verification_status:
        query["verification_status"] = verification_status

    total = db.business_records.count_documents(query)
    skip = (page - 1) * limit
    docs = list(db.business_records.find(query).sort("created_at", DESCENDING).skip(skip).limit(limit))
    return {"items": serialize_docs(docs), "total": total, "page": page, "limit": limit}


@router.post("/search")
def search_businesses(
    payload: DiscoverySearchRequest,
    current_user: dict = Depends(require_permission("discovery:create")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    now = utc_now()
    result = directory_adapter.search(payload.model_dump())

    job_res = db.discovery_jobs.insert_one({
        "organization_id": org_id,
        "filters": payload.model_dump(),
        "provider": result["provider"],
        "status": "completed" if result["configured"] else "provider_unconfigured",
        "records_found": len(result["records"]),
        "message": result["message"],
        "created_by": current_user["id"],
        "created_at": now,
    })

    if result["records"]:
        ingest_summary = ingest_business_records(db, org_id, current_user["id"], result["records"], result["provider"])
    else:
        ingest_summary = {"inserted": 0, "duplicates": 0}

    return {
        "job_id": str(job_res.inserted_id),
        "configured": result["configured"],
        "message": result["message"],
        **ingest_summary,
    }


@router.post("/import/csv")
async def import_businesses_csv(
    file: UploadFile = File(...),
    current_user: dict = Depends(require_permission("discovery:create")),
    db: Database = Depends(get_db),
):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only CSV files are supported")

    content = await file.read()
    text = content.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    records = []
    for row in reader:
        records.append({
            "business_name": row.get("Business Name") or row.get("business_name") or row.get("Name") or row.get("name"),
            "business_category": row.get("Category") or row.get("business_category"),
            "industry": row.get("Industry") or row.get("industry"),
            "phone": row.get("Phone") or row.get("phone"),
            "owner_name": row.get("Owner") or row.get("owner_name"),
            "email": row.get("Email") or row.get("email"),
            "website": row.get("Website") or row.get("website"),
            "address": row.get("Address") or row.get("address"),
            "city": row.get("City") or row.get("city"),
            "state": row.get("State") or row.get("state"),
            "postal_code": row.get("Postal Code") or row.get("postal_code"),
            "country": row.get("Country") or row.get("country") or "IN",
        })

    org_id = current_user["organization_id"]
    summary = ingest_business_records(db, org_id, current_user["id"], records, "CSV Import")
    log_audit(db, org_id, current_user["id"], "import_businesses", "discovery", details=summary)
    return summary


@router.post("/promote-to-leads")
def promote_records_to_leads(
    payload: PromoteToLeadsRequest,
    current_user: dict = Depends(require_permission("leads:create")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    now = utc_now()
    created_count = 0

    for rid in payload.record_ids:
        oid = parse_object_id(rid, "business record ID")
        rec = db.business_records.find_one({"_id": oid, "organization_id": org_id})
        if not rec or rec.get("converted_to_lead"):
            continue

        db.leads.insert_one({
            "organization_id": org_id,
            "name": rec.get("owner_name") or rec["business_name"],
            "company": rec["business_name"],
            "phone": rec.get("phone"),
            "email": rec.get("email"),
            "industry": rec.get("industry"),
            "address": rec.get("address"),
            "source": f"Discovery ({rec.get('data_source', 'Directory')})",
            "status": "Verified" if rec.get("phone_valid") else "New",
            "consent_status": "Pending",
            "calling_eligible": False,
            "score": 40 if rec.get("phone_valid") else 15,
            "estimated_value": 0.0,
            "assigned_to": payload.assigned_to or current_user["id"],
            "business_record_id": rid,
            "created_by": current_user["id"],
            "is_deleted": False,
            "created_at": now,
            "updated_at": now,
        })
        db.business_records.update_one({"_id": oid}, {"$set": {"converted_to_lead": True, "updated_at": now}})
        created_count += 1

    return {"promoted": created_count}


@router.get("/jobs")
def list_discovery_jobs(
    current_user: dict = Depends(require_permission("discovery:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    docs = list(db.discovery_jobs.find({"organization_id": org_id}).sort("created_at", DESCENDING).limit(20))
    return {"items": serialize_docs(docs)}


@router.get("/sources")
def list_discovery_sources(current_user: dict = Depends(require_permission("discovery:read"))):
    return {
        "sources": [
            {"id": "csv_import", "name": "Authorized CSV Import", "status": "active"},
            {"id": directory_adapter.provider_name, "name": "External Directory API", "status": "unconfigured"},
        ]
    }


@router.get("/stats")
def get_discovery_stats(
    current_user: dict = Depends(require_permission("discovery:read")),
    db: Database = Depends(get_db),
):
    org_id = current_user["organization_id"]
    total = db.business_records.count_documents({"organization_id": org_id})
    verified = db.business_records.count_documents({"organization_id": org_id, "verification_status": "Verified"})
    promoted = db.business_records.count_documents({"organization_id": org_id, "converted_to_lead": True})
    return {"total": total, "verified": verified, "promoted": promoted}


@router.get("/export/csv")
def export_discovered_businesses_csv(
    current_user: dict = Depends(require_permission("discovery:read")),
    db: Database = Depends(get_db),
):
    from fastapi.responses import StreamingResponse
    org_id = current_user["organization_id"]
    docs = list(db.business_records.find({"organization_id": org_id}).sort("created_at", DESCENDING))
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Business Name", "Category", "Industry", "Phone", "Email", "City", "State", "Source", "Status"])
    for d in docs:
        writer.writerow([
            d.get("business_name", ""),
            d.get("business_category", ""),
            d.get("industry", ""),
            d.get("phone", ""),
            d.get("email", ""),
            d.get("city", ""),
            d.get("state", ""),
            d.get("data_source", ""),
            d.get("verification_status", ""),
        ])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=discovered_businesses.csv"},
    )
