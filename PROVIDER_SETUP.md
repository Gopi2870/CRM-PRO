# Provider Setup Guide (CRM Pro)

## 1. AI Provider (Google Gemini)
Set in `backend/.env`:
```env
GEMINI_API_KEY=your-gemini-api-key
GEMINI_MODEL=gemini-2.0-flash
```

## 2. Telephony Provider (Twilio / Exotel / Sandbox)
Outbound calling requires valid provider credentials and DLT/telecom compliance for your region.
- Store provider credentials in the `telephony_providers` collection (never in frontend code).
- Configure your provider's status webhook to `POST /api/v1/calling/webhooks/status` and recording webhook to `POST /api/v1/calling/webhooks/recording`.

## 3. Business Directory Provider
Configure your licensed directory API key in `backend/.env` or use the authorized CSV import on the **Business Discovery** page.
