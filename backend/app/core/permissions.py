from enum import Enum
from typing import Dict, Set


class Role(str, Enum):
    SUPER_ADMIN = "super_admin"
    ORGANIZATION_OWNER = "organization_owner"
    ADMIN = "admin"
    SALES_MANAGER = "sales_manager"
    SALES_EXECUTIVE = "sales_executive"
    SUPPORT_AGENT = "support_agent"
    EMPLOYEE = "employee"


ROLE_PERMISSIONS: Dict[Role, Set[str]] = {
    Role.SUPER_ADMIN: {"*"},
    Role.ORGANIZATION_OWNER: {"*"},
    Role.ADMIN: {
        "org:read", "org:update",
        "users:read", "users:create", "users:update", "users:delete", "users:invite",
        "customers:read", "customers:create", "customers:update", "customers:delete", "customers:import", "customers:export",
        "leads:read", "leads:create", "leads:update", "leads:delete", "leads:convert", "leads:import", "leads:export",
        "deals:read", "deals:create", "deals:update", "deals:delete",
        "tasks:read", "tasks:create", "tasks:update", "tasks:delete",
        "employees:read", "employees:create", "employees:update", "employees:delete",
        "activities:read", "activities:create", "activities:update", "activities:delete",
        "tickets:read", "tickets:create", "tickets:update", "tickets:delete",
        "analytics:read", "ai:use", "settings:read", "settings:update", "audit:read",
        "discovery:read", "discovery:create", "calling:read", "calling:create",
        "campaigns:read", "campaigns:create", "campaigns:update",
        "recordings:read", "reports:read", "compliance:read", "compliance:update",
    },
    Role.SALES_MANAGER: {
        "org:read",
        "users:read",
        "customers:read", "customers:create", "customers:update", "customers:import", "customers:export",
        "leads:read", "leads:create", "leads:update", "leads:delete", "leads:convert", "leads:import", "leads:export",
        "deals:read", "deals:create", "deals:update", "deals:delete",
        "tasks:read", "tasks:create", "tasks:update", "tasks:delete",
        "employees:read",
        "activities:read", "activities:create", "activities:update",
        "tickets:read",
        "analytics:read", "ai:use",
        "discovery:read", "discovery:create", "calling:read", "calling:create",
        "campaigns:read", "campaigns:create", "campaigns:update",
        "recordings:read", "reports:read", "compliance:read",
    },
    Role.SALES_EXECUTIVE: {
        "org:read",
        "customers:read", "customers:create", "customers:update", "customers:export",
        "leads:read", "leads:create", "leads:update", "leads:convert",
        "deals:read", "deals:create", "deals:update",
        "tasks:read", "tasks:create", "tasks:update",
        "activities:read", "activities:create",
        "tickets:read",
        "analytics:read", "ai:use",
        "discovery:read", "discovery:create", "calling:read", "calling:create",
        "campaigns:read", "campaigns:create", "campaigns:update",
        "recordings:read", "reports:read", "compliance:read",
    },
    Role.SUPPORT_AGENT: {
        "org:read",
        "customers:read", "customers:update",
        "tasks:read", "tasks:create", "tasks:update",
        "activities:read", "activities:create",
        "tickets:read", "tickets:create", "tickets:update",
        "analytics:read", "ai:use",
    },
    Role.EMPLOYEE: {
        "org:read",
        "customers:read",
        "tasks:read", "tasks:create", "tasks:update",
        "activities:read", "activities:create",
        "tickets:read", "tickets:create",
        "analytics:read",
    },
}


def has_permission(role: str, permission: str) -> bool:
    try:
        role_enum = Role(role)
    except ValueError:
        return False
    perms = ROLE_PERMISSIONS.get(role_enum, set())
    return "*" in perms or permission in perms
