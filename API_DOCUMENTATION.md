# CRM Pro — API Documentation (`/api/v1`)

- `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me`, `GET /auth/sessions`
- `GET/POST /customers`, `GET/PUT/DELETE /customers/{id}`, `GET /customers/export/csv`, `POST /customers/import/csv`
- `GET/POST /leads`, `PUT/DELETE /leads/{id}`, `POST /leads/{id}/convert`, `POST /leads/{id}/assign`, `GET /leads/{id}/timeline`
- `GET/POST /deals`, `PUT/DELETE /deals/{id}`
- `GET/POST /tasks`, `PUT/DELETE /tasks/{id}`, `POST /tasks/{id}/remind`
- `GET /discovery/records`, `POST /discovery/search`, `POST /discovery/import/csv`, `GET /discovery/export/csv`, `POST /discovery/promote-to-leads`
- `POST /compliance/consent`, `GET/POST /compliance/suppression`
- `POST /calling/initiate`, `GET /calling/history`, `GET /calling/recordings`, `GET /calling/recordings/{id}`, `POST /calling/transcripts`, `GET /calling/{call_id}/transcript`
- `GET/POST /campaigns`, `POST /campaigns/{id}/action/{action}`, `GET /campaigns/{id}/stats`
- `GET /reports/calls`, `POST /reports/calls/{call_id}/generate`, `GET /reports/calls/export/csv`
- `GET /analytics/dashboard`, `GET /analytics/employees`, `GET /analytics/campaigns`, `GET /analytics/discovery`
- `GET/PUT /settings/organization`, `GET /settings/audit-logs`, `GET /settings/roles`, `PUT /settings/providers`
