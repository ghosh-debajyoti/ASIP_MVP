from typing import List, Dict, Any
from app.services.ai.base import BaseAIProvider


class MockAIProvider(BaseAIProvider):
    """
    Mock AI Provider simulating Google Cloud Vision API responses
    for wildlife images, maintaining strict separation of pending labels.
    """

    def detect_labels(self, image_url: str) -> List[Dict[str, Any]]:
        # Return realistic wildlife label candidates based on contextual cues
        url_lower = image_url.lower()

        if "elephant" in url_lower:
            return [
                {"name": "Asian Elephant", "confidence": 0.98},
                {"name": "Mammal", "confidence": 0.95},
                {"name": "Trunk", "confidence": 0.92},
                {"name": "Terrestrial animal", "confidence": 0.88},
                {"name": "Wildlife", "confidence": 0.85},
            ]
        elif "tiger" in url_lower:
            return [
                {"name": "Bengal Tiger", "confidence": 0.99},
                {"name": "Big cat", "confidence": 0.97},
                {"name": "Felidae", "confidence": 0.94},
                {"name": "Carnivore", "confidence": 0.91},
                {"name": "Whiskers", "confidence": 0.82},
            ]
        elif "leopard" in url_lower:
            return [
                {"name": "Leopard", "confidence": 0.96},
                {"name": "Felidae", "confidence": 0.93},
                {"name": "Wild cat", "confidence": 0.89},
                {"name": "Carnivore", "confidence": 0.85},
            ]
        else:
            return [
                {"name": "Wildlife", "confidence": 0.92},
                {"name": "Terrestrial animal", "confidence": 0.87},
                {"name": "Fauna", "confidence": 0.83},
                {"name": "Nature", "confidence": 0.79},
            ]
