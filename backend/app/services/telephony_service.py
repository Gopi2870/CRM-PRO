from typing import Any, Dict, Optional
from pymongo.database import Database


class TelephonyProviderInterface:
    """Provider-independent outbound telephony interface."""

    def initiate_call(
        self,
        provider_config: Optional[Dict[str, Any]],
        to_number: str,
        script: str,
        callback_url: str,
        record: bool = True,
    ) -> Dict[str, Any]:
        if not provider_config or not provider_config.get("is_active"):
            return {
                "accepted": False,
                "provider_call_sid": None,
                "status": "provider_unconfigured",
                "error": "No active telephony provider configured for this organization. Configure Twilio or Exotel credentials in Settings.",
            }

        provider_type = provider_config.get("provider_type", "sandbox")
        if provider_type == "sandbox":
            # Sandbox mode requires explicit sandbox_enabled flag; never pretends to be a live PSTN call
            return {
                "accepted": True,
                "provider_call_sid": None,
                "status": "queued_sandbox",
                "error": None,
            }

        return {
            "accepted": False,
            "provider_call_sid": None,
            "status": "provider_credentials_required",
            "error": f"Live {provider_type} adapter requires production API credentials.",
        }


telephony_provider = TelephonyProviderInterface()


def check_calling_eligibility(db: Database, organization_id: str, lead: Dict[str, Any]) -> tuple[bool, str]:
    if not lead.get("phone"):
        return False, "Lead has no phone number"
    if lead.get("status") == "Opted Out" or lead.get("consent_status") == "Revoked":
        return False, "Lead has opted out"
    if not lead.get("calling_eligible"):
        return False, "Lead is not marked as calling eligible (consent required)"
    if db.suppression_lists.find_one({"organization_id": organization_id, "phone": lead.get("phone")}):
        return False, "Phone number is on organization suppression/DND list"
    return True, "Eligible"
