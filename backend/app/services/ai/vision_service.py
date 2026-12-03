import base64
import json
import logging
import time
from typing import Dict, Any, List, Optional
import httpx

from app.core.config import settings
from app.core.exceptions import (
    AIProviderConfigurationError,
    AIProviderError,
    ValidationErrorException,
)
from app.services.ai.base import BaseAIProvider, CLASSIFICATION_CATEGORIES

logger = logging.getLogger("cws.ai.vision")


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


class CloudVisionService(BaseAIProvider):
    """
    Official Google Cloud Vision API v1 provider (images:annotate).
    Extracts generic labels, localized objects + bounding boxes, dominant colors, and OCR text.
    Never exposes the API key in logs or responses and never confirms wildlife species automatically.
    """

    ANNOTATE_URL = "https://vision.googleapis.com/v1/images:annotate"
    MODEL_NAME = "google-cloud-vision-v1"

    def __init__(self, api_key: Optional[str] = None):
        if not settings.CLOUD_VISION_ENABLED:
            raise AIProviderConfigurationError(
                "Google Cloud Vision integration is disabled (CLOUD_VISION_ENABLED=False)."
            )
        raw_key = api_key if api_key is not None else settings.GOOGLE_CLOUD_VISION_API_KEY
        self.api_key = (raw_key or "").strip()
        self.model_name = self.MODEL_NAME

        if not self.api_key or len(self.api_key) < 16 or "YOUR_" in self.api_key:
            raise AIProviderConfigurationError(
                "GOOGLE_CLOUD_VISION_API_KEY is missing or invalid in backend configuration."
            )

    @staticmethod
    def resolve_requested_features(
        enable_labels: Optional[bool] = None,
        enable_objects: Optional[bool] = None,
        enable_properties: Optional[bool] = None,
        enable_ocr: Optional[bool] = None,
    ) -> List[Dict[str, Any]]:
        use_labels = settings.CLOUD_VISION_ENABLE_LABELS if enable_labels is None else enable_labels
        use_objects = settings.CLOUD_VISION_ENABLE_OBJECTS if enable_objects is None else enable_objects
        use_props = settings.CLOUD_VISION_ENABLE_PROPERTIES if enable_properties is None else enable_properties
        use_ocr = settings.CLOUD_VISION_ENABLE_OCR if enable_ocr is None else enable_ocr

        features: List[Dict[str, Any]] = []
        if use_labels:
            features.append({"type": "LABEL_DETECTION", "maxResults": 15})
        if use_objects:
            features.append({"type": "OBJECT_LOCALIZATION", "maxResults": 15})
        if use_props:
            features.append({"type": "IMAGE_PROPERTIES", "maxResults": 10})
        if use_ocr:
            features.append({"type": "TEXT_DETECTION"})

        if not features:
            raise ValidationErrorException(
                "At least one Cloud Vision feature (labels, objects, properties, or OCR) must be enabled."
            )
        return features

    @staticmethod
    def _rgb_to_hex(r: int, g: int, b: int) -> str:
        return f"#{max(0, min(255, r)):02x}{max(0, min(255, g)):02x}{max(0, min(255, b)):02x}"

    @classmethod
    def parse_annotate_response(
        cls,
        resp_item: Dict[str, Any],
        features_used: List[str],
        processing_ms: int,
    ) -> Dict[str, Any]:
        if resp_item.get("error"):
            err = resp_item["error"]
            code = err.get("code", 502)
            msg = str(err.get("message") or "Cloud Vision API returned an error for this image.")
            raise AIProviderError(
                f"Google Cloud Vision image error (code {code}): {msg}",
                status_code=429 if code == 429 or code == 8 else 502,
            )

        raw_labels = resp_item.get("labelAnnotations") or []
        labels_parsed: List[Dict[str, Any]] = []
        for lbl in raw_labels:
            desc = str(lbl.get("description") or "").strip()
            if not desc:
                continue
            conf = round(max(0.0, min(1.0, float(lbl.get("score") or 0.0))), 4)
            topicality = round(max(0.0, min(1.0, float(lbl.get("topicality") or conf))), 4)
            labels_parsed.append({
                "name": desc,
                "confidence": conf,
                "topicality": topicality,
            })

        raw_objects = resp_item.get("localizedObjectAnnotations") or []
        objects_parsed: List[Dict[str, Any]] = []
        for obj in raw_objects:
            name = str(obj.get("name") or "").strip()
            if not name:
                continue
            conf = round(max(0.0, min(1.0, float(obj.get("score") or 0.0))), 4)
            vertices = (obj.get("boundingPoly") or {}).get("normalizedVertices") or []
            bbox = [
                {
                    "x": round(max(0.0, min(1.0, float(v.get("x") or 0.0))), 4),
                    "y": round(max(0.0, min(1.0, float(v.get("y") or 0.0))), 4),
                }
                for v in vertices
                if isinstance(v, dict)
            ]
            objects_parsed.append({
                "name": name,
                "confidence": conf,
                "bounding_box": bbox,
            })

        raw_colors = (
            (resp_item.get("imagePropertiesAnnotation") or {})
            .get("dominantColors", {})
            .get("colors", [])
        )
        dominant_colors: List[Dict[str, Any]] = []
        for item in raw_colors[:8]:
            c = item.get("color") or {}
            r = int(round(float(c.get("red") or 0)))
            g = int(round(float(c.get("green") or 0)))
            b = int(round(float(c.get("blue") or 0)))
            dominant_colors.append({
                "rgb": {"r": r, "g": g, "b": b},
                "hex": cls._rgb_to_hex(r, g, b),
                "score": round(float(item.get("score") or 0.0), 4),
                "pixel_fraction": round(float(item.get("pixelFraction") or 0.0), 4),
            })

        full_text = ((resp_item.get("fullTextAnnotation") or {}).get("text") or "").strip()
        if not full_text:
            text_annotations = resp_item.get("textAnnotations") or []
            if text_annotations and isinstance(text_annotations[0], dict):
                full_text = str(text_annotations[0].get("description") or "").strip()
        extracted_text = full_text or None

        max_conf = max(
            [l["confidence"] for l in labels_parsed] + [o["confidence"] for o in objects_parsed] + [0.0]
        )
        has_findings = bool(labels_parsed or objects_parsed or extracted_text or dominant_colors)
        uncertain = (not has_findings) or (bool(labels_parsed or objects_parsed) and max_conf < 0.6)
        uncertainty_reason = None
        if not has_findings:
            uncertainty_reason = "Cloud Vision detected no labels, objects, text, or color properties."
        elif uncertain:
            uncertainty_reason = "Detected Cloud Vision features have low confidence (< 0.60) and require human review."

        # Build pending MediaTag list; generic Cloud Vision labels are NEVER auto-promoted to species
        unified_tags: List[Dict[str, Any]] = []
        seen_names = set()
        for lbl in labels_parsed:
            key = lbl["name"].lower()
            if key not in seen_names:
                seen_names.add(key)
                unified_tags.append({
                    "name": lbl["name"],
                    "confidence": round(lbl["confidence"], 2),
                    "category": "keyword",
                })
        for obj in objects_parsed:
            key = obj["name"].lower()
            if key not in seen_names:
                seen_names.add(key)
                unified_tags.append({
                    "name": obj["name"],
                    "confidence": round(obj["confidence"], 2),
                    "category": "object",
                })

        summary_parts = []
        if labels_parsed:
            summary_parts.append(
                "Labels: " + ", ".join(f"{l['name']} ({int(round(l['confidence'] * 100))}%)" for l in labels_parsed[:5])
            )
        if objects_parsed:
            summary_parts.append(
                "Objects: " + ", ".join(f"{o['name']} ({int(round(o['confidence'] * 100))}%)" for o in objects_parsed[:5])
            )
        if extracted_text:
            summary_parts.append(f"OCR text detected ({len(extracted_text)} chars)")

        return {
            "description": "; ".join(summary_parts) if summary_parts else "Cloud Vision analysis completed.",
            "categories": [],
            "wildlife_metadata": {
                "species_common": None,
                "species_scientific": None,
                "behaviour": None,
                "habitat": None,
                "location": None,
                "capture_date": None,
                "research_context": "Generic Cloud Vision detections require human review to confirm species.",
            },
            "objects_and_scenes": [{"name": o["name"], "confidence": round(o["confidence"], 2)} for o in objects_parsed],
            "visual_characteristics": [c["hex"] for c in dominant_colors],
            "keywords": [l["name"] for l in labels_parsed],
            "image_quality": {
                "quality": "uncertain" if uncertain else "good",
                "composition": "cloud-vision-v1",
                "clarity_score": round(max_conf, 2),
            },
            "uncertain": uncertain,
            "uncertainty_reason": uncertainty_reason,
            "labels": unified_tags,
            "model_name": cls.MODEL_NAME,
            "processing_ms": processing_ms,
            "cloud_vision": {
                "provider": cls.MODEL_NAME,
                "features_used": features_used,
                "labels": labels_parsed,
                "objects": objects_parsed,
                "dominant_colors": dominant_colors,
                "extracted_text": extracted_text,
                "review_required": True,
            },
        }

    def analyze_image(
        self,
        image_bytes: bytes,
        mime_type: str = "image/jpeg",
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        if not image_bytes:
            raise ValidationErrorException("Cannot run Cloud Vision analysis on empty image bytes.")

        ctx = context or {}
        features = self.resolve_requested_features(
            enable_labels=ctx.get("enable_labels"),
            enable_objects=ctx.get("enable_objects"),
            enable_properties=ctx.get("enable_properties"),
            enable_ocr=ctx.get("enable_ocr"),
        )
        features_used = [f["type"] for f in features]

        payload = {
            "requests": [
                {
                    "image": {"content": base64.b64encode(image_bytes).decode("ascii")},
                    "features": features,
                }
            ]
        }

        max_retries = max(0, settings.CLOUD_VISION_MAX_RETRIES)
        backoff = max(0.0, settings.CLOUD_VISION_RETRY_BACKOFF_SECONDS)
        start_time = time.monotonic()
        last_error: Optional[str] = None

        for attempt in range(max_retries + 1):
            try:
                with httpx.Client(timeout=settings.CLOUD_VISION_TIMEOUT_SECONDS) as client:
                    response = client.post(
                        self.ANNOTATE_URL,
                        headers={
                            "X-Goog-Api-Key": self.api_key,
                            "Content-Type": "application/json",
                        },
                        json=payload,
                    )

                if response.status_code == 429:
                    last_error = "Google Cloud Vision quota or rate limit exceeded (HTTP 429)."
                    logger.warning("Cloud Vision rate limit hit (attempt %d/%d)", attempt + 1, max_retries + 1)
                    if attempt < max_retries:
                        time.sleep(backoff * (2 ** attempt))
                        continue
                    raise AIProviderError(last_error, status_code=429)

                if response.status_code >= 500:
                    last_error = f"Google Cloud Vision upstream error (HTTP {response.status_code})."
                    logger.warning("Cloud Vision upstream error HTTP %s (attempt %d)", response.status_code, attempt + 1)
                    if attempt < max_retries:
                        time.sleep(backoff * (2 ** attempt))
                        continue
                    raise AIProviderError(last_error, status_code=502)

                if response.status_code in (400, 401, 403):
                    err_msg = "Google Cloud Vision rejected the request."
                    try:
                        err_body = response.json().get("error", {})
                        api_msg = str(err_body.get("message") or "")
                        reasons: List[str] = []
                        for detail_item in err_body.get("details") or []:
                            if isinstance(detail_item, dict) and detail_item.get("reason"):
                                reasons.append(str(detail_item["reason"]))
                        reason_tag = reasons[0] if reasons else ""
                        api_msg_lower = api_msg.lower()

                        if "api key not valid" in api_msg_lower or "api_key_invalid" in api_msg_lower or reason_tag == "API_KEY_INVALID":
                            raise AIProviderConfigurationError(
                                "Google Cloud Vision API key is invalid or unauthorized for Cloud Vision API v1."
                            )
                        if "quota" in api_msg_lower or "rate" in api_msg_lower:
                            raise AIProviderError("Google Cloud Vision quota exceeded.", status_code=429)

                        if reason_tag == "BILLING_DISABLED" or "billing" in api_msg_lower:
                            err_msg = (
                                "Google Cloud Vision rejected request (HTTP 403) [BILLING_DISABLED]: "
                                "Cloud Billing must be enabled on the Google Cloud project owning GOOGLE_CLOUD_VISION_API_KEY "
                                "(even within the free tier), or configure Gemini Vision (AI_PROVIDER=gemini)."
                            )
                        elif reason_tag == "SERVICE_DISABLED" or "has not been used in project" in api_msg_lower or "is disabled" in api_msg_lower:
                            err_msg = (
                                "Google Cloud Vision rejected request (HTTP 403) [SERVICE_DISABLED]: "
                                "Enable Cloud Vision API (vision.googleapis.com) in Google Cloud Console for the project owning GOOGLE_CLOUD_VISION_API_KEY."
                            )
                        elif reason_tag in ("API_KEY_SERVICE_BLOCKED", "API_KEY_HTTP_REFERRER_BLOCKED", "API_KEY_IP_ADDRESS_BLOCKED") or "permission denied on the service" in api_msg_lower:
                            label = reason_tag or "PERMISSION_DENIED"
                            err_msg = (
                                f"Google Cloud Vision rejected request (HTTP {response.status_code}) [{label}]: "
                                "Enable Cloud Vision API & Cloud Billing in Google Cloud Console and ensure GOOGLE_CLOUD_VISION_API_KEY "
                                "allows Cloud Vision API without HTTP referrer restrictions."
                            )
                        elif api_msg:
                            suffix = f" [{reason_tag}]" if reason_tag else ""
                            err_msg = f"Google Cloud Vision rejected request (HTTP {response.status_code}){suffix}: {api_msg[:200]}"
                    except (AIProviderConfigurationError, AIProviderError):
                        raise
                    except Exception:
                        pass
                    raise AIProviderError(err_msg, status_code=502 if response.status_code == 400 else 403)

                if response.status_code >= 400:
                    raise AIProviderError(
                        f"Google Cloud Vision request failed (HTTP {response.status_code}).",
                        status_code=502,
                    )

                body = response.json()
                responses = body.get("responses") or []
                if not responses:
                    raise AIProviderError("Google Cloud Vision returned an empty responses array.", status_code=502)

                elapsed_ms = int((time.monotonic() - start_time) * 1000)
                return self.parse_annotate_response(
                    responses[0],
                    features_used=features_used,
                    processing_ms=elapsed_ms,
                )

            except (AIProviderError, AIProviderConfigurationError):
                raise
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last_error = f"Google Cloud Vision network/timeout error: {type(exc).__name__}"
                logger.warning("Cloud Vision network/timeout (%s) on attempt %d", type(exc).__name__, attempt + 1)
                if attempt < max_retries:
                    time.sleep(backoff * (2 ** attempt))
                    continue
                raise AIProviderError(last_error, status_code=504)
            except json.JSONDecodeError as exc:
                raise AIProviderError(f"Google Cloud Vision returned invalid JSON: {exc}", status_code=502)

        raise AIProviderError(last_error or "Google Cloud Vision failed after retries.")
