import base64
import json
import time
from typing import Dict, Any, Optional
import httpx

from app.core.config import settings
from app.core.exceptions import (
    AIProviderConfigurationError,
    AIProviderError,
    ValidationErrorException,
)
from app.services.ai.base import BaseAIProvider, CLASSIFICATION_CATEGORIES


GEMINI_RESPONSE_SCHEMA: Dict[str, Any] = {
    "type": "OBJECT",
    "properties": {
        "description": {"type": "STRING"},
        "uncertain": {"type": "BOOLEAN"},
        "uncertainty_reason": {"type": "STRING", "nullable": True},
        "categories": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "name": {"type": "STRING"},
                    "confidence": {"type": "NUMBER"},
                },
                "required": ["name", "confidence"],
            },
        },
        "wildlife_metadata": {
            "type": "OBJECT",
            "properties": {
                "species_common": {"type": "STRING", "nullable": True},
                "species_scientific": {"type": "STRING", "nullable": True},
                "behaviour": {"type": "STRING", "nullable": True},
                "habitat": {"type": "STRING", "nullable": True},
                "location": {"type": "STRING", "nullable": True},
                "capture_date": {"type": "STRING", "nullable": True},
                "research_context": {"type": "STRING", "nullable": True},
            },
        },
        "objects_and_scenes": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "name": {"type": "STRING"},
                    "confidence": {"type": "NUMBER"},
                },
                "required": ["name", "confidence"],
            },
        },
        "visual_characteristics": {
            "type": "ARRAY",
            "items": {"type": "STRING"},
        },
        "keywords": {
            "type": "ARRAY",
            "items": {"type": "STRING"},
        },
        "image_quality": {
            "type": "OBJECT",
            "properties": {
                "quality": {"type": "STRING"},
                "composition": {"type": "STRING"},
                "clarity_score": {"type": "NUMBER"},
            },
            "required": ["quality", "composition", "clarity_score"],
        },
    },
    "required": [
        "description",
        "uncertain",
        "categories",
        "wildlife_metadata",
        "objects_and_scenes",
        "visual_characteristics",
        "keywords",
        "image_quality",
    ],
}


class VisionAPIService(BaseAIProvider):
    """
    Real AI Vision provider backed by Google Gemini multimodal generateContent API.
    Strictly analyzes actual image bytes; never falls back to mock AI when configured.
    """

    BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(self, api_key: Optional[str] = None, model_name: Optional[str] = None):
        self.api_key = (api_key if api_key is not None else settings.GEMINI_API_KEY).strip()
        self.model_name = (model_name if model_name is not None else settings.AI_MODEL).strip() or "gemini-2.5-flash"

        if not self.api_key:
            raise AIProviderConfigurationError(
                "Real AI vision provider is enabled, but GEMINI_API_KEY is not configured. "
                "Set GEMINI_API_KEY in the environment or explicitly select AI_PROVIDER=mock for development."
            )

    @staticmethod
    def _build_prompt(context: Optional[Dict[str, Any]] = None) -> str:
        categories_list = "\n".join(f"- {c}" for c in CLASSIFICATION_CATEGORIES)
        return (
            "You are an expert wildlife conservation archivist and visual analyst for the Centre for Wildlife Studies (CWS).\n"
            "Analyze ONLY the actual visual content of the provided image.\n\n"
            "Rules:\n"
            "1. Do NOT fabricate species identifications, locations, dates, or environmental details that are not visually supported.\n"
            "2. If the image is blurry, dark, obstructed, blank, abstract, or visually ambiguous, set `uncertain` to true and explain why in `uncertainty_reason`.\n"
            "3. Assign one or more applicable classification categories ONLY from this exact list:\n"
            f"{categories_list}\n"
            "4. Populate `wildlife_metadata` (species_common, species_scientific, behaviour, habitat, location, capture_date, research_context) "
            "only when visually supported; otherwise use null.\n"
            "5. Identify visible objects/scenes, visual characteristics, searchable keywords, and image quality/composition with realistic confidence scores (0.0 to 1.0).\n"
            "Return strictly valid JSON matching the requested schema."
        )

    def analyze_image(
        self,
        image_bytes: bytes,
        mime_type: str = "image/jpeg",
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        if not image_bytes:
            raise ValidationErrorException("Cannot run AI vision analysis on empty image bytes.")

        encoded = base64.b64encode(image_bytes).decode("ascii")
        endpoint = f"{self.BASE_URL}/{self.model_name}:generateContent"

        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": self._build_prompt(context)},
                        {"inline_data": {"mime_type": mime_type or "image/jpeg", "data": encoded}},
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.1,
                "responseMimeType": "application/json",
                "responseSchema": GEMINI_RESPONSE_SCHEMA,
            },
        }

        max_retries = max(0, settings.AI_MAX_RETRIES)
        backoff = max(0.0, settings.AI_RETRY_BACKOFF_SECONDS)
        start_time = time.monotonic()
        last_error: Optional[str] = None

        for attempt in range(max_retries + 1):
            try:
                with httpx.Client(timeout=settings.AI_TIMEOUT_SECONDS) as client:
                    response = client.post(
                        endpoint,
                        headers={
                            "x-goog-api-key": self.api_key,
                            "Content-Type": "application/json",
                        },
                        json=payload,
                    )

                if response.status_code == 429:
                    last_error = "AI provider rate limit exceeded (HTTP 429)."
                    if attempt < max_retries:
                        time.sleep(backoff * (2 ** attempt))
                        continue
                    raise AIProviderError(last_error, status_code=429)

                if response.status_code >= 500:
                    last_error = f"AI provider upstream error (HTTP {response.status_code})."
                    if attempt < max_retries:
                        time.sleep(backoff * (2 ** attempt))
                        continue
                    raise AIProviderError(last_error, status_code=502)

                if response.status_code >= 400:
                    detail = response.text[:300]
                    raise AIProviderError(
                        f"AI provider rejected request (HTTP {response.status_code}): {detail}",
                        status_code=502,
                    )

                body = response.json()
                candidates = body.get("candidates") or []
                if not candidates:
                    raise AIProviderError("AI provider returned no analysis candidates.")

                parts = candidates[0].get("content", {}).get("parts", [])
                text_parts = [p.get("text", "") for p in parts if isinstance(p, dict) and p.get("text")]
                raw_text = "".join(text_parts).strip()
                if not raw_text:
                    raise AIProviderError("AI provider returned an empty analysis response.")

                parsed = json.loads(raw_text)
                elapsed_ms = int((time.monotonic() - start_time) * 1000)
                return self.normalize_analysis_result(parsed, model_name=self.model_name, processing_ms=elapsed_ms)

            except AIProviderError:
                raise
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last_error = f"AI provider network/timeout error: {exc}"
                if attempt < max_retries:
                    time.sleep(backoff * (2 ** attempt))
                    continue
                raise AIProviderError(last_error, status_code=504)
            except json.JSONDecodeError as exc:
                raise AIProviderError(f"AI provider returned invalid JSON: {exc}", status_code=502)

        raise AIProviderError(last_error or "AI provider failed after retries.")
