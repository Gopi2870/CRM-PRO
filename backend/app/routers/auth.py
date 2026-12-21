import re
from datetime import timedelta
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.database import Database

from app.core.deps import get_current_user, get_db, require_permission
from app.core.permissions import Role
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_secure_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.schemas.auth import (
    AcceptInvitationRequest,
    ForgotPasswordRequest,
    InviteUserRequest,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    ResetPasswordRequest,
)
from app.utils.helpers import log_audit, serialize_doc, utc_now

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "org"


def _issue_tokens(db: Database, user_id: str, org_id: str, role: str) -> dict:
    access_token = create_access_token(subject=user_id, organization_id=org_id, role=role)
    refresh_token, expires_at = create_refresh_token(subject=user_id, organization_id=org_id)
    db.refresh_tokens.insert_one({
        "user_id": user_id,
        "organization_id": org_id,
        "token_hash": hash_token(refresh_token),
        "expires_at": expires_at,
        "revoked": False,
        "created_at": utc_now(),
    })
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Database = Depends(get_db)):
    email = payload.email.lower().strip()
    if db.users.find_one({"email": email}):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    base_slug = _slugify(payload.organization_name)
    slug = base_slug
    counter = 1
    while db.organizations.find_one({"slug": slug}):
        slug = f"{base_slug}-{counter}"
        counter += 1

    now = utc_now()
    org_res = db.organizations.insert_one({
        "name": payload.organization_name.strip(),
        "slug": slug,
        "plan": "pro",
        "settings": {
            "pipeline_stages": ["Prospecting", "Qualification", "Proposal", "Negotiation", "Won", "Lost"],
            "lead_sources": ["Website", "Referral", "LinkedIn", "Cold Call", "Email Campaign", "Event", "Partner"],
            "task_categories": ["Follow-up", "Call", "Meeting", "Demo", "Proposal", "Support", "Internal"],
            "currency": "USD",
            "ai_enabled": True,
        },
        "created_at": now,
        "updated_at": now,
    })
    org_id = str(org_res.inserted_id)

    user_res = db.users.insert_one({
        "full_name": payload.full_name.strip(),
        "email": email,
        "password_hash": hash_password(payload.password),
        "organization_id": org_id,
        "role": Role.ORGANIZATION_OWNER.value,
        "department": "Executive",
        "designation": "Owner",
        "is_active": True,
        "email_verified": True,
        "created_at": now,
        "updated_at": now,
    })
    user_id = str(user_res.inserted_id)

    log_audit(db, org_id, user_id, "register", "organization", org_id, {"email": email})
    tokens = _issue_tokens(db, user_id, org_id, Role.ORGANIZATION_OWNER.value)

    user_doc = db.users.find_one({"_id": user_res.inserted_id}, {"password_hash": 0})
    org_doc = db.organizations.find_one({"_id": org_res.inserted_id})

    return {
        **tokens,
        "user": serialize_doc(user_doc),
        "organization": serialize_doc(org_doc),
    }


@router.post("/login")
def login(payload: LoginRequest, db: Database = Depends(get_db)):
    email = payload.email.lower().strip()
    user = db.users.find_one({"email": email})
    if not user or not verify_password(payload.password, user.get("password_hash", "")):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    if not user.get("is_active", True):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is deactivated")

    user_id = str(user["_id"])
    org_id = str(user["organization_id"])
    role = user.get("role", Role.EMPLOYEE.value)

    tokens = _issue_tokens(db, user_id, org_id, role)
    log_audit(db, org_id, user_id, "login", "user", user_id)

    user_safe = {k: v for k, v in user.items() if k != "password_hash"}
    org_doc = db.organizations.find_one({"_id": ObjectId(org_id)}) if ObjectId.is_valid(org_id) else None

    return {
        **tokens,
        "user": serialize_doc(user_safe),
        "organization": serialize_doc(org_doc),
    }


@router.post("/refresh")
def refresh_token(payload: RefreshRequest, db: Database = Depends(get_db)):
    decoded = decode_token(payload.refresh_token)
    if not decoded or decoded.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    token_h = hash_token(payload.refresh_token)
    stored = db.refresh_tokens.find_one({"token_hash": token_h, "revoked": False})
    if not stored:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token revoked or expired")

    # Rotate: revoke old token
    db.refresh_tokens.update_one({"_id": stored["_id"]}, {"$set": {"revoked": True}})

    user_id = decoded["sub"]
    user = db.users.find_one({"_id": ObjectId(user_id), "is_active": True})
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")

    return _issue_tokens(db, user_id, str(user["organization_id"]), user.get("role", Role.EMPLOYEE.value))


