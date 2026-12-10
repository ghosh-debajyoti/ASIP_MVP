import json
import logging
import os
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import status
from googleapiclient.errors import HttpError

from app.core.config import settings
from app.core.exceptions import CWSException, ValidationErrorException
from app.services.drive.base import BaseDriveAdapter

logger = logging.getLogger("cws.drive")

FOLDER_MIME_TYPE = "application/vnd.google-apps.folder"

SUPPORTED_IMAGE_MIME_TYPES: List[str] = [
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/gif",
    "image/tiff",
    "image/heic",
]

DRIVE_FILE_FIELDS = (
    "id, name, mimeType, webViewLink, thumbnailLink, iconLink, "
    "size, createdTime, modifiedTime, parents, trashed"
)

_DRIVE_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{3,128}$")


def validate_drive_resource_id(resource_id: str, resource_label: str = "Drive resource") -> str:
    cleaned = (resource_id or "").strip()
    if not cleaned or not _DRIVE_ID_PATTERN.match(cleaned):
        raise ValidationErrorException(f"Invalid {resource_label} ID format.")
    return cleaned


def is_valid_api_key_value(api_key: Optional[str]) -> bool:
    if not api_key:
        return False
    cleaned = api_key.strip()
    return bool(cleaned and len(cleaned) >= 16 and "YOUR_" not in cleaned)


