import os
import hmac
import hashlib
import json
import base64
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone, timedelta
from urllib.parse import urlencode

import httpx
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.core.config import settings
from app.core.encryption import encrypt_token, decrypt_token
from app.core.exceptions import (
    CWSException,
    NotFoundException,
    ValidationErrorException,
    PermissionDeniedException,
)
from app.models.user import User
from app.models.drive_connection import DriveConnection
from app.models.storage_connection import StorageConnection
from app.models.media import Media
from app.models.sync_log import SyncLog
from app.models.activity_log import ActivityLog
from app.services.drive.mock_drive_adapter import MockDriveAdapter
from app.services.drive.real_drive_adapter import RealGoogleDriveAdapter


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class MultiUserDriveService:
    """
    Core service handling multi-user Google Drive connections,
    OAuth lifecycle, encrypted credentials management, folder browsing,
    and non-destructive metadata imports into the CWS Smart Archive.
    """

    @staticmethod
    def is_oauth_configured() -> bool:
        """Determines if actual Google Cloud OAuth client credentials are configured."""
        cid = settings.GOOGLE_CLIENT_ID.strip() if settings.GOOGLE_CLIENT_ID else ""
        csec = settings.GOOGLE_CLIENT_SECRET.strip() if settings.GOOGLE_CLIENT_SECRET else ""
        return bool(cid and csec and len(cid) > 8 and "YOUR_" not in cid)

    @staticmethod
    def get_setup_guide() -> str:
        """Provides setup instructions when Google Cloud credentials are not configured."""
        return (
            "To connect your organization's Google Drive via official Google OAuth:\n"
            "1. Create a Google Cloud Project at https://console.cloud.google.com.\n"
            "2. Enable Google Drive API v3 in API & Services > Enabled APIs.\n"
            "3. Configure OAuth Consent Screen (Application name: CWS SMART ARCHIVE, Scopes: drive.readonly, userinfo.email).\n"
            "4. Create OAuth 2.0 Web Client credentials and add Authorized redirect URI: "
            f"`{settings.GOOGLE_DRIVE_REDIRECT_URI}`.\n"
            "5. Add GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET to `backend/.env`.\n"
            "Tip: You can use the Demo Multi-User Mode anytime to evaluate multi-user Drive connections without live GCP credentials."
        )

    @classmethod
    def create_oauth_state(cls, user: User) -> str:
        """
        Generates a secure, signed state parameter embedding the user ID,
        expiration timestamp, and cryptographic HMAC.
        """
        payload = {
            "uid": user.id,
            "exp": int((utc_now() + timedelta(hours=1)).timestamp()),
            "nonce": os.urandom(8).hex(),
        }
        encoded = base64.urlsafe_b64encode(json.dumps(payload).encode("utf-8")).decode("utf-8")
        signature = hmac.new(
            settings.APP_SECRET_KEY.encode("utf-8"),
            encoded.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return f"{encoded}.{signature}"

    @classmethod
    def verify_oauth_state(cls, state: str) -> str:
        """Verifies state signature and expiration, returning authenticated user ID."""
        try:
            parts = state.split(".")
            if len(parts) != 2:
                raise ValidationErrorException("Invalid OAuth state parameter structure.")
            encoded, sig = parts
            expected_sig = hmac.new(
                settings.APP_SECRET_KEY.encode("utf-8"),
                encoded.encode("utf-8"),
                hashlib.sha256,
            ).hexdigest()
            if not hmac.compare_digest(sig, expected_sig):
                raise ValidationErrorException("Tampered or invalid OAuth state signature.")

            payload = json.loads(base64.urlsafe_b64decode(encoded.encode("utf-8")).decode("utf-8"))
            if payload.get("exp", 0) < int(utc_now().timestamp()):
                raise ValidationErrorException("OAuth state parameter has expired. Please restart connection.")
            return payload["uid"]
        except CWSException:
            raise
        except Exception:
            raise ValidationErrorException("Malformed OAuth state parameter.")

    @classmethod
    def generate_connect_url(
        cls,
        user: User,
        redirect_uri: Optional[str] = None,
        force_prompt: bool = True,
    ) -> Dict[str, Any]:
        """
        Builds Google's official sign-in and consent authorization URL.
        If GCP credentials are not yet configured, returns a demo simulation URL.
        """
        state = cls.create_oauth_state(user)
        target_redirect = redirect_uri or settings.GOOGLE_DRIVE_REDIRECT_URI

        configured = cls.is_oauth_configured()
        if configured:
            params = {
                "client_id": settings.GOOGLE_CLIENT_ID,
                "redirect_uri": target_redirect,
                "response_type": "code",
                "scope": settings.GOOGLE_DRIVE_SCOPES,
                "access_type": "offline",
                "state": state,
                "include_granted_scopes": "true",
            }
            if force_prompt:
                params["prompt"] = "consent select_account"

            auth_url = f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"
            return {
                "auth_url": auth_url,
                "state": state,
                "configured": True,
                "message": "Redirect user to official Google sign-in and consent page.",
            }
        else:
            # Multi-User Simulation URL for immediate evaluation and testing
            sim_params = {
                "code": f"mock_oauth_code_{user.id}_{int(utc_now().timestamp())}",
                "state": state,
                "simulation": "true",
            }
            sim_url = f"{target_redirect}?{urlencode(sim_params)}"
            return {
                "auth_url": sim_url,
                "state": state,
                "configured": False,
                "message": "Google Cloud credentials not yet set. Providing interactive demo connection simulation.",
                "setup_guide": cls.get_setup_guide(),
            }

    @classmethod
    def handle_oauth_callback(
        cls,
        db: Session,
        code: str,
        state: str,
    ) -> DriveConnection:
        """
        Processes Google's OAuth callback:
        1. Validates cryptographic state to associate connection with current user.
        2. Exchanges code for access and refresh tokens.
        3. Encrypts tokens and persists connection in `drive_connections`.
        4. Supports replacing or updating previously connected account for the user.
        """
        app_user_id = cls.verify_oauth_state(state)
        user = db.query(User).filter(User.id == app_user_id).first()
        if not user:
            raise NotFoundException(resource="User", identifier=app_user_id)

        now = utc_now()
        is_simulation = code.startswith("mock_oauth_code") or not cls.is_oauth_configured()

        if is_simulation:
            # Simulated multi-user connection response
            email_map = {
                "usr-admin": "krithi.karanth@cwsindia.org",
                "usr-reviewer": "v.menon@cwsindia.org",
                "usr-editor": "m.sharma@cwsindia.org",
                "usr-viewer": "outreach.staff@cwsindia.org",
                "test-usr-admin": "krithi.karanth@cwsindia.org",
                "test-usr-reviewer": "v.menon@cwsindia.org",
                "test-usr-editor": "m.sharma@cwsindia.org",
                "test-usr-viewer": "outreach.staff@cwsindia.org",
            }
            if user.id in email_map:
                sim_email = email_map[user.id]
            elif user.email:
                sim_email = user.email
            else:
                sim_email = f"{user.id}@gmail.com"
            google_user_id = f"g-usr-{user.id}"
            profile_pic = user.profile_image or f"https://api.dicebear.com/7.x/initials/svg?seed={user.full_name}"
            enc_access = encrypt_token(f"mock-access-token-{user.id}")
            enc_refresh = encrypt_token(f"mock-refresh-token-{user.id}")
            token_expiry = now + timedelta(hours=24)
        else:
            # Live Google OAuth 2.0 token exchange
            token_endpoint = "https://oauth2.googleapis.com/token"
            data = {
                "code": code,
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "redirect_uri": settings.GOOGLE_DRIVE_REDIRECT_URI,
                "grant_type": "authorization_code",
            }
            with httpx.Client(timeout=15.0) as client:
                res = client.post(token_endpoint, data=data)
                if res.status_code != 200:
                    raise ValidationErrorException(f"Google token exchange failed: {res.text}")
                token_data = res.json()

                access_token = token_data.get("access_token")
                refresh_token = token_data.get("refresh_token")
                expires_in = token_data.get("expires_in", 3600)
                token_expiry = now + timedelta(seconds=expires_in)

                # Fetch user profile from Google UserInfo endpoint
                userinfo_res = client.get(
                    "https://www.googleapis.com/oauth2/v2/userinfo",
                    headers={"Authorization": f"Bearer {access_token}"},
                )
                if userinfo_res.status_code == 200:
                    g_info = userinfo_res.json()
                    google_user_id = g_info.get("id")
                    sim_email = g_info.get("email")
                    profile_pic = g_info.get("picture")
                else:
                    google_user_id = f"g-usr-{user.id}"
                    sim_email = user.email
                    profile_pic = None

                enc_access = encrypt_token(access_token)
                enc_refresh = encrypt_token(refresh_token) if refresh_token else None

        # Upsert or replace connection for this application user
        conn = db.query(DriveConnection).filter(DriveConnection.app_user_id == user.id).first()
        if not conn:
            conn = DriveConnection(
                app_user_id=user.id,
                google_user_id=google_user_id,
                google_email=sim_email,
                profile_picture=profile_pic,
                encrypted_access_token=enc_access,
                encrypted_refresh_token=enc_refresh,
                token_expiry=token_expiry,
                connection_status="active",
                is_cws_shared=(user.role == "admin"),
                scope=settings.GOOGLE_DRIVE_SCOPES,
                connected_at=now,
                last_synced_at=now,
            )
            db.add(conn)
        else:
            conn.google_user_id = google_user_id
            conn.google_email = sim_email
            conn.profile_picture = profile_pic
            conn.encrypted_access_token = enc_access
            if enc_refresh:
                conn.encrypted_refresh_token = enc_refresh
            conn.token_expiry = token_expiry
            conn.connection_status = "active"
            conn.connected_at = now
            conn.last_synced_at = now

        db.commit()
        db.refresh(conn)

        # Also upsert into storage_connections table for centralized multi-storage management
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
                id=conn.id,
                user_id=user.id,
                provider="google_drive",
                account_email=sim_email,
                account_user_id=google_user_id,
                profile_picture=profile_pic,
                encrypted_access_token=enc_access,
                encrypted_refresh_token=enc_refresh,
                token_expiry=token_expiry,
                connection_status="active",
                scopes=settings.GOOGLE_DRIVE_SCOPES,
                is_cws_shared=(user.role == "admin"),
                connected_at=now,
                last_synced_at=now,
            )
            db.add(storage_conn)
        else:
            storage_conn.account_email = sim_email
            storage_conn.account_user_id = google_user_id
            storage_conn.profile_picture = profile_pic
            storage_conn.encrypted_access_token = enc_access
            if enc_refresh:
                storage_conn.encrypted_refresh_token = enc_refresh
            storage_conn.token_expiry = token_expiry
            storage_conn.connection_status = "active"
            storage_conn.connected_at = now
            storage_conn.last_synced_at = now
        db.commit()

        # Log activity
        act = ActivityLog(
            user_id=user.id,
            user_name=user.full_name,
            user_role=user.role.capitalize(),
            action="drive_connected",
            action_label="Connected Google Drive Account",
            entity_type="drive_connection",
            entity_id=conn.id,
            entity_title=f"Google Account ({sim_email})",
            details=f"User {user.full_name} successfully authenticated and linked Google Drive ({sim_email}).",
        )
        db.add(act)
        db.commit()

        return conn

    @classmethod
    def get_user_connection(cls, db: Session, user: User) -> Optional[DriveConnection]:
        """Retrieves the active Google Drive connection owned by the given user."""
        return (
            db.query(DriveConnection)
            .filter(
                DriveConnection.app_user_id == user.id,
                DriveConnection.connection_status == "active",
            )
            .first()
        )

    @classmethod
    def get_or_create_storage_connection(cls, db: Session, user: User) -> StorageConnection:
        """Retrieves or creates active StorageConnection record for this user."""
        storage_conn = (
            db.query(StorageConnection)
            .filter(
                StorageConnection.user_id == user.id,
                StorageConnection.provider == "google_drive",
            )
            .first()
        )
        if not storage_conn:
            drive_conn = cls.get_user_connection(db, user)
            storage_conn = StorageConnection(
                id=drive_conn.id if drive_conn else f"conn-{user.id}",
                user_id=user.id,
                provider="google_drive",
                account_email=drive_conn.google_email if drive_conn else (user.email or f"{user.id}@gmail.com"),
                account_user_id=drive_conn.google_user_id if drive_conn else f"g-usr-{user.id}",
                profile_picture=drive_conn.profile_picture if drive_conn else None,
                encrypted_access_token=drive_conn.encrypted_access_token if drive_conn else None,
                encrypted_refresh_token=drive_conn.encrypted_refresh_token if drive_conn else None,
                token_expiry=drive_conn.token_expiry if drive_conn else None,
                connection_status="active" if drive_conn and drive_conn.connection_status == "active" else "active",
                scopes=settings.GOOGLE_DRIVE_SCOPES,
                is_cws_shared=(user.role == "admin"),
                connected_at=utc_now(),
            )
            db.add(storage_conn)
            db.commit()
            db.refresh(storage_conn)
        return storage_conn

    @classmethod
    def disconnect_connection(cls, db: Session, user: User) -> bool:
        """
        Disconnects the user's Google account.
        Does NOT copy, move, rename or delete original files in Google Drive,
        nor does it delete already indexed archive records.
        """
        conn = cls.get_user_connection(db, user)
        if not conn:
            return False

        # Attempt to revoke token with Google if real token exists
        raw_token = decrypt_token(conn.encrypted_access_token)
        if raw_token and not raw_token.startswith("mock-"):
            try:
                with httpx.Client(timeout=5.0) as client:
                    client.post(
                        "https://oauth2.googleapis.com/revoke",
                        params={"token": raw_token},
                        headers={"Content-Type": "application/x-www-form-urlencoded"},
                    )
            except Exception:
                pass

        conn.connection_status = "disconnected"
        conn.encrypted_access_token = None
        conn.encrypted_refresh_token = None
        db.commit()

        storage_conn = (
            db.query(StorageConnection)
            .filter(
                StorageConnection.user_id == user.id,
                StorageConnection.provider == "google_drive",
            )
            .first()
        )
        if storage_conn:
            storage_conn.connection_status = "disconnected"
            storage_conn.encrypted_access_token = None
            storage_conn.encrypted_refresh_token = None
            db.commit()

        # Log activity
        act = ActivityLog(
            user_id=user.id,
            user_name=user.full_name,
            user_role=user.role.capitalize(),
            action="drive_disconnected",
            action_label="Disconnected Google Drive Account",
            entity_type="drive_connection",
            entity_id=conn.id,
            entity_title=f"Google Account ({conn.google_email})",
            details=f"User {user.full_name} unlinked Google Drive ({conn.google_email}). Original files were untouched.",
        )
        db.add(act)
        db.commit()

        return True

    @classmethod
    def get_adapter_for_user(cls, conn: DriveConnection) -> Any:
        """
        Instantiates appropriate Google Drive adapter for this connection.
        If real OAuth tokens and GCP config are present, uses RealGoogleDriveAdapter.
        Otherwise uses user-persona MockDriveAdapter.
        """
        raw_access = decrypt_token(conn.encrypted_access_token)
        raw_refresh = decrypt_token(conn.encrypted_refresh_token)

        if cls.is_oauth_configured() and raw_access and not raw_access.startswith("mock-"):
            real_adapter = RealGoogleDriveAdapter(
                access_token=raw_access,
                refresh_token=raw_refresh,
                token_expiry=conn.token_expiry,
            )
            if real_adapter.is_connected():
                return real_adapter

        # Use mock adapter isolated to this user's identity/email
        return MockDriveAdapter(user_identifier=f"{conn.app_user_id}_{conn.google_email}")

    @classmethod
    def list_files(
        cls,
        db: Session,
        user: User,
        folder_id: Optional[str] = None,
        search: Optional[str] = None,
        mime_filter: Optional[str] = None,
        page_size: int = 50,
        page_token: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Lists files and folders accessible from the user's connected Google account."""
        conn = cls.get_user_connection(db, user)
        if not conn:
            raise NotFoundException(
                resource="Google Drive Connection",
                identifier=f"Please connect your Google Drive account first for user {user.full_name}.",
            )

        adapter = cls.get_adapter_for_user(conn)
        res = adapter.list_files(
            folder_id=folder_id,
            search=search,
            mime_filter=mime_filter,
            page_size=page_size,
            page_token=page_token,
            user_id=user.id,
        )

        # Mark which files have already been imported into the Smart Archive
        file_items = res.get("files", [])
        if file_items:
            file_ids = [f["id"] for f in file_items if not f.get("is_folder")]
            if file_ids:
                existing_imported = set(
                    r[0]
                    for r in db.query(Media.drive_file_id)
                    .filter(
                        Media.drive_file_id.in_(file_ids),
                        (Media.owner_user_id == user.id) | (Media.is_shared == True),
                    )
                    .all()
                )
                for f in file_items:
                    f["already_imported"] = f["id"] in existing_imported

        return res

    @classmethod
    def import_selected_files(
        cls,
        db: Session,
        user: User,
        file_ids: List[str],
        share_to_cws: bool = False,
        photographer: Optional[str] = None,
        location: Optional[str] = None,
        programme: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Imports selected Google Drive files into the CWS Smart Archive:
        - Creates non-destructive metadata records referencing the user's connection.
        - Prevents duplicate imports.
        - Leaves original Google Drive files completely unmodified.
        """
        conn = cls.get_user_connection(db, user)
        if not conn:
            raise NotFoundException(
                resource="Google Drive Connection",
                identifier="No active Google Drive connection found. Please connect your Drive account.",
            )

        adapter = cls.get_adapter_for_user(conn)
        now = utc_now()

        # Find existing files to prevent duplicate imports
        existing_imported = set(
            r[0]
            for r in db.query(Media.drive_file_id)
            .filter(
                Media.drive_file_id.in_(file_ids),
                (Media.owner_user_id == user.id) | (Media.is_shared == True),
            )
            .all()
        )

        imported_items = []
        skipped_items = []

        for fid in file_ids:
            if fid in existing_imported:
                skipped_items.append({"file_id": fid, "reason": "Already imported into archive"})
                continue

            # Fetch metadata from connected Drive
            f_meta = adapter.get_file_metadata(fid)
            if not f_meta:
                skipped_items.append({"file_id": fid, "reason": "File not found or access denied in Google Drive"})
                continue

            if f_meta.get("is_folder"):
                skipped_items.append({"file_id": fid, "reason": "Folder cannot be imported directly as media"})
                continue

            mime = f_meta.get("mimeType", "")
            media_type = "video" if "video" in mime.lower() else "image"

            # Derive species or subject tags from filename
            fname = f_meta.get("name", "")
            species_common = None
            for s in ["tiger", "elephant", "leopard", "dhole", "gaur", "hornbill", "sloth bear", "cobra", "sambar", "macaque"]:
                if s in fname.lower():
                    species_common = s.title()
                    break

            import uuid
            new_id = str(uuid.uuid4())
            new_media = Media(
                id=new_id,
                drive_file_id=fid,
                owner_user_id=user.id,
                drive_connection_id=conn.id,
                is_shared=share_to_cws,
                file_name=fname,
                mime_type=mime,
                media_type=media_type,
                drive_url=f_meta.get("webViewLink", f"https://drive.google.com/file/d/{fid}/view"),
                thumbnail_url=f_meta.get("thumbnailLink") or "https://images.unsplash.com/photo-1557050543-4d5f4e07ef46?auto=format&fit=crop&w=800&q=80",
                preview_url=f_meta.get("thumbnailLink"),
                file_size_bytes=f_meta.get("size"),
                description=f"Imported from user Google Drive ({conn.google_email}): {fname}",
                species_common=species_common,
                location=location or "Western Ghats, India",
                photographer=photographer or user.full_name,
                programme=programme or ("Wild Seve" if "wild_seve" in fname.lower() else "Species Monitoring"),
                keywords=[k.strip() for k in [species_common, location, programme] if k],
                usage_rights_status="known",
                review_status="pending",
                last_synced_at=now,
            )
            db.add(new_media)
            imported_items.append({
                "id": new_id,
                "drive_file_id": fid,
                "file_name": fname,
                "media_type": media_type,
                "is_shared": share_to_cws,
            })

        db.commit()

        # Update last_synced_at on connection
        conn.last_synced_at = now
        db.commit()

        # Log activity
        if imported_items:
            act = ActivityLog(
                user_id=user.id,
                user_name=user.full_name,
                user_role=user.role.capitalize(),
                action="drive_imported",
                action_label="Imported Drive Files to Archive",
                entity_type="media",
                entity_id=conn.id,
                entity_title=f"{len(imported_items)} files from Drive ({conn.google_email})",
                details=f"Indexed {len(imported_items)} files into CWS Smart Archive. Original Google Drive files were not modified.",
            )
            db.add(act)
            db.commit()

        return {
            "imported_count": len(imported_items),
            "skipped_count": len(skipped_items),
            "total_selected": len(file_ids),
            "imported_items": imported_items,
            "skipped_items": skipped_items,
            "message": f"Successfully imported {len(imported_items)} files to CWS Smart Archive. ({len(skipped_items)} duplicates skipped).",
            "success": True,
        }

    @classmethod
    def get_sync_history(cls, db: Session, user: User) -> List[Dict[str, Any]]:
        """Retrieves recent sync history logs."""
        logs = (
            db.query(SyncLog)
            .order_by(SyncLog.started_at.desc())
            .limit(20)
            .all()
        )
        return [
            {
                "id": l.id,
                "started_at": l.started_at.isoformat(),
                "completed_at": l.completed_at.isoformat() if l.completed_at else None,
                "status": l.status,
                "files_scanned": l.files_scanned,
                "files_added": l.files_added,
                "files_updated": l.files_updated,
                "files_skipped": l.files_skipped,
                "triggered_by": l.triggered_by,
                "error_details": l.error_details,
            }
            for l in logs
        ]
