# CRM Pro — Security & Telecom Compliance

- **Authentication**: Bcrypt password hashing, JWT access tokens, SHA-256 hashed refresh tokens with rotation.
- **Multi-Tenant Isolation**: Every tenant collection is scoped by `organization_id`.
- **RBAC**: 7-role permission enforcement via `require_permission(...)` on every protected endpoint.
- **Telecom & DND Compliance**: Outbound calls require explicit `calling_eligible=True` consent and are blocked if the phone number is on `suppression_lists`.
- **Secrets**: Never commit `.env` files, API keys, or recording credentials.
