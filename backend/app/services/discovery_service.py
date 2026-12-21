import re
from typing import Any, Dict, List, Optional
from pymongo.database import Database
from app.utils.helpers import utc_now

PHONE_RE = re.compile(r"^\+?[1-9]\d{6,14}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalize_phone(phone: Optional[str]) -> Optional[str]:
    if not phone:
        return None
    cleaned = re.sub(r"[^\d+]", "", phone.strip())
    return cleaned if cleaned else None


def validate_phone(phone: Optional[str]) -> bool:
    norm = normalize_phone(phone)
    return bool(norm and PHONE_RE.match(norm))


def validate_email(email: Optional[str]) -> bool:
    if not email:
        return False
    return bool(EMAIL_RE.match(email.strip()))


class DirectoryProviderAdapter:
    """Provider-independent interface for authorized business directory APIs."""

    provider_name: str = "unconfigured"

    def search(self, filters: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "provider": self.provider_name,
            "configured": False,
            "records": [],
            "message": "No external business directory API key configured. Use authorized CSV import or configure a licensed directory provider.",
        }


directory_adapter = DirectoryProviderAdapter()


def ingest_business_records(
    db: Database,
    organization_id: str,
    user_id: str,
    records: List[Dict[str, Any]],
    source_name: str,
) -> Dict[str, int]:
    now = utc_now()
    inserted = 0
    duplicates = 0

    for raw in records:
        name = (raw.get("business_name") or raw.get("name") or "").strip()
        if not name:
            continue

        phone = normalize_phone(raw.get("phone"))
        email = (raw.get("email") or "").strip().lower() or None

        # Duplicate detection by phone or (name + city)
        dup_query: Dict[str, Any] = {"organization_id": organization_id}
        if phone:
            dup_query["phone"] = phone
        else:
            dup_query["business_name"] = name
            if raw.get("city"):
                dup_query["city"] = raw.get("city")

        if db.business_records.find_one(dup_query):
            duplicates += 1
            continue

        phone_valid = validate_phone(phone)
        email_valid = validate_email(email)

        doc = {
            "organization_id": organization_id,
            "business_name": name,
            "business_category": raw.get("business_category") or raw.get("category"),
            "industry": raw.get("industry"),
            "phone": phone,
            "phone_valid": phone_valid,
            "owner_name": raw.get("owner_name"),
            "email": email,
            "email_valid": email_valid,
            "website": raw.get("website"),
            "address": raw.get("address"),
            "city": raw.get("city"),
            "state": raw.get("state"),
            "postal_code": raw.get("postal_code"),
            "country": raw.get("country") or "IN",
            "data_source": source_name,
            "source_record_id": raw.get("source_record_id"),
            "verification_status": "Verified" if (phone_valid or email_valid) else "Needs Review",
            "converted_to_lead": False,
            "created_by": user_id,
            "created_at": now,
            "updated_at": now,
        }
        db.business_records.insert_one(doc)
        inserted += 1

    return {"inserted": inserted, "duplicates": duplicates}
