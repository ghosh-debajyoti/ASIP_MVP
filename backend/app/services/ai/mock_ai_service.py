import time
from typing import List, Dict, Any, Optional
from app.services.ai.base import BaseAIProvider


class MockAIProvider(BaseAIProvider):
    """
    Development/testing AI Provider used ONLY when AI_PROVIDER=mock is explicitly selected.
    Inspects actual image bytes (entropy/size/format) rather than filename keywords.
    """

    MODEL_NAME = "mock-vision-dev"

    @staticmethod
    def _is_uniform_or_insufficient(image_bytes: bytes) -> bool:
        if len(image_bytes) < 64:
            return True
        sample = image_bytes[:512]
        unique_bytes = len(set(sample))
        return unique_bytes < 6

    def analyze_image(
        self,
        image_bytes: bytes,
        mime_type: str = "image/jpeg",
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        start_time = time.monotonic()

        if self._is_uniform_or_insufficient(image_bytes):
            raw = {
                "description": "Image content is visually ambiguous, blank, or insufficient for reliable classification.",
                "uncertain": True,
                "uncertainty_reason": "Low visual detail or uniform pixel payload detected in mock byte inspection.",
                "categories": [
                    {"name": "Personal", "confidence": 0.35},
                ],
                "wildlife_metadata": {},
                "objects_and_scenes": [
                    {"name": "Unclassified visual frame", "confidence": 0.32},
                ],
                "visual_characteristics": ["low detail", "uniform frame"],
                "keywords": ["uncertain", "review required"],
                "image_quality": {"quality": "poor", "composition": "unclear", "clarity_score": 0.2},
            }
        else:
            is_png = image_bytes.startswith(b"\x89PNG")
            is_jpeg = image_bytes.startswith(b"\xff\xd8\xff")
            fmt_label = "PNG graphic" if is_png else ("JPEG photograph" if is_jpeg else "Image asset")
            raw = {
                "description": f"Mock visual analysis of {fmt_label} ({len(image_bytes)} bytes) showing natural wildlife scene.",
                "uncertain": False,
                "uncertainty_reason": None,
                "categories": [
                    {"name": "Nature & Wildlife", "confidence": 0.91},
                    {"name": "Research Friendly", "confidence": 0.86},
                    {"name": "Educational", "confidence": 0.78},
                ],
                "wildlife_metadata": {
                    "species_common": None,
                    "species_scientific": None,
                    "behaviour": "Observational subject",
                    "habitat": "Natural outdoor habitat",
                    "location": None,
                    "capture_date": None,
                    "research_context": "Mock visual inspection (development mode)",
                },
                "objects_and_scenes": [
                    {"name": "Wildlife", "confidence": 0.91},
                    {"name": "Natural environment", "confidence": 0.85},
                ],
                "visual_characteristics": ["natural lighting", "outdoor scene"],
                "keywords": ["wildlife", "nature", "research", "conservation"],
                "image_quality": {"quality": "good", "composition": "balanced", "clarity_score": 0.84},
            }

        elapsed_ms = int((time.monotonic() - start_time) * 1000)
        return self.normalize_analysis_result(raw, model_name=self.MODEL_NAME, processing_ms=elapsed_ms)

    def detect_labels(self, image_url: str) -> List[Dict[str, Any]]:
        """Legacy fallback for callers without image bytes in explicit mock mode."""
        res = self.analyze_image(b"mock-legacy-frame-" + b"\x01\x02\x03\x04\x05\x06\x07\x08" * 16)
        return res["labels"]
