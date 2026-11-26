import logging
import os

from sqlalchemy.orm import Session

from app.models.models import PlatformSetting

logger = logging.getLogger(__name__)


class LLMService:
    def __init__(self, db: Session):
        self.db = db
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.local_model = os.getenv("NEUROSTACK_LOCAL_MODEL", "").strip()
        self.provider = self._get_provider()
        self.model = self.local_model if self.provider == "LOCAL" else os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    def _get_provider(self) -> str:
        setting = self.db.query(PlatformSetting).filter(PlatformSetting.setting_key == "ai_provider").first()
        choice = setting.setting_value.upper() if setting else "LOCAL"
        if choice == "OPENAI" and self.api_key:
            return "OPENAI"
        if choice == "LOCAL" and self.local_model:
            return "LOCAL"
        return "unavailable"

    def client(self):
        from openai import DefaultHttpxClient, OpenAI

        if self.provider == "LOCAL":
            return OpenAI(
                base_url="http://127.0.0.1:8013/v1",
                api_key="local-runtime",
                http_client=DefaultHttpxClient(trust_env=False),
                timeout=35,
                max_retries=0,
            )
        return OpenAI(api_key=self.api_key, timeout=20, max_retries=0)

    def local_chat(self, messages: list[dict]) -> str | None:
        with self.client() as client:
            response = client.chat.completions.create(
                model=self.model, messages=messages, max_tokens=180, temperature=0,
            )
        return response.choices[0].message.content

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
