from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional


class BaseDriveAdapter(ABC):
    @abstractmethod
    def is_connected(self) -> bool:
        """Check if Drive account credentials are configured and valid."""
        pass

    @abstractmethod
    def list_media_files(self, page_size: int = 100, page_token: Optional[str] = None) -> Dict[str, Any]:
        """
        List media files from authorised Google Drive folder.
        Returns:
            {
                "files": List[Dict[str, Any]],
                "next_page_token": Optional[str],
                "total_scanned": int
            }
        """
        pass
