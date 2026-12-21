# CRM Pro — MongoDB Database Schema

## Collections
- `organizations`: Tenant workspaces, slugs, plans, and settings
- `users`: User accounts, hashed passwords, roles, and `organization_id`
- `refresh_tokens`: SHA-256 hashed refresh tokens with TTL index
- `invitations`: Organization user invitations
- `customers`: Customer accounts, contacts, and lifetime value
- `leads`: Lead database, status, score, `consent_status`, `calling_eligible`
- `deals`: Sales pipeline deals, stages, probabilities, and values
- `tasks`: Follow-up tasks, priorities, due dates, and reminders
- `activities`: Unified call, meeting, email, and note timeline
- `tickets`: Customer support tickets and internal comments
- `notifications`: In-app notifications per user
- `audit_logs`: Security and compliance audit trail
- `ai_usage`: Gemini token usage per organization
- `business_records`, `discovery_jobs`: Business discovery engine
- `consent_records`, `suppression_lists`: Telecom & DND compliance
- `calling_campaigns`, `calling_queue`, `call_records`, `call_events`, `call_recordings`, `call_transcripts`, `call_reports`: AI Voice Calling & Reports