class RealGoogleDriveAdapter(BaseDriveAdapter):
    """
    Live Google Drive API v3 adapter using official google-api-python-client.
    Supports:
    - Public-resource operations via Google Drive API v3 API key (`developerKey`)
    - Future/OAuth user credentials (`access_token` / `refresh_token`)
    """

    def __init__(
        self,
        access_token: Optional[str] = None,
        refresh_token: Optional[str] = None,
        token_expiry: Optional[Any] = None,
        api_key: Optional[str] = None,
    ):
        self.access_token = access_token
        self.refresh_token = refresh_token
        self.token_expiry = token_expiry
        self.api_key = api_key.strip() if isinstance(api_key, str) else None
        self.service = None
        self.auth_mode: Optional[str] = None
        self._init_error: Optional[str] = None
        self._init_service()

    @staticmethod
    def _to_naive_utc(value: Optional[Any]) -> Optional[datetime]:
        if not value or not isinstance(value, datetime):
            return None
        if value.tzinfo is not None:
            return value.astimezone(timezone.utc).replace(tzinfo=None)
        return value

    def _init_service(self) -> None:
        try:
            from google.auth.transport.requests import Request
            from google.oauth2.credentials import Credentials
            from googleapiclient.discovery import build

            if self.access_token or self.refresh_token:
                creds = Credentials(
                    token=self.access_token,
                    refresh_token=self.refresh_token,
                    token_uri="https://oauth2.googleapis.com/token",
                    client_id=settings.GOOGLE_CLIENT_ID,
                    client_secret=settings.GOOGLE_CLIENT_SECRET,
                    scopes=settings.GOOGLE_DRIVE_SCOPES.split(),
                    expiry=self._to_naive_utc(self.token_expiry),
                )
                if creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                    self.access_token = creds.token
                self.service = build("drive", "v3", credentials=creds, cache_discovery=False)
                self.auth_mode = "oauth"
                return

            if self.api_key is not None:
                if not is_valid_api_key_value(self.api_key):
                    self._init_error = "Google Drive API key is missing or malformed."
                    self.service = None
                    return
                self.service = build("drive", "v3", developerKey=self.api_key, cache_discovery=False)
                self.auth_mode = "api_key"
                return

            # Optional explicit service account fallback if configured
            from google.oauth2 import service_account

            creds_file = settings.GOOGLE_APPLICATION_CREDENTIALS
            if creds_file and os.path.exists(creds_file):
                creds = service_account.Credentials.from_service_account_file(
                    creds_file,
                    scopes=settings.GOOGLE_DRIVE_SCOPES.split(),
                )
                self.service = build("drive", "v3", credentials=creds, cache_discovery=False)
                self.auth_mode = "service_account"
        except Exception as exc:
            # Never log credentials or API keys
            self._init_error = type(exc).__name__
            logger.warning("Failed to initialize Google Drive API v3 client: %s", type(exc).__name__)
            self.service = None

    def is_connected(self) -> bool:
        return self.service is not None

    def _ensure_connected(self) -> None:
        if not self.service:
            raise CWSException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                message="Google Drive API v3 client is not configured or unavailable.",
                error_code="DRIVE_NOT_CONFIGURED",
            )

    @staticmethod
    def _parse_http_error(exc: HttpError) -> Dict[str, Any]:
        http_status = getattr(getattr(exc, "resp", None), "status", 502)
        reason = ""
        message = ""
        raw_content = getattr(exc, "content", b"")
        if raw_content:
            try:
                text = raw_content.decode("utf-8") if isinstance(raw_content, (bytes, bytearray)) else str(raw_content)
                payload = json.loads(text)
                err_obj = payload.get("error", {})
                message = str(err_obj.get("message", ""))
                errors = err_obj.get("errors", [])
                if errors and isinstance(errors, list):
                    reason = str(errors[0].get("reason", ""))
            except Exception:
                pass
        return {"status": http_status, "reason": reason, "message": message}

    def _raise_mapped_http_error(self, exc: HttpError, operation: str) -> None:
        info = self._parse_http_error(exc)
        http_status = info["status"]
        reason = info["reason"]
        api_msg = info["message"]
        api_msg_lower = api_msg.lower()

        logger.warning(
            "Google Drive API v3 error during %s: status=%s reason=%s",
            operation,
            http_status,
            reason or "unknown",
        )

        if reason in ("keyInvalid", "keyExpired") or "api key not valid" in api_msg_lower or "api_key_invalid" in api_msg_lower:
            raise CWSException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                message="Google Drive API key is invalid or not authorized for Drive API v3.",
                error_code="DRIVE_API_KEY_INVALID",
            )

        if http_status == 429 or reason in (
            "rateLimitExceeded",
            "userRateLimitExceeded",
            "quotaExceeded",
            "dailyLimitExceeded",
        ):
            raise CWSException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                message="Google Drive API quota or rate limit exceeded. Please try again later.",
                error_code="DRIVE_QUOTA_EXCEEDED",
            )

        if http_status == 401:
            raise CWSException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                message="Google Drive authorization has expired or was revoked. Please reconnect your Google Drive account.",
                error_code="DRIVE_TOKEN_EXPIRED",
            )

        if http_status == 403:
            msg = (
                "Access denied by your connected Google Drive account for this resource."
                if self.auth_mode == "oauth"
                else "Access denied by Google Drive. Ensure the resource is publicly shared or connect your Google Drive account via OAuth 2.0."
            )
            raise CWSException(
                status_code=status.HTTP_403_FORBIDDEN,
                message=msg,
                error_code="DRIVE_PERMISSION_DENIED",
            )

        if http_status == 404:
            not_found_msg = (
                "Google Drive file or folder was not found in your authorized Drive."
                if self.auth_mode == "oauth"
                else "Google Drive file or folder was not found or is not publicly accessible."
            )
            raise CWSException(
                status_code=status.HTTP_404_NOT_FOUND,
                message=not_found_msg,
                error_code="DRIVE_RESOURCE_NOT_FOUND",
            )

        if http_status == 400:
            raise ValidationErrorException("Invalid Google Drive API query or parameter.")

        raise CWSException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            message="Google Drive API v3 request failed.",
            error_code="DRIVE_API_ERROR",
        )

    @staticmethod
    def _format_file_item(f: Dict[str, Any]) -> Dict[str, Any]:
        mime_type = f.get("mimeType") or ""
        is_folder = mime_type == FOLDER_MIME_TYPE
        raw_size = f.get("size")
        try:
            size_val = int(raw_size) if raw_size is not None else None
        except (TypeError, ValueError):
            size_val = None

        return {
            "id": f.get("id"),
            "name": f.get("name"),
            "mimeType": mime_type,
            "is_folder": is_folder,
            "size": size_val,
            "webViewLink": f.get("webViewLink"),
            "thumbnailLink": f.get("thumbnailLink"),
            "iconLink": f.get("iconLink"),
            "createdTime": f.get("createdTime"),
            "modifiedTime": f.get("modifiedTime"),
            "parent_id": f.get("parents", [None])[0] if f.get("parents") else None,
            "trashed": bool(f.get("trashed", False)),
        }

    @staticmethod
    def _build_mime_clause(mime_filter: Optional[str]) -> Optional[str]:
        if not mime_filter:
            return None
        mf = mime_filter.strip().lower()
        image_clauses = " or ".join([f"mimeType = '{m}'" for m in SUPPORTED_IMAGE_MIME_TYPES])
        if mf == "image":
            return f"({image_clauses} or mimeType = '{FOLDER_MIME_TYPE}')"
        if mf == "image_only":
            return f"({image_clauses})"
        if mf in SUPPORTED_IMAGE_MIME_TYPES:
            return f"(mimeType = '{mf}' or mimeType = '{FOLDER_MIME_TYPE}')"
        if mf == "video":
            return f"(mimeType contains 'video/' or mimeType = '{FOLDER_MIME_TYPE}')"
        if mf == "pdf":
            return f"(mimeType = 'application/pdf' or mimeType = '{FOLDER_MIME_TYPE}')"
        if mf == "document":
            return f"(mimeType = 'application/pdf' or mimeType contains 'document' or mimeType contains 'text' or mimeType = '{FOLDER_MIME_TYPE}')"
        return None

    def get_folder_metadata(self, folder_id: str) -> Dict[str, Any]:
        self._ensure_connected()
        clean_id = validate_drive_resource_id(folder_id, "folder")
        try:
            f = (
                self.service.files()
                .get(
                    fileId=clean_id,
                    fields=DRIVE_FILE_FIELDS,
                    supportsAllDrives=True,
                )
                .execute()
            )
        except HttpError as exc:
            self._raise_mapped_http_error(exc, "get_folder_metadata")

        if f.get("mimeType") != FOLDER_MIME_TYPE:
            raise ValidationErrorException("The specified Google Drive resource is not a folder.")
        return self._format_file_item(f)

    def list_files(
        self,
        folder_id: Optional[str] = None,
        search: Optional[str] = None,
        mime_filter: Optional[str] = None,
        page_size: int = 50,
        page_token: Optional[str] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        self._ensure_connected()

        query_parts = ["trashed = false"]

        if self.auth_mode == "api_key":
            if not folder_id or folder_id == "root":
                raise ValidationErrorException(
                    "A specific public Google Drive folder ID is required when browsing with an API key."
                )
            current_folder_id = validate_drive_resource_id(folder_id, "folder")
        else:
            current_folder_id = folder_id if folder_id and folder_id != "root" else "root"

        if not search or self.auth_mode == "api_key":
            query_parts.append(f"'{current_folder_id}' in parents")

        if search:
            clean_search = search.replace("\\", "\\\\").replace("'", "\\'")
            query_parts.append(f"name contains '{clean_search}'")

        mime_clause = self._build_mime_clause(mime_filter)
        if mime_clause:
            query_parts.append(mime_clause)

        query = " and ".join(query_parts)
        fields = f"nextPageToken, files({DRIVE_FILE_FIELDS})"

        try:
            results = (
                self.service.files()
                .list(
                    q=query,
                    pageSize=max(1, min(page_size, 100)),
                    pageToken=page_token,
                    fields=fields,
                    orderBy="folder,name",
                    supportsAllDrives=True,
                    includeItemsFromAllDrives=True,
                )
                .execute()
            )
        except HttpError as exc:
            self._raise_mapped_http_error(exc, "list_files")

        raw_files = results.get("files", [])
        next_token = results.get("nextPageToken")
        files_formatted = [self._format_file_item(f) for f in raw_files]

        if self.auth_mode == "api_key":
            folder_meta = self.get_folder_metadata(current_folder_id)
            current_folder_meta = {"id": folder_meta["id"], "name": folder_meta["name"]}
            breadcrumbs = [current_folder_meta]
        else:
            breadcrumbs = [{"id": "root", "name": "My Google Drive"}]
            current_folder_meta = {"id": current_folder_id, "name": "My Google Drive"}
            if current_folder_id != "root":
                try:
                    f_meta = (
                        self.service.files()
                        .get(fileId=current_folder_id, fields="id, name, parents", supportsAllDrives=True)
                        .execute()
                    )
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

    def get_file_metadata(
        self,
        file_id: str,
        raise_on_error: bool = False,
    ) -> Optional[Dict[str, Any]]:
        self._ensure_connected()
        clean_id = validate_drive_resource_id(file_id, "file")
        try:
            f = (
                self.service.files()
                .get(
                    fileId=clean_id,
                    fields=DRIVE_FILE_FIELDS,
                    supportsAllDrives=True,
                )
                .execute()
            )
            return self._format_file_item(f)
        except HttpError as exc:
            if raise_on_error:
                self._raise_mapped_http_error(exc, "get_file_metadata")
            logger.warning("Unable to fetch metadata for Drive file %s", clean_id)
            return None
        except Exception as exc:
            if raise_on_error:
                raise CWSException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    message="Failed to retrieve Google Drive file metadata.",
                    error_code="DRIVE_API_ERROR",
                ) from exc
            return None

    def list_media_files(self, page_size: int = 100, page_token: Optional[str] = None) -> Dict[str, Any]:
        """Backward-compatible method for background sync indexer."""
        res = self.list_files(mime_filter="image", page_size=page_size, page_token=page_token)
        return {
            "files": res.get("files", []),
            "next_page_token": res.get("next_page_token"),
            "total_scanned": res.get("total_count", 0),
        }

    def download_file_bytes(
        self,
        file_id: str,
        max_bytes: int = 20 * 1024 * 1024,
    ) -> Dict[str, Any]:
        """
        Securely retrieves accessible image bytes from Google Drive API v3 (`files().get_media`).
        Respects Google Drive permissions strictly; never assumes a Drive ID is a public image URL
        and never alters sharing permissions.
        """
        self._ensure_connected()
        clean_id = validate_drive_resource_id(file_id, "file")
        meta = self.get_file_metadata(clean_id, raise_on_error=True)
        if not meta:
            raise CWSException(
                status_code=status.HTTP_404_NOT_FOUND,
                message="Google Drive file was not found.",
                error_code="DRIVE_RESOURCE_NOT_FOUND",
            )
        if meta.get("is_folder"):
            raise ValidationErrorException("Cannot download image bytes from a Google Drive folder.")

        mime = (meta.get("mimeType") or "").lower()
        if mime not in SUPPORTED_IMAGE_MIME_TYPES:
            raise ValidationErrorException(f"Unsupported Google Drive image MIME type '{mime or 'unknown'}'.")

        size_val = meta.get("size")
        if size_val is not None and size_val > max_bytes:
            raise ValidationErrorException(
                f"Drive image exceeds maximum download limit of {max_bytes} bytes for AI analysis."
            )

        try:
            raw_bytes = (
                self.service.files()
                .get_media(fileId=clean_id, supportsAllDrives=True)
                .execute()
            )
        except HttpError as exc:
            self._raise_mapped_http_error(exc, "download_file_bytes")

        if not isinstance(raw_bytes, (bytes, bytearray)) or len(raw_bytes) == 0:
            raise CWSException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                message="Google Drive returned empty image content.",
                error_code="DRIVE_API_ERROR",
            )

        if len(raw_bytes) > max_bytes:
            raise ValidationErrorException(
                f"Downloaded Drive image exceeds maximum size limit of {max_bytes} bytes."
            )

        return {
            "bytes": bytes(raw_bytes),
            "mime_type": mime,
            "file_name": meta.get("name"),
            "size": len(raw_bytes),
        }
