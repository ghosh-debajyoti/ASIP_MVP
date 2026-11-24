import os
import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.models.cloud_file import CloudFile
from app.models.media import Media
from app.models.storage_connection import StorageConnection
from app.models.user import User
from app.services.drive.real_drive_adapter import RealGoogleDriveAdapter
from app.services.drive.mock_drive_adapter import MockDriveAdapter
from app.core.config import settings

logger = logging.getLogger(__name__)

SUPPORTED_IMAGE_MIMES = {
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/webp",
    "image/gif",
    "image/tiff",
    "image/bmp",
    "image/heic",
    "image/svg+xml",
}

SUPPORTED_IMAGE_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".gif",
    ".tiff",
    ".tif",
    ".bmp",
    ".heic",
    ".svg",
}


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def parse_drive_date(dt_str: Optional[str]) -> Optional[datetime]:
    if not dt_str:
        return None
    try:
        clean = dt_str.replace("Z", "+00:00")
        return datetime.fromisoformat(clean)
    except Exception:
        return None


class GoogleDriveScanner:
    """
    Scans a user's connected Google Drive for supported image assets.
    Retrieves metadata, handles pagination, prevents duplicate entries,
    and indexes images into cloud_files and media tables without downloading files.
    """

    @classmethod
    def is_supported_image(cls, mime_type: Optional[str], file_name: Optional[str]) -> bool:
        if mime_type and (mime_type.lower() in SUPPORTED_IMAGE_MIMES or mime_type.lower().startswith("image/")):
            return True
        if file_name:
            ext = os.path.splitext(file_name)[1].lower()
            if ext in SUPPORTED_IMAGE_EXTENSIONS:
                return True
        return False

    @classmethod
    def get_adapter_for_connection(cls, connection: StorageConnection, user: User):
        if settings.GOOGLE_APPLICATION_CREDENTIALS or connection.encrypted_access_token:
            from app.core.encryption import decrypt_token
            access = decrypt_token(connection.encrypted_access_token)
            refresh = decrypt_token(connection.encrypted_refresh_token)
            adapter = RealGoogleDriveAdapter(
                access_token=access,
                refresh_token=refresh,
                token_expiry=connection.token_expiry,
            )
            if adapter.is_connected():
                return adapter
        return MockDriveAdapter(user_identifier=user.id)

    @classmethod
    def scan_connection(
        cls,
        db: Session,
        connection: StorageConnection,
        user: User,
        progress_callback: Optional[Any] = None,
    ) -> Dict[str, Any]:
        """
        Executes a paginated scan of the user's Google Drive.
        Populates cloud_files and media records.
        """
        adapter = cls.get_adapter_for_connection(connection, user)
        files_scanned = 0
        files_added = 0
        files_updated = 0
        files_skipped = 0
        page_token = None
        page_count = 0

        now = utc_now()

        while True:
            page_count += 1
            res = adapter.list_files(
                mime_filter="image",
                page_size=100,
                page_token=page_token,
            )
            files = res.get("files", [])
            page_token = res.get("next_page_token")

            for f in files:
                if f.get("is_folder"):
                    continue

                files_scanned += 1
                mime = f.get("mimeType", "")
                name = f.get("name", "")

                if not cls.is_supported_image(mime, name):
                    files_skipped += 1
                    continue

                file_id = f["id"]
                created_dt = parse_drive_date(f.get("createdTime"))
                modified_dt = parse_drive_date(f.get("modifiedTime"))
                size_bytes = f.get("size")
                web_link = f.get("webViewLink") or f"https://drive.google.com/file/d/{file_id}/view"
                thumb_link = f.get("thumbnailLink")
                ext = os.path.splitext(name)[1].lower() if name else None

                # Look up existing record in cloud_files
                existing_cf = (
                    db.query(CloudFile)
                    .filter(
                        CloudFile.storage_connection_id == connection.id,
                        CloudFile.drive_file_id == file_id,
                    )
                    .first()
                )

                if existing_cf:
                    # Check if file has been modified
                    modified = False
                    if modified_dt and existing_cf.drive_modified_at != modified_dt:
                        existing_cf.drive_modified_at = modified_dt
                        modified = True
                    if size_bytes and existing_cf.file_size_bytes != size_bytes:
                        existing_cf.file_size_bytes = size_bytes
                        modified = True
                    if thumb_link and existing_cf.thumbnail_link != thumb_link:
                        existing_cf.thumbnail_link = thumb_link
                        modified = True
                    if existing_cf.is_trashed:
                        existing_cf.is_trashed = False
                        existing_cf.sync_status = "synced"
                        modified = True

                    existing_cf.updated_at = now
                    files_updated += 1
                else:
                    # Create new cloud_file record
                    new_cf = CloudFile(
                        storage_connection_id=connection.id,
                        user_id=user.id,
                        drive_file_id=file_id,
                        file_name=name,
                        mime_type=mime,
                        file_extension=ext,
                        file_size_bytes=size_bytes,
                        web_view_link=web_link,
                        thumbnail_link=thumb_link,
                        icon_link=f.get("iconLink"),
                        parent_folder_id=f.get("parent_id"),
                        drive_created_at=created_dt,
                        drive_modified_at=modified_dt,
                        is_trashed=False,
                        sync_status="synced",
                    )
                    db.add(new_cf)
                    files_added += 1

                # Upsert into Media table for application media library integration
                existing_media = db.query(Media).filter(Media.drive_file_id == file_id).first()
                if not existing_media:
                    new_media = Media(
                        drive_file_id=file_id,
                        file_name=name,
                        mime_type=mime or "image/jpeg",
                        media_type="image",
                        drive_url=web_link,
                        thumbnail_url=thumb_link or "https://images.unsplash.com/photo-1557050543-4d5f4e07ef46?auto=format&fit=crop&w=800&q=80",
                        preview_url=thumb_link,
                        file_size_bytes=size_bytes,
                        description=f"Indexed from Google Drive: {name}",
                        usage_rights_status="unknown",
                        review_status="pending",
                        owner_user_id=user.id,
                        drive_connection_id=connection.id,
                        is_shared=connection.is_cws_shared,
                        source_created_at=created_dt,
                        source_modified_at=modified_dt,
                        last_synced_at=now,
                    )
                    db.add(new_media)
                else:
                    existing_media.last_synced_at = now
                    if thumb_link:
                        existing_media.thumbnail_url = thumb_link
                    if modified_dt:
                        existing_media.source_modified_at = modified_dt

            db.commit()

            if progress_callback:
                progress_callback(files_scanned=files_scanned, files_added=files_added)

            if not page_token:
                break

        # Record start_page_token for subsequent Changes API sync
        try:
            start_token = adapter.get_start_page_token()
            if start_token:
                connection.start_page_token = start_token
        except Exception as e:
            logger.warning(f"Could not retrieve start page token: {e}")

        connection.last_synced_at = now
        db.commit()

        return {
            "success": True,
            "files_scanned": files_scanned,
            "files_added": files_added,
            "files_updated": files_updated,
            "files_skipped": files_skipped,
            "pages": page_count,
            "completed_at": now.isoformat(),
        }
