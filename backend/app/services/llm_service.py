import logging
import os

from sqlalchemy.orm import Session

from app.models.models import PlatformSetting

logger = logging.getLogger(__name__)


class LLMService:
    def __init__(self, db: Session):
        self.db = db
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.provider = self._get_provider()

    def _get_provider(self) -> str:
        setting = self.db.query(PlatformSetting).filter(PlatformSetting.setting_key == "ai_provider").first()
        if setting and setting.setting_value.upper() == "OPENAI" and self.api_key:
            return "OPENAI"
        return "unavailable"

    def client(self):
        from openai import OpenAI

        return OpenAI(api_key=self.api_key, timeout=20, max_retries=0)

    @staticmethod
    def unavailable() -> dict:
        return {
            "text": "The language model is unavailable. Open Inventory, Forecasts, or Expiry Center to review warehouse records directly.",
            "confidence_score": None,
            "sources": [],
            "provider": "Unavailable",
        }

    def generate_response(self, prompt: str, system_prompt: str = "You are the NeuroStack Executive Assistant.") -> dict:
        if self.provider != "OPENAI":
            return self.unavailable()
        try:
            response = self.client().chat.completions.create(
                model=self.model,
                messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": prompt}],
                max_completion_tokens=450,
            )
            text = response.choices[0].message.content
            if text:
                return {
                    "text": text,
                    "confidence_score": None,
                    "sources": [],
                    "provider": self.model,
                }
        except Exception as error:
            logger.warning("Model request unavailable (%s).", type(error).__name__)
        return self.unavailable()
