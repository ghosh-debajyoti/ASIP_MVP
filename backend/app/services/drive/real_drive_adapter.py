import os
from typing import List, Dict, Any, Optional
from app.services.drive.base import BaseDriveAdapter
from app.core.config import settings


class RealGoogleDriveAdapter(BaseDriveAdapter):
    """
    Live Google Drive API v3 adapter using official google-api-python-client.
    Supports user OAuth 2.0 credentials (with automatic token refreshing)
    and optional service account fallback.
    """

    def __init__(
        self,
        access_token: Optional[str] = None,
        refresh_token: Optional[str] = None,
        token_expiry: Optional[Any] = None,
    ):
        self.access_token = access_token
        self.refresh_token = refresh_token
        self.service = None
        self._init_service()

    def _init_service(self):
        try:
            from google.oauth2.credentials import Credentials
            from google.auth.transport.requests import Request
            from googleapiclient.discovery import build

            if self.access_token or self.refresh_token:
                creds = Credentials(
                    token=self.access_token,
                    refresh_token=self.refresh_token,
                    token_uri="https://oauth2.googleapis.com/token",
                    client_id=settings.GOOGLE_CLIENT_ID,
                    client_secret=settings.GOOGLE_CLIENT_SECRET,
                    scopes=settings.GOOGLE_DRIVE_SCOPES.split(),
                )
                if creds.expired and creds.refresh_token:
                    try:
                        creds.refresh(Request())
                        self.access_token = creds.token
                    except Exception:
                        pass
                self.service = build("drive", "v3", credentials=creds)
                return

            # Fallback to Service Account if present
            from google.oauth2 import service_account

            creds_file = settings.GOOGLE_APPLICATION_CREDENTIALS
            if creds_file and os.path.exists(creds_file):
                creds = service_account.Credentials.from_service_account_file(
                    creds_file,
                    scopes=settings.GOOGLE_DRIVE_SCOPES.split(),
                )
                self.service = build("drive", "v3", credentials=creds)
        except Exception:
            self.service = None

    def is_connected(self) -> bool:
        return self.service is not None

    def list_files(
        self,
        folder_id: Optional[str] = None,
        search: Optional[str] = None,
        mime_filter: Optional[str] = None,
        page_size: int = 50,
        page_token: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not self.service:
            raise ConnectionError("Google Drive service client is not connected.")

        query_parts = ["trashed = false"]

        current_folder_id = folder_id if folder_id and folder_id != "root" else "root"
        if not search:
            query_parts.append(f"'{current_folder_id}' in parents")

        if search:
            clean_search = search.replace("'", "\\'")
            query_parts.append(f"name contains '{clean_search}'")

        if mime_filter:
            mf = mime_filter.lower()
            if mf == "image":
                query_parts.append("(mimeType contains 'image/' or mimeType = 'application/vnd.google-apps.folder')")
            elif mf == "video":
                query_parts.append("(mimeType contains 'video/' or mimeType = 'application/vnd.google-apps.folder')")
            elif mf == "pdf":
                query_parts.append("(mimeType = 'application/pdf' or mimeType = 'application/vnd.google-apps.folder')")
            elif mf == "document":
                query_parts.append("(mimeType = 'application/pdf' or mimeType contains 'document' or mimeType contains 'text' or mimeType = 'application/vnd.google-apps.folder')")

        query = " and ".join(query_parts)
        fields = "nextPageToken, files(id, name, mimeType, webViewLink, thumbnailLink, iconLink, size, createdTime, modifiedTime, parents)"

        results = (
            self.service.files()
            .list(
                q=query,
                pageSize=page_size,
                pageToken=page_token,
                fields=fields,
                orderBy="folder,name",
            )
            .execute()
        )

        raw_files = results.get("files", [])
        next_token = results.get("nextPageToken")

        files_formatted = []
        for f in raw_files:
            is_folder = f.get("mimeType") == "application/vnd.google-apps.folder"
            files_formatted.append({
                "id": f.get("id"),
                "name": f.get("name"),
                "mimeType": f.get("mimeType"),
                "is_folder": is_folder,
                "size": int(f.get("size")) if f.get("size") else None,
                "webViewLink": f.get("webViewLink"),
                "thumbnailLink": f.get("thumbnailLink"),
                "iconLink": f.get("iconLink"),
                "createdTime": f.get("createdTime"),
                "modifiedTime": f.get("modifiedTime"),
                "parent_id": f.get("parents", [None])[0] if f.get("parents") else None,
            })

        # Breadcrumbs
        breadcrumbs = [{"id": "root", "name": "My Google Drive"}]
        current_folder_meta = {"id": current_folder_id, "name": "My Google Drive"}
        if current_folder_id != "root":
            try:
                f_meta = self.service.files().get(fileId=current_folder_id, fields="id, name, parents").execute()
                folder_name = f_meta.get("name", current_folder_id)
                current_folder_meta = {"id": current_folder_id, "name": folder_name}
                breadcrumbs.append({"id": current_folder_id, "name": folder_name})
            except Exception:
                pass

        return {
            "files": files_formatted,
            "next_page_token": next_token,
            "current_folder": current_folder_meta,
            "breadcrumbs": breadcrumbs,
            "total_count": len(files_formatted),
        }

    def get_file_metadata(self, file_id: str) -> Optional[Dict[str, Any]]:
        if not self.service:
            raise ConnectionError("Google Drive service client is not connected.")
        try:
            fields = "id, name, mimeType, webViewLink, thumbnailLink, iconLink, size, createdTime, modifiedTime, parents"
            f = self.service.files().get(fileId=file_id, fields=fields).execute()
            return {
                "id": f.get("id"),
                "name": f.get("name"),
                "mimeType": f.get("mimeType"),
                "is_folder": f.get("mimeType") == "application/vnd.google-apps.folder",
                "size": int(f.get("size")) if f.get("size") else None,
                "webViewLink": f.get("webViewLink"),
                "thumbnailLink": f.get("thumbnailLink"),
                "iconLink": f.get("iconLink"),
                "createdTime": f.get("createdTime"),
                "modifiedTime": f.get("modifiedTime"),
                "parent_id": f.get("parents", [None])[0] if f.get("parents") else None,
            }
        except Exception:
            return None

    def list_media_files(self, page_size: int = 100, page_token: Optional[str] = None) -> Dict[str, Any]:
        """Backward-compatible method for background sync indexer."""
        res = self.list_files(mime_filter="image", page_size=page_size, page_token=page_token)
        return {
            "files": res.get("files", []),
            "next_page_token": res.get("next_page_token"),
            "total_scanned": res.get("total_count", 0),
        }

    def get_start_page_token(self) -> str:
        if not self.service:
            raise ConnectionError("Google Drive service client is not connected.")
        res = self.service.changes().getStartPageToken().execute()
        return res.get("startPageToken", "gdrive_start_token")

    def list_changes(self, page_token: str, page_size: int = 100) -> Dict[str, Any]:
        if not self.service:
            raise ConnectionError("Google Drive service client is not connected.")
        fields = "nextPageToken, newStartPageToken, changes(fileId, removed, file(id, name, mimeType, trashed, size, createdTime, modifiedTime, thumbnailLink, webViewLink, md5Checksum))"
        res = self.service.changes().list(
            pageToken=page_token,
            pageSize=page_size,
            includeRemoved=True,
            fields=fields,
        ).execute()
        return {
            "changes": res.get("changes", []),
            "next_page_token": res.get("nextPageToken"),
            "new_start_page_token": res.get("newStartPageToken"),
        }
