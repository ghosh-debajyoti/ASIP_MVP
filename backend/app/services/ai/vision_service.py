import os
from typing import List, Dict, Any
from app.services.ai.base import BaseAIProvider
from app.services.ai.mock_ai_service import MockAIProvider
from app.core.config import settings


class VisionAPIService(BaseAIProvider):
    """
    Google Cloud Vision API integration.
    Falls back gracefully to MockAIProvider if GOOGLE_APPLICATION_CREDENTIALS
    or Vision API packages are not configured.
    """

    def __init__(self):
        self.client = None
        self._init_vision_client()

    def _init_vision_client(self):
        try:
            creds_path = settings.GOOGLE_APPLICATION_CREDENTIALS
            if creds_path and os.path.exists(creds_path):
                from google.cloud import vision
                self.client = vision.ImageAnnotatorClient()
        except Exception:
            self.client = None

    def detect_labels(self, image_url: str) -> List[Dict[str, Any]]:
        if not self.client:
            # Fallback to mock provider
            return MockAIProvider().detect_labels(image_url)

        try:
            from google.cloud import vision
            image = vision.Image()
            image.source.image_uri = image_url

            response = self.client.label_detection(image=image)
            labels = []
            for label in response.label_annotations:
                labels.append({
                    "name": label.description,
                    "confidence": round(label.score, 2),
                })
            return labels
        except Exception:
            return MockAIProvider().detect_labels(image_url)
