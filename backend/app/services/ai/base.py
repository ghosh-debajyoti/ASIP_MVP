from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional

CLASSIFICATION_CATEGORIES: List[str] = [
    "Research Friendly",
    "Social Media Friendly",
    "Professional",
    "Educational",
    "Marketing & Advertising",
    "Personal",
    "Nature & Wildlife",
    "Documents & Screenshots",
    "Events & Photography",
    "Creative & Design",
]

ALLOWED_CATEGORIES_MAP: Dict[str, str] = {c.lower(): c for c in CLASSIFICATION_CATEGORIES}


class BaseAIProvider(ABC):
    """Abstract base class for AI image understanding and classification providers."""

    @abstractmethod
    def analyze_image(
        self,
        image_bytes: bytes,
        mime_type: str = "image/jpeg",
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Analyze raw image bytes and return structured understanding:
        {
            "description": str,
            "categories": [{"name": str, "confidence": float}],
            "wildlife_metadata": {
                "species_common": Optional[str],
                "species_scientific": Optional[str],
                "behaviour": Optional[str],
                "habitat": Optional[str],
                "location": Optional[str],
                "capture_date": Optional[str],
                "research_context": Optional[str],
            },
            "objects_and_scenes": [{"name": str, "confidence": float}],
            "visual_characteristics": [str],
            "keywords": [str],
            "image_quality": {"quality": str, "composition": str, "clarity_score": float},
            "uncertain": bool,
            "uncertainty_reason": Optional[str],
            "labels": [{"name": str, "confidence": float, "category": str}],
            "model_name": str,
            "processing_ms": int,
        }
        """
        pass

    def detect_labels(self, image_url: str) -> List[Dict[str, Any]]:
        """Legacy URL-based label interface retained for interface compatibility."""
        return []

    @staticmethod
    def normalize_analysis_result(
        raw: Dict[str, Any],
        model_name: str,
        processing_ms: int,
    ) -> Dict[str, Any]:
        """Normalizes provider output into the canonical CWS SMART ARCHIVE schema."""
        uncertain = bool(raw.get("uncertain", False))
        uncertainty_reason = raw.get("uncertainty_reason")

        # Normalize categories strictly against allowed list
        categories: List[Dict[str, Any]] = []
        seen_cats = set()
        for item in raw.get("categories") or []:
            if isinstance(item, dict):
                name = str(item.get("name", "")).strip()
                conf = float(item.get("confidence", 0.0) or 0.0)
            else:
                name = str(item).strip()
                conf = 0.5
            canonical = ALLOWED_CATEGORIES_MAP.get(name.lower())
            if canonical and canonical not in seen_cats:
                seen_cats.add(canonical)
                categories.append({"name": canonical, "confidence": round(max(0.0, min(1.0, conf)), 2)})

        wm_raw = raw.get("wildlife_metadata") or {}
        wildlife_metadata = {
            "species_common": wm_raw.get("species_common") or None,
            "species_scientific": wm_raw.get("species_scientific") or None,
            "behaviour": wm_raw.get("behaviour") or None,
            "habitat": wm_raw.get("habitat") or None,
            "location": wm_raw.get("location") or None,
            "capture_date": wm_raw.get("capture_date") or None,
            "research_context": wm_raw.get("research_context") or None,
        }

        objects_and_scenes: List[Dict[str, Any]] = []
        for obj in raw.get("objects_and_scenes") or []:
            if isinstance(obj, dict) and obj.get("name"):
                objects_and_scenes.append({
                    "name": str(obj["name"]).strip(),
                    "confidence": round(max(0.0, min(1.0, float(obj.get("confidence", 0.5) or 0.5))), 2),
                })

        visual_characteristics = [str(v).strip() for v in (raw.get("visual_characteristics") or []) if str(v).strip()]
        keywords = [str(k).strip() for k in (raw.get("keywords") or []) if str(k).strip()]

        iq_raw = raw.get("image_quality") or {}
        image_quality = {
            "quality": str(iq_raw.get("quality") or ("low" if uncertain else "good")),
            "composition": str(iq_raw.get("composition") or "standard"),
            "clarity_score": round(max(0.0, min(1.0, float(iq_raw.get("clarity_score", 0.4 if uncertain else 0.8)))), 2),
        }

        # Build unified pending tag suggestions from categories, species, behaviour, habitat, objects
        labels: List[Dict[str, Any]] = []
        seen_labels = set()

        def _add_label(name: Optional[str], conf: float, cat: str) -> None:
            if not name:
                return
            clean = name.strip()
            if not clean or clean.lower() in seen_labels:
                return
            seen_labels.add(clean.lower())
            labels.append({"name": clean, "confidence": round(max(0.0, min(1.0, conf)), 2), "category": cat})

        for c in categories:
            _add_label(c["name"], c["confidence"], "category")
        if wildlife_metadata["species_common"]:
            _add_label(wildlife_metadata["species_common"], 0.65 if uncertain else 0.9, "species")
        if wildlife_metadata["behaviour"]:
            _add_label(wildlife_metadata["behaviour"], 0.6 if uncertain else 0.85, "behaviour")
        if wildlife_metadata["habitat"]:
            _add_label(wildlife_metadata["habitat"], 0.6 if uncertain else 0.85, "habitat")
        for obj in objects_and_scenes:
            _add_label(obj["name"], obj["confidence"], "object")
        for kw in keywords[:5]:
            _add_label(kw, 0.5 if uncertain else 0.75, "keyword")

        return {
            "description": str(raw.get("description") or "").strip(),
            "categories": categories,
            "wildlife_metadata": wildlife_metadata,
            "objects_and_scenes": objects_and_scenes,
            "visual_characteristics": visual_characteristics,
            "keywords": keywords,
            "image_quality": image_quality,
            "uncertain": uncertain,
            "uncertainty_reason": str(uncertainty_reason).strip() if uncertainty_reason else None,
            "labels": labels,
            "model_name": model_name,
            "processing_ms": processing_ms,
        }
