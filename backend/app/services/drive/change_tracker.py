import logging
from typing import Dict, Any, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.models.cloud_file import CloudFile
from app.models.media import Media
from app.models.storage_connection import StorageConnection
from app.models.user import User
from app.services.drive.scanner import GoogleDriveScanner, parse_drive_date, utc_now

logger = logging.getLogger(__name__)


class GoogleDriveChangeTracker:
    """
    Implements Google Drive change tracking using the Drive Changes API.
    Detects newly added images, modified images, and trashed/deleted files,
    updating local database indexes and queueing assets for reprocessing.
    """

    @classmethod
    def sync_changes(
        cls,
        db: Session,
        connection: StorageConnection,
        user: User,
    ) -> Dict[str, Any]:
        adapter = GoogleDriveScanner.get_adapter_for_connection(connection, user)
        start_token = connection.start_page_token

        # Fallback if no start token exists: perform initial start token fetch
        if not start_token:
            try:
                start_token = adapter.get_start_page_token()
                connection.start_page_token = start_token
                db.commit()
            except Exception as e:
                logger.warning(f"Unable to fetch initial start page token: {e}")
                # Fall back to full scan
                return GoogleDriveScanner.scan_connection(db, connection, user)

        now = utc_now()
        files_added = 0
        files_updated = 0
        files_deleted = 0
        files_scanned = 0
        current_page_token = start_token
        new_start_token = None

        try:
            while True:
                res = adapter.list_changes(page_token=current_page_token, page_size=100)
                changes = res.get("changes", [])
                next_token = res.get("next_page_token")
                new_start_token = res.get("new_start_page_token") or new_start_token

                for ch in changes:
                    files_scanned += 1
                    file_id = ch.get("fileId")
                    is_removed = ch.get("removed", False)
                    f = ch.get("file") or {}

                    is_trashed = is_removed or f.get("trashed", False)

                    # Query existing cloud_file
                    existing_cf = (
                        db.query(CloudFile)
                        .filter(
                            CloudFile.storage_connection_id == connection.id,
                            CloudFile.drive_file_id == file_id,
                        )
                        .first()
                    )

                    existing_media = db.query(Media).filter(Media.drive_file_id == file_id).first()

                    if is_trashed:
                        if existing_cf and not existing_cf.is_trashed:
                            existing_cf.is_trashed = True
                            existing_cf.sync_status = "deleted"
                            existing_cf.updated_at = now
                            files_deleted += 1

                        if existing_media:
                            # Flag or mark review status
                            existing_media.review_status = "deleted_from_drive"
                        continue

                    # If not trashed, check if it's a supported image
                    mime = f.get("mimeType", "")
                    name = f.get("name", "")

                    if not GoogleDriveScanner.is_supported_image(mime, name):
                        continue

                    created_dt = parse_drive_date(f.get("createdTime"))
                    modified_dt = parse_drive_date(f.get("modifiedTime"))
                    size_bytes = f.get("size")
                    web_link = f.get("webViewLink") or f"https://drive.google.com/file/d/{file_id}/view"
                    thumb_link = f.get("thumbnailLink")

                    if existing_cf:
                        # Modified image file
                        existing_cf.file_name = name or existing_cf.file_name
                        existing_cf.file_size_bytes = size_bytes or existing_cf.file_size_bytes
                        existing_cf.drive_modified_at = modified_dt or existing_cf.drive_modified_at
                        if thumb_link:
                            existing_cf.thumbnail_link = thumb_link
                        existing_cf.is_trashed = False
                        existing_cf.sync_status = "pending_classification"
                        existing_cf.updated_at = now
                        files_updated += 1

                        if existing_media:
                            existing_media.file_name = name or existing_media.file_name
                            existing_media.last_synced_at = now
                            if thumb_link:
                                existing_media.thumbnail_url = thumb_link
                    else:
                        # Newly added image file
                        new_cf = CloudFile(
                            storage_connection_id=connection.id,
                            user_id=user.id,
                            drive_file_id=file_id,
                            file_name=name or f"DRIVE_IMG_{file_id}",
                            mime_type=mime or "image/jpeg",
                            file_size_bytes=size_bytes,
                            web_view_link=web_link,
                            thumbnail_link=thumb_link,
                            drive_created_at=created_dt,
                            drive_modified_at=modified_dt,
                            is_trashed=False,
                            sync_status="pending_classification",
                        )
                        db.add(new_cf)
                        files_added += 1

                        if not existing_media:
                            new_media = Media(
                                drive_file_id=file_id,
                                file_name=name or f"DRIVE_IMG_{file_id}",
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

                db.commit()

                if next_token:
                    current_page_token = next_token
                else:
                    break

            # Update token for next sync
            if new_start_token:
                connection.start_page_token = new_start_token
            connection.last_synced_at = now
            db.commit()

            return {
                "success": True,
                "sync_mode": "changes_api",
                "files_scanned": files_scanned,
                "files_added": files_added,
                "files_updated": files_updated,
                "files_deleted": files_deleted,
                "new_start_page_token": new_start_token,
                "completed_at": now.isoformat(),
            }

        except Exception as e:
            logger.error(f"Error in Drive Changes API sync: {e}")
            # If Changes token is invalid or expired, fallback to full/incremental scan
            return GoogleDriveScanner.scan_connection(db, connection, user)
