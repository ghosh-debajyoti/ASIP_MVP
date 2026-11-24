import os
from typing import Dict, Any, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.models.media import Media
from app.models.sync_log import SyncLog
from app.models.activity_log import ActivityLog
from app.models.user import User
from app.models.storage_connection import StorageConnection
from app.models.cloud_file import CloudFile
from app.models.sync_job import SyncJob
from app.core.config import settings
from app.services.drive.real_drive_adapter import RealGoogleDriveAdapter
from app.services.drive.mock_drive_adapter import MockDriveAdapter

SUPPORTED_MIME_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/gif",
    "video/mp4",
    "video/quicktime",
}


class DriveIndexerService:
    @staticmethod
    def get_adapter():
        if settings.GOOGLE_APPLICATION_CREDENTIALS:
            real_adapter = RealGoogleDriveAdapter()
            if real_adapter.is_connected():
                return real_adapter
        return MockDriveAdapter()

    @classmethod
    def get_sync_status(cls, db: Session) -> Dict[str, Any]:
        adapter = cls.get_adapter()
        latest_log = db.query(SyncLog).order_by(SyncLog.started_at.desc()).first()

        last_timestamp = None
        state = "idle"
        files_scanned = 0
        new_indexed = 0
        updated_indexed = 0
        error_msg = None

        if latest_log:
            last_timestamp = (
                latest_log.completed_at.isoformat()
                if latest_log.completed_at
                else latest_log.started_at.isoformat()
            )
            state = latest_log.status
            files_scanned = latest_log.files_scanned
            new_indexed = latest_log.files_added
            updated_indexed = latest_log.files_updated
            error_msg = latest_log.error_details

        return {
            "connected": adapter.is_connected(),
            "account_email": "archive.media@cwsindia.org",
            "target_folder_name": "CWS_Wildlife_Media_Master_Archive",
            "target_folder_id": "cws-drive-root-folder-001",
            "last_sync_timestamp": last_timestamp,
            "sync_state": state,
            "files_scanned": files_scanned,
            "new_indexed": new_indexed,
            "updated_indexed": updated_indexed,
            "error_message": error_msg,
            "success": True,
        }

    @classmethod
    def perform_sync(cls, db: Session, user: User, sync_type: str = "manual") -> Dict[str, Any]:
        adapter = cls.get_adapter()
        now = datetime.now(timezone.utc)

        sync_log = SyncLog(
            sync_type=sync_type,
            status="syncing",
            started_at=now,
            triggered_by=user.full_name,
        )
        db.add(sync_log)
        db.commit()
        db.refresh(sync_log)

        files_scanned = 0
        files_added = 0
        files_updated = 0
        files_skipped = 0
        error_count = 0
        error_details = []

        try:
            discovery_result = adapter.list_media_files()
            discovered_files = discovery_result.get("files", [])
            files_scanned = discovery_result.get("total_scanned", len(discovered_files))

            for file_item in discovered_files:
                file_id = file_item.get("id")
                mime_type = file_item.get("mimeType", "")

                if mime_type not in SUPPORTED_MIME_TYPES and not mime_type.startswith("image/") and not mime_type.startswith("video/"):
                    files_skipped += 1
                    continue

                media_type = "video" if "video" in mime_type.lower() else "image"

                existing = db.query(Media).filter(Media.drive_file_id == file_id).first()
                if existing:
                    # File already indexed; update timestamp and attributes if modified
                    existing.last_synced_at = now
                    files_updated += 1
                else:
                    # New media item discovered from Drive
                    new_media = Media(
                        drive_file_id=file_id,
                        file_name=file_item.get("name", f"DRIVE_FILE_{file_id}"),
                        mime_type=mime_type,
                        media_type=media_type,
                        drive_url=file_item.get("webViewLink", f"https://drive.google.com/file/d/{file_id}/view"),
                        thumbnail_url=file_item.get("thumbnailLink", "https://images.unsplash.com/photo-1557050543-4d5f4e07ef46?auto=format&fit=crop&w=800&q=80"),
                        preview_url=file_item.get("thumbnailLink"),
                        file_size_bytes=file_item.get("size"),
                        description=f"Indexed from Google Drive file: {file_item.get('name')}",
                        usage_rights_status="unknown",  # Never treat unknown rights as approved
                        review_status="pending",
                        last_synced_at=now,
                    )
                    db.add(new_media)
                    files_added += 1

            sync_log.status = "success"
            sync_log.files_scanned = files_scanned
            sync_log.files_added = files_added
            sync_log.files_updated = files_updated
            sync_log.files_skipped = files_skipped
            sync_log.error_count = error_count
            sync_log.completed_at = datetime.now(timezone.utc)

            # Ensure StorageConnection and SyncJob records
            storage_conn = (
                db.query(StorageConnection)
                .filter(
                    StorageConnection.user_id == user.id,
                    StorageConnection.provider == "google_drive",
                )
                .first()
            )
            if not storage_conn:
                storage_conn = StorageConnection(
                    user_id=user.id,
                    provider="google_drive",
                    account_email=user.email or "archive.media@cwsindia.org",
                    connection_status="active",
                    connected_at=now,
                    last_synced_at=sync_log.completed_at,
                )
                db.add(storage_conn)
                db.commit()
                db.refresh(storage_conn)
            else:
                storage_conn.last_synced_at = sync_log.completed_at

            sync_job = SyncJob(
                storage_connection_id=storage_conn.id,
                user_id=user.id,
                job_type=sync_type if sync_type != "manual" else "initial_drive_scan",
                status="completed",
                progress=100,
                files_scanned=files_scanned,
                files_added=files_added,
                files_updated=files_updated,
                files_deleted=0,
                started_at=now,
                completed_at=sync_log.completed_at,
            )
            db.add(sync_job)

            # Mirror discovered files into cloud_files
            for file_item in discovered_files:
                fid = file_item.get("id")
                if not fid:
                    continue
                cf = (
                    db.query(CloudFile)
                    .filter(
                        CloudFile.storage_connection_id == storage_conn.id,
                        CloudFile.drive_file_id == fid,
                    )
                    .first()
                )
                if not cf:
                    db.add(
                        CloudFile(
                            storage_connection_id=storage_conn.id,
                            user_id=user.id,
                            drive_file_id=fid,
                            file_name=file_item.get("name", fid),
                            mime_type=file_item.get("mimeType", "image/jpeg"),
                            file_size_bytes=file_item.get("size"),
                            web_view_link=file_item.get("webViewLink"),
                            thumbnail_link=file_item.get("thumbnailLink"),
                            is_trashed=False,
                            sync_status="synced",
                        )
                    )
                else:
                    cf.updated_at = now

            # Record activity log
            activity = ActivityLog(
                user_id=user.id,
                user_name=user.full_name,
                user_role=user.role.capitalize(),
                action="drive_synced",
                action_label="Synchronised Google Drive index",
                entity_type="drive",
                entity_id=sync_log.id,
                entity_title="Google Drive Media Archive Sync",
                details=f"Scanned {files_scanned} files, added {files_added} new items, updated {files_updated} records.",
            )
            db.add(activity)
            db.commit()

        except Exception as e:
            db.rollback()
            sync_log.status = "error"
            sync_log.error_count = 1
            sync_log.error_details = str(e)
            sync_log.completed_at = datetime.now(timezone.utc)
            db.add(sync_log)
            db.commit()
            raise

        return {
            "connected": True,
            "account_email": "archive.media@cwsindia.org",
            "target_folder_name": "CWS_Wildlife_Media_Master_Archive",
            "target_folder_id": "cws-drive-root-folder-001",
            "last_sync_timestamp": sync_log.completed_at.isoformat() if sync_log.completed_at else None,
            "sync_state": sync_log.status,
            "files_scanned": files_scanned,
            "new_indexed": files_added,
            "updated_indexed": files_updated,
            "error_message": sync_log.error_details,
            "job_id": sync_log.id,
            "success": True,
        }
