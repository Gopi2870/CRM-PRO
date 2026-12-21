from pymongo.database import Database
from app.core.database import ensure_indexes
from app.utils.helpers import utc_now


def run_migrations(db: Database) -> dict:
    """Run idempotent MongoDB schema and index migrations."""
    ensure_indexes(db)
    now = utc_now()
    db.schema_migrations.update_one(
        {"version": "001_initial_indexes"},
        {"$setOnInsert": {"applied_at": now}},
        upsert=True,
    )
    return {"status": "ok", "version": "001_initial_indexes"}
