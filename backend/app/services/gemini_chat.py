import logging
import os
import re

import requests

from app.services.warehouse_chat import REPLENISH, SCENARIO

logger = logging.getLogger(__name__)

MODEL_NAME = re.compile(r"gemini-[a-z0-9][a-z0-9.-]*")
PRIVATE_REQUEST = re.compile(
    r"\b(?:my|our|this|the)\s+(?:warehouse|inventory|stock|sales|expenses|revenue|financial|supplier|orders?)\b"
    r"|\b(?:sku|low stock|on hand|reorder point [0-9]+|warehouse (?:stock|demand|records|issues?|problems?|diagnosis|health|summary)"
    r"|diagnose (?:the )?warehouse|(?:financial|finacial) (?:document|report|statement)"
    r"|demand forecast for|(?:when (?:do|does|will)\b.{0,100})expire"
    r"|how (?:many|much) (?:units?|packs?|bags?|boxes|cartons?|cases?)\b.{0,100}\bleft)\b",
    re.I,
)


def response(text: str, provider: str = "NeuroStack guide") -> dict:
    return {"text": text, "provider": provider, "sources": [], "confidence_score": None}


def is_warehouse_request(text: str) -> bool:
    return bool(PRIVATE_REQUEST.search(text) or SCENARIO.search(text) or REPLENISH.search(text))


def answer_general(message: str, history: list[dict]) -> dict:
    if is_warehouse_request(message):
        return {**response("I’ll check the warehouse records."), "route": "warehouse"}

    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key or os.getenv("NEUROSTACK_GEMINI_ENABLED", "").lower() != "true":
        return response("Gemini is waiting for administrator setup. Warehouse chat is available now.")

    model = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite").strip()
    if not MODEL_NAME.fullmatch(model):
        return response("Gemini is waiting for a valid model setting.")

    # The browser keeps a separate transcript for this mode. The warehouse
    # transcript, database results and files are never supplied by the server.
    turns = [turn for turn in history if not is_warehouse_request(turn["content"])]
    turns.append({"role": "user", "content": message})
    contents = [
        {"role": "model" if turn["role"] == "assistant" else "user", "parts": [{"text": turn["content"]}]}
        for turn in turns
    ]
    try:
        result = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            headers={"x-goog-api-key": key},
            json={
                "systemInstruction": {"parts": [{"text": "You are NeuroStack's general assistant. Answer plainly and use prior turns for context. You have no access to warehouse or financial records. Direct requests for them to Warehouse chat."}]},
                "contents": contents,
                "generationConfig": {"maxOutputTokens": 768},
            },
            timeout=(5, 25),
            allow_redirects=False,
        )
        if result.status_code == 429:
            return response("Gemini reached its API quota. Try again later.")
        if not result.ok or result.is_redirect:
            logger.warning("Gemini request failed (HTTP %s).", result.status_code)
            return response("Gemini couldn’t reply. Check the API project’s access or try again.")

        candidates = result.json().get("candidates") or []
        parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
        text = "\n".join(part["text"] for part in parts if part.get("text") and not part.get("thought")).strip()
        return response(text, f"Gemini · {model}") if text else response("Gemini returned no reply. Try rephrasing.")
    except (requests.RequestException, ValueError, TypeError, AttributeError):
        logger.warning("Gemini request could not be completed.")
        return response("Gemini is temporarily unavailable. Try again shortly.")
