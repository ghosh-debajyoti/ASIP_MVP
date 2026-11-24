from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional


class BaseAIProvider(ABC):
    @abstractmethod
    def detect_labels(self, image_url: str) -> List[Dict[str, Any]]:
        """
        Detect visual labels for a given image.
        Returns list of dicts: [{"name": str, "confidence": float}]
        """
        pass
