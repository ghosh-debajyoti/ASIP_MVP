import os
from typing import List, Dict, Any, Optional
from app.services.drive.base import BaseDriveAdapter
from app.core.config import settings


class RealGoogleDriveAdapter(BaseDriveAdapter):
    """
    Live Google Drive API adapter using official google-api-python-client.
    Connects with Service Account or OAuth credentials.
    """

    def __init__(self):
        self.service = None
        self._init_service()

    def _init_service(self):
        try:
            from google.oauth2 import service_account
            from googleapiclient.discovery import build

            creds_file = settings.GOOGLE_APPLICATION_CREDENTIALS
            if creds_file and os.path.exists(creds_file):
                creds = service_account.Credentials.from_service_account_file(
                    creds_file,
                    scopes=[settings.GOOGLE_DRIVE_SCOPES],
                )
                self.service = build("drive", "v3", credentials=creds)
        except Exception:
            self.service = None

    def is_connected(self) -> bool:
        return self.service is not None

    def list_media_files(self, page_size: int = 100, page_token: Optional[str] = None) -> Dict[str, Any]:
        if not self.service:
            raise ConnectionError("Google Drive service client is not connected.")

        query = (
            "trashed = false and ("
            "mimeType contains 'image/' or "
            "mimeType contains 'video/'"
            ")"
        )
        fields = "nextPageToken, files(id, name, mimeType, webViewLink, thumbnailLink, size, createdTime, modifiedTime)"

        results = (
            self.service.files()
            .list(
                q=query,
                pageSize=page_size,
                pageToken=page_token,
                fields=fields,
            )
            .execute()
        )

        files = results.get("files", [])
        next_token = results.get("nextPageToken")
        return {
            "files": files,
            "next_page_token": next_token,
            "total_scanned": len(files),
        }
