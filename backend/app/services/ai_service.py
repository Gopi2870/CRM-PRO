from typing import Any, Dict, Optional
from pymongo.database import Database

from app.core.config import get_settings
from app.utils.helpers import utc_now


class AIProvider:
    """Configurable AI provider abstraction with Google Gemini support."""

    def __init__(self):
        self.settings = get_settings()

    @property
    def is_configured(self) -> bool:
        return bool(self.settings.GEMINI_API_KEY and self.settings.GEMINI_API_KEY.strip())

    def generate_text(
        self,
        prompt: str,
        system_instruction: str,
        db: Database,
        organization_id: str,
        user_id: str,
        feature: str,
    ) -> Dict[str, Any]:
        if not self.is_configured:
            return {
                "provider": "unconfigured",
                "model": "none",
                "content": None,
                "error": "GEMINI_API_KEY is not configured. Set GEMINI_API_KEY in backend/.env to enable live AI responses.",
            }

        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=self.settings.GEMINI_API_KEY)
            response = client.models.generate_content(
                model=self.settings.GEMINI_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    max_output_tokens=self.settings.AI_MAX_TOKENS_PER_REQUEST,
                    temperature=0.3,
                ),
            )
            text = response.text or ""
            tokens_used = 0
            if getattr(response, "usage_metadata", None):
                tokens_used = getattr(response.usage_metadata, "total_token_count", 0) or 0

            db.ai_usage.insert_one({
                "organization_id": organization_id,
                "user_id": user_id,
                "feature": feature,
                "model": self.settings.GEMINI_MODEL,
                "tokens_used": tokens_used,
                "created_at": utc_now(),
            })

            return {
                "provider": "gemini",
                "model": self.settings.GEMINI_MODEL,
                "content": text,
                "tokens_used": tokens_used,
                "error": None,
            }
        except Exception as exc:
            return {
                "provider": "gemini",
                "model": self.settings.GEMINI_MODEL,
                "content": None,
                "error": f"AI generation failed: {str(exc)}",
            }


ai_provider = AIProvider()
