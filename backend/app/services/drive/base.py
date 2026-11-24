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

    def get_start_page_token(self) -> str:
        """Retrieve initial page token for Drive Changes API tracking."""
        return "mock_start_token_1"

    def list_changes(self, page_token: str, page_size: int = 100) -> Dict[str, Any]:
        """
        Retrieve changes list from Google Drive Changes API.
        Returns:
            {
                "changes": List[Dict[str, Any]],
                "next_page_token": Optional[str],
                "new_start_page_token": Optional[str],
            }
        """
        return {"changes": [], "next_page_token": None, "new_start_page_token": page_token}
