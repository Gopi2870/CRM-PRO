from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.core.config import get_settings
from app.core.database import close_mongo_connection, ensure_indexes, get_database
from app.routers import (
    activities,
    ai,
    analytics,
    auth,
    calling,
    campaigns,
    compliance,
    customers,
    deals,
    discovery,
    employees,
    leads,
    notifications,
    reports,
    settings as settings_router,
    tasks,
    tickets,
)

settings = get_settings()
limiter = Limiter(key_func=get_remote_address, default_limits=["200/minute"])


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        db = get_database()
        ensure_indexes(db)
    except Exception:
        pass
    yield
    close_mongo_connection()


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="AI-Powered Multi-Tenant Customer Relationship Management Platform",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "healthy", "app": settings.APP_NAME, "env": settings.APP_ENV}


@app.get("/health/ready", tags=["Health"])
def readiness_check():
    try:
        db = get_database()
        db.command("ping")
        return {"status": "ready", "database": "connected"}
    except Exception as exc:
        return {"status": "degraded", "database": "unreachable", "detail": str(exc)}


prefix = settings.API_V1_PREFIX
app.include_router(auth.router, prefix=prefix)
app.include_router(customers.router, prefix=prefix)
app.include_router(leads.router, prefix=prefix)
app.include_router(deals.router, prefix=prefix)
app.include_router(tasks.router, prefix=prefix)
app.include_router(employees.router, prefix=prefix)
app.include_router(activities.router, prefix=prefix)
app.include_router(tickets.router, prefix=prefix)
app.include_router(analytics.router, prefix=prefix)
app.include_router(ai.router, prefix=prefix)
app.include_router(notifications.router, prefix=prefix)
app.include_router(settings_router.router, prefix=prefix)
app.include_router(discovery.router, prefix=prefix)
app.include_router(compliance.router, prefix=prefix)
app.include_router(calling.router, prefix=prefix)
app.include_router(campaigns.router, prefix=prefix)
app.include_router(reports.router, prefix=prefix)