@router.post("/logout")
def logout(payload: RefreshRequest, db: Database = Depends(get_db)):
    token_h = hash_token(payload.refresh_token)
    db.refresh_tokens.update_one({"token_hash": token_h}, {"$set": {"revoked": True}})
    return {"message": "Logged out successfully"}


@router.get("/me")
def get_me(current_user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    user_safe = {k: v for k, v in current_user.items() if k != "password_hash"}
    org_id = current_user["organization_id"]
    org_doc = db.organizations.find_one({"_id": ObjectId(org_id)}) if ObjectId.is_valid(org_id) else None
    return {
        "user": serialize_doc(user_safe),
        "organization": serialize_doc(org_doc),
    }


@router.get("/sessions")
def list_active_sessions(current_user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    sessions = list(
        db.refresh_tokens.find(
            {"user_id": current_user["id"], "revoked": False},
            {"token_hash": 0},
        )
    )
    return {"items": [serialize_doc(s) for s in sessions]}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Database = Depends(get_db)):
    email = payload.email.lower().strip()
    user = db.users.find_one({"email": email})
    if user:
        raw_token = generate_secure_token(32)
        db.password_resets.insert_one({
            "user_id": str(user["_id"]),
            "token_hash": hash_token(raw_token),
            "expires_at": utc_now() + timedelta(hours=1),
            "used": False,
            "created_at": utc_now(),
        })
    return {"message": "If an account with that email exists, password reset instructions have been generated."}


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Database = Depends(get_db)):
    token_h = hash_token(payload.token)
    reset_doc = db.password_resets.find_one({"token_hash": token_h, "used": False})
    if not reset_doc or reset_doc["expires_at"].replace(tzinfo=None) < utc_now().replace(tzinfo=None):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset token")

    db.users.update_one(
        {"_id": ObjectId(reset_doc["user_id"])},
        {"$set": {"password_hash": hash_password(payload.new_password), "updated_at": utc_now()}},
    )
    db.password_resets.update_one({"_id": reset_doc["_id"]}, {"$set": {"used": True}})
    return {"message": "Password reset successfully"}


@router.post("/invitations", status_code=status.HTTP_201_CREATED)
def invite_user(
    payload: InviteUserRequest,
    current_user: dict = Depends(require_permission("users:invite")),
    db: Database = Depends(get_db),
):
    email = payload.email.lower().strip()
    if db.users.find_one({"email": email}):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User with this email already exists")

    try:
        Role(payload.role)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid role specified")

    token = generate_secure_token(24)
    now = utc_now()
    inv_res = db.invitations.insert_one({
        "organization_id": current_user["organization_id"],
        "email": email,
        "role": payload.role,
        "department": payload.department,
        "designation": payload.designation,
        "token": token,
        "invited_by": current_user["id"],
        "status": "pending",
        "expires_at": now + timedelta(days=7),
        "created_at": now,
    })
    log_audit(db, current_user["organization_id"], current_user["id"], "invite_user", "invitation", str(inv_res.inserted_id), {"email": email})
    inv_doc = db.invitations.find_one({"_id": inv_res.inserted_id})
    return serialize_doc(inv_doc)


@router.post("/invitations/accept", status_code=status.HTTP_201_CREATED)
def accept_invitation(payload: AcceptInvitationRequest, db: Database = Depends(get_db)):
    inv = db.invitations.find_one({"token": payload.token, "status": "pending"})
    if not inv:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or already used invitation")

    if db.users.find_one({"email": inv["email"]}):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    now = utc_now()
    user_res = db.users.insert_one({
        "full_name": payload.full_name.strip(),
        "email": inv["email"],
        "password_hash": hash_password(payload.password),
        "organization_id": inv["organization_id"],
        "role": inv["role"],
        "department": inv.get("department"),
        "designation": inv.get("designation"),
        "is_active": True,
        "email_verified": True,
        "created_at": now,
        "updated_at": now,
    })
    db.invitations.update_one({"_id": inv["_id"]}, {"$set": {"status": "accepted", "accepted_at": now}})

    user_id = str(user_res.inserted_id)
    tokens = _issue_tokens(db, user_id, inv["organization_id"], inv["role"])
    user_doc = db.users.find_one({"_id": user_res.inserted_id}, {"password_hash": 0})
    return {**tokens, "user": serialize_doc(user_doc)}
