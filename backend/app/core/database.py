from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.database import Database
from app.core.config import get_settings

_client: MongoClient | None = None
_db: Database | None = None


def get_mongo_client() -> MongoClient:
    global _client
    if _client is None:
        settings = get_settings()
        _client = MongoClient(settings.MONGODB_URI, serverSelectionTimeoutMS=5000)
    return _client


def get_database() -> Database:
    global _db
    if _db is None:
        settings = get_settings()
        _db = get_mongo_client()[settings.MONGODB_DB_NAME]
    return _db


def set_database_for_testing(db: Database) -> None:
    global _db
    _db = db


def close_mongo_connection() -> None:
    global _client, _db
    if _client is not None:
        _client.close()
        _client = None
        _db = None


def ensure_indexes(db: Database) -> None:
    """Create MongoDB indexes for all collections."""
    # Organizations
    db.organizations.create_index([("slug", ASCENDING)], unique=True)

    # Users
    db.users.create_index([("email", ASCENDING)], unique=True)
    db.users.create_index([("organization_id", ASCENDING)])

    # Refresh tokens
    db.refresh_tokens.create_index([("token_hash", ASCENDING)], unique=True)
    db.refresh_tokens.create_index([("user_id", ASCENDING)])
    db.refresh_tokens.create_index([("expires_at", ASCENDING)], expireAfterSeconds=0)

    # Invitations
    db.invitations.create_index([("token", ASCENDING)], unique=True)
    db.invitations.create_index([("organization_id", ASCENDING), ("email", ASCENDING)])

    # Customers
    db.customers.create_index([("organization_id", ASCENDING), ("email", ASCENDING)])
    db.customers.create_index([("organization_id", ASCENDING), ("status", ASCENDING)])
    db.customers.create_index([("organization_id", ASCENDING), ("created_at", DESCENDING)])

    # Leads
    db.leads.create_index([("organization_id", ASCENDING), ("status", ASCENDING)])
    db.leads.create_index([("organization_id", ASCENDING), ("assigned_to", ASCENDING)])
    db.leads.create_index([("organization_id", ASCENDING), ("score", DESCENDING)])

    # Deals
    db.deals.create_index([("organization_id", ASCENDING), ("stage", ASCENDING)])
    db.deals.create_index([("organization_id", ASCENDING), ("customer_id", ASCENDING)])
    db.deals.create_index([("organization_id", ASCENDING), ("assigned_to", ASCENDING)])

    # Tasks
    db.tasks.create_index([("organization_id", ASCENDING), ("status", ASCENDING)])
    db.tasks.create_index([("organization_id", ASCENDING), ("assigned_to", ASCENDING)])
    db.tasks.create_index([("organization_id", ASCENDING), ("due_date", ASCENDING)])

    # Activities / Communication
    db.activities.create_index([("organization_id", ASCENDING), ("entity_type", ASCENDING), ("entity_id", ASCENDING)])
    db.activities.create_index([("organization_id", ASCENDING), ("created_at", DESCENDING)])

    # Support Tickets
    db.tickets.create_index([("organization_id", ASCENDING), ("status", ASCENDING)])
    db.tickets.create_index([("organization_id", ASCENDING), ("customer_id", ASCENDING)])
    db.tickets.create_index([("organization_id", ASCENDING), ("assigned_to", ASCENDING)])

    # Notifications
    db.notifications.create_index([("organization_id", ASCENDING), ("user_id", ASCENDING), ("is_read", ASCENDING)])

    # Audit Logs
    db.audit_logs.create_index([("organization_id", ASCENDING), ("created_at", DESCENDING)])

    # AI Usage
    db.ai_usage.create_index([("organization_id", ASCENDING), ("created_at", DESCENDING)])

    # Business Discovery & Records
    db.business_records.create_index([("organization_id", ASCENDING), ("phone", ASCENDING)])
    db.business_records.create_index([("organization_id", ASCENDING), ("industry", ASCENDING)])
    db.discovery_jobs.create_index([("organization_id", ASCENDING), ("created_at", DESCENDING)])

    # Compliance & Consent
    db.consent_records.create_index([("organization_id", ASCENDING), ("lead_id", ASCENDING)])
    db.suppression_lists.create_index([("organization_id", ASCENDING), ("phone", ASCENDING)], unique=True)

    # AI Voice Calling, Campaigns, Recordings & Reports
    db.calling_campaigns.create_index([("organization_id", ASCENDING), ("status", ASCENDING)])
    db.calling_queue.create_index([("organization_id", ASCENDING), ("campaign_id", ASCENDING), ("status", ASCENDING)])
    db.call_records.create_index([("organization_id", ASCENDING), ("lead_id", ASCENDING)])
    db.call_records.create_index([("provider_call_sid", ASCENDING)], sparse=True)
    db.call_events.create_index([("provider_event_id", ASCENDING)], unique=True, sparse=True)
    db.call_recordings.create_index([("organization_id", ASCENDING), ("call_id", ASCENDING)])
    db.call_reports.create_index([("organization_id", ASCENDING), ("call_id", ASCENDING)])
    db.follow_ups.create_index([("organization_id", ASCENDING), ("scheduled_at", ASCENDING)])
