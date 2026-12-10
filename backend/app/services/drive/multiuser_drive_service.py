import os
import hmac
import hashlib
import json
import base64
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime, timezone, timedelta
from urllib.parse import urlencode

import httpx
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.core.config import settings
from app.database.session import SessionLocal
from app.core.encryption import encrypt_token, decrypt_token
from app.core.exceptions import (
    CWSException,
    NotFoundException,
    ValidationErrorException,
    PermissionDeniedException,
)
from app.models.user import User
from app.models.drive_connection import DriveConnection
from app.models.media import Media
from app.models.sync_log import SyncLog
from app.models.activity_log import ActivityLog
from app.services.drive.mock_drive_adapter import MockDriveAdapter
from app.services.drive.real_drive_adapter import (
    RealGoogleDriveAdapter,
    SUPPORTED_IMAGE_MIME_TYPES,
    is_valid_api_key_value,
    validate_drive_resource_id,
)

MAX_IMPORT_FILE_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB
MAX_IMPORT_BATCH_SIZE = 50


def _parse_iso_datetime(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if not dt:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _sanitize_return_to(return_to: Optional[str]) -> str:
    """Ensures post-OAuth return route is a safe relative application path."""
    cleaned = (return_to or "").strip()
    if (
        cleaned
        and cleaned.startswith("/")
        and not cleaned.startswith("//")
        and "://" not in cleaned
        and "\\" not in cleaned
    ):
        return cleaned
    return "/settings"


class MultiUserDriveService:
    """
    Core service handling multi-user Google Drive connections,
    OAuth lifecycle, encrypted credentials management, folder browsing,
    and non-destructive metadata imports into the CWS Smart Archive.
    """

    @staticmethod
    def is_production_env() -> bool:
        return (settings.APP_ENV or "").strip().lower() == "production"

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
            "To connect Google Drive via official Google OAuth 2.0:\n"
            "1. Open Google Cloud Console (https://console.cloud.google.com) and enable Google Drive API.\n"
            "2. Configure OAuth Consent Screen (App name: CWS SMART ARCHIVE, scopes: drive.readonly, userinfo.email, userinfo.profile).\n"
            "3. Create OAuth 2.0 Web Application credentials and set Authorized JavaScript origin to your Vercel frontend URL.\n"
            f"4. Add Authorized redirect URI: `{settings.GOOGLE_DRIVE_REDIRECT_URI}` (or your Render `/api/drive/callback` URL).\n"
            "5. Configure GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, GOOGLE_DRIVE_REDIRECT_URI, and ENCRYPTION_KEY in Render environment variables."
        )

    @classmethod
    def create_oauth_state(
        cls,
        user: User,
        return_to: str = "/settings",
        redirect_uri: Optional[str] = None,
    ) -> str:
        """
        Generates a secure, signed state parameter embedding the user ID,
        expiration timestamp, return route, redirect URI, and cryptographic HMAC.
        """
        payload = {
            "uid": user.id,
            "return_to": _sanitize_return_to(return_to),
            "redirect_uri": redirect_uri or settings.GOOGLE_DRIVE_REDIRECT_URI,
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
    def verify_oauth_state(cls, state: str) -> Dict[str, Any]:
        """Verifies state signature and expiration, returning authenticated payload dict."""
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
            return payload
        except CWSException:
            raise
        except Exception:
            raise ValidationErrorException("Malformed OAuth state parameter.")

    @classmethod
    def generate_connect_url(
        cls,
        user: User,
        redirect_uri: Optional[str] = None,
        return_to: str = "/settings",
        force_prompt: bool = True,
    ) -> Dict[str, Any]:
        """
        Builds Google's official sign-in and consent authorization URL.
        In production, fails closed with 503 if GCP OAuth credentials are missing.
        """
        target_redirect = (redirect_uri or settings.GOOGLE_DRIVE_REDIRECT_URI).strip()
        safe_return = _sanitize_return_to(return_to)
        state = cls.create_oauth_state(user, return_to=safe_return, redirect_uri=target_redirect)

        configured = cls.is_oauth_configured()
        if configured:
            params = {
                "client_id": settings.GOOGLE_CLIENT_ID.strip(),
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

        if cls.is_production_env():
            raise CWSException(
                status_code=503,
                message="Google Drive OAuth 2.0 credentials (GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET) are not configured on the backend.",
                error_code="DRIVE_OAUTH_NOT_CONFIGURED",
            )

        # Development/test evaluation URL when local GCP credentials are unset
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
            "message": "Google Cloud credentials not yet set. Providing local development evaluation URL.",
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
        state_payload = cls.verify_oauth_state(state)
        app_user_id = state_payload["uid"]
        target_redirect = (state_payload.get("redirect_uri") or settings.GOOGLE_DRIVE_REDIRECT_URI).strip()
        user = db.query(User).filter(User.id == app_user_id).first()
        if not user:
            raise NotFoundException(resource="User", identifier=app_user_id)

        now = utc_now()
        if cls.is_production_env():
            if not cls.is_oauth_configured():
                raise CWSException(
                    status_code=503,
                    message="Google Drive OAuth 2.0 credentials are not configured on the backend.",
                    error_code="DRIVE_OAUTH_NOT_CONFIGURED",
                )
            is_simulation = False
        else:
            is_simulation = code.startswith("mock_oauth_code") or not cls.is_oauth_configured()

        if is_simulation:
            # Simulated multi-user connection response for dev/test only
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
                google_email = email_map[user.id]
            elif user.email:
                google_email = user.email
            else:
                google_email = f"{user.id}@gmail.com"
            google_user_id = f"g-usr-{user.id}"
            profile_pic = user.profile_image or f"https://api.dicebear.com/7.x/initials/svg?seed={user.full_name}"
            enc_access = encrypt_token(f"mock-access-token-{user.id}")
            enc_refresh = encrypt_token(f"mock-refresh-token-{user.id}")
            token_expiry = now + timedelta(hours=24)
            granted_scope = settings.GOOGLE_DRIVE_SCOPES
        else:
            # Live Google OAuth 2.0 token exchange
            token_endpoint = "https://oauth2.googleapis.com/token"
            data = {
                "code": code,
                "client_id": settings.GOOGLE_CLIENT_ID.strip(),
                "client_secret": settings.GOOGLE_CLIENT_SECRET.strip(),
                "redirect_uri": target_redirect,
                "grant_type": "authorization_code",
            }
            with httpx.Client(timeout=15.0) as client:
                res = client.post(token_endpoint, data=data)
                if res.status_code != 200:
                    raise ValidationErrorException(f"Google token exchange failed: {res.text}")
                token_data = res.json()

                access_token = token_data.get("access_token")
                refresh_token = token_data.get("refresh_token")
                expires_in = int(token_data.get("expires_in", 3600))
                granted_scope = token_data.get("scope") or settings.GOOGLE_DRIVE_SCOPES
                if not access_token:
                    raise ValidationErrorException("Google did not return an access token.")
                token_expiry = now + timedelta(seconds=expires_in)

                # Fetch user profile from Google UserInfo endpoint
                userinfo_res = client.get(
                    "https://www.googleapis.com/oauth2/v2/userinfo",
                    headers={"Authorization": f"Bearer {access_token}"},
                )
                if userinfo_res.status_code != 200:
                    raise ValidationErrorException(
                        "Failed to verify connected Google account profile via UserInfo API."
                    )
                g_info = userinfo_res.json()
                google_user_id = g_info.get("id")
                google_email = g_info.get("email")
                profile_pic = g_info.get("picture")
                if not google_email:
                    raise ValidationErrorException("Google did not return an email address for this connection.")

                enc_access = encrypt_token(access_token)
                enc_refresh = encrypt_token(refresh_token) if refresh_token else None

        # Upsert or replace connection for this application user
        conn = (
            db.query(DriveConnection)
            .filter(DriveConnection.app_user_id == user.id)
            .order_by(DriveConnection.connected_at.desc())
            .first()
        )
        if not conn:
            conn = DriveConnection(
                app_user_id=user.id,
                google_user_id=google_user_id,
                google_email=google_email,
                profile_picture=profile_pic,
                encrypted_access_token=enc_access,
                encrypted_refresh_token=enc_refresh,
                token_expiry=token_expiry,
                connection_status="active",
                is_cws_shared=(user.role == "admin"),
                scope=granted_scope,
                connected_at=now,
                last_synced_at=now,
            )
            db.add(conn)
        else:
            account_changed = bool(
                (google_user_id and conn.google_user_id and conn.google_user_id != google_user_id)
                or (google_email and conn.google_email and conn.google_email.lower() != google_email.lower())
            )
            conn.google_user_id = google_user_id
            conn.google_email = google_email
            conn.profile_picture = profile_pic
            conn.encrypted_access_token = enc_access
            if enc_refresh:
                conn.encrypted_refresh_token = enc_refresh
            elif account_changed:
                conn.encrypted_refresh_token = None
            conn.token_expiry = token_expiry
            conn.connection_status = "active"
            conn.scope = granted_scope
            conn.connected_at = now
            conn.last_synced_at = now

        db.commit()
        db.refresh(conn)

        # Ensure any stale duplicate connection rows for this user remain disconnected
        (
            db.query(DriveConnection)
            .filter(
                DriveConnection.app_user_id == user.id,
                DriveConnection.id != conn.id,
                DriveConnection.connection_status.in_(["active", "expired"]),
            )
            .update({"connection_status": "disconnected"}, synchronize_session=False)
        )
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
            entity_title=f"Google Account ({google_email})",
            details=f"User {user.full_name} successfully authenticated and linked Google Drive ({google_email}).",
        )
        db.add(act)
        db.commit()

        return conn

    @classmethod
    def get_user_connection(
        cls,
        db: Session,
        user: User,
        include_expired: bool = False,
    ) -> Optional[DriveConnection]:
        """Retrieves the Google Drive connection owned by the given user."""
        active_conn = (
            db.query(DriveConnection)
            .filter(
                DriveConnection.app_user_id == user.id,
                DriveConnection.connection_status == "active",
            )
            .order_by(DriveConnection.connected_at.desc())
            .first()
        )
        if active_conn or not include_expired:
            return active_conn
        return (
            db.query(DriveConnection)
            .filter(
                DriveConnection.app_user_id == user.id,
                DriveConnection.connection_status == "expired",
            )
            .order_by(DriveConnection.connected_at.desc())
            .first()
        )

    @classmethod
    def _require_active_connection(
        cls,
        db: Session,
        user: User,
        missing_message: Optional[str] = None,
    ) -> DriveConnection:
        """
        Resolves the user's active Google Drive connection or raises clear,
        user-facing HTTP 401/404 errors without awkward identifier wrapping.
        """
        conn = cls.get_user_connection(db, user, include_expired=True)
        if conn and conn.connection_status == "expired":
            raise CWSException(
                status_code=401,
                message=(
                    f"Google Drive authorization for {user.full_name} has expired or was revoked. "
                    "Please reconnect your Google Drive account."
                ),
                error_code="DRIVE_TOKEN_EXPIRED",
            )
        if not conn or conn.connection_status != "active":
            raise CWSException(
                status_code=404,
                message=missing_message
                or f"No active Google Drive connection found for {user.full_name}. Please connect your Google Drive account first.",
                error_code="GOOGLE_DRIVE_CONNECTION_NOT_FOUND",
            )
        return conn

    @classmethod
    def disconnect_connection(cls, db: Session, user: User) -> bool:
        """
        Disconnects the user's Google account.
        Revokes token with Google if real tokens exist.
        Does NOT copy, move, rename or delete original files in Google Drive,
        nor does it delete already indexed archive records.
        """
        conn = cls.get_user_connection(db, user, include_expired=True)
        if not conn:
            return False

        # Attempt to revoke token with Google if real token exists (refresh token preferred for revocation)
        raw_refresh = decrypt_token(conn.encrypted_refresh_token) if conn.encrypted_refresh_token else None
        raw_access = decrypt_token(conn.encrypted_access_token) if conn.encrypted_access_token else None
        token_to_revoke = raw_refresh or raw_access

        if token_to_revoke and not token_to_revoke.startswith("mock-"):
            try:
                with httpx.Client(timeout=5.0) as client:
                    client.post(
                        "https://oauth2.googleapis.com/revoke",
                        params={"token": token_to_revoke},
                        headers={"Content-Type": "application/x-www-form-urlencoded"},
                    )
            except Exception:
                pass

        conn.connection_status = "disconnected"
        conn.encrypted_access_token = None
        conn.encrypted_refresh_token = None
        conn.token_expiry = None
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
    def refresh_connection_tokens(cls, db: Session, conn: DriveConnection) -> Optional[str]:
        """
        Refreshes expired or expiring Google OAuth access tokens for the connection.
        If refresh succeeds, encrypts and persists the new tokens in Neon / SQLite.
        If Google reports invalid_grant (revoked or expired refresh token),
        updates connection_status to 'expired'.
        """
        if not conn or conn.connection_status != "active":
            return None

        now = utc_now()
        expiry_utc = _as_utc(conn.token_expiry)
        # If token is valid for more than 5 minutes, return decrypted access token directly
        if expiry_utc and expiry_utc > now + timedelta(minutes=5):
            return decrypt_token(conn.encrypted_access_token)

        raw_refresh = decrypt_token(conn.encrypted_refresh_token) if conn.encrypted_refresh_token else None
        if not raw_refresh:
            if expiry_utc and expiry_utc <= now:
                conn.connection_status = "expired"
                db.commit()
                raise CWSException(
                    status_code=401,
                    message="Google Drive authorization expired. Please reconnect your account.",
                    error_code="DRIVE_TOKEN_EXPIRED",
                )
            return decrypt_token(conn.encrypted_access_token)

        # Handle simulation refresh in non-production dev/test mode only
        if raw_refresh.startswith("mock-") or (not cls.is_oauth_configured() and not cls.is_production_env()):
            conn.token_expiry = now + timedelta(hours=24)
            conn.last_synced_at = now
            db.commit()
            return decrypt_token(conn.encrypted_access_token)

        if not cls.is_oauth_configured():
            raise CWSException(
                status_code=503,
                message="Google Drive OAuth 2.0 credentials are not configured on the backend.",
                error_code="DRIVE_OAUTH_NOT_CONFIGURED",
            )

        # Real Google OAuth token refresh
        token_endpoint = "https://oauth2.googleapis.com/token"
        refresh_data = {
            "client_id": settings.GOOGLE_CLIENT_ID.strip(),
            "client_secret": settings.GOOGLE_CLIENT_SECRET.strip(),
            "refresh_token": raw_refresh,
            "grant_type": "refresh_token",
        }

        try:
            with httpx.Client(timeout=15.0) as client:
                res = client.post(token_endpoint, data=refresh_data)
                if res.status_code == 200:
                    token_info = res.json()
                    new_access = token_info.get("access_token")
                    new_refresh = token_info.get("refresh_token")
                    expires_in = int(token_info.get("expires_in", 3600))
                    if not new_access:
                        raise CWSException(
                            status_code=401,
                            message="Google token refresh returned an empty access token.",
                            error_code="DRIVE_TOKEN_EXPIRED",
                        )

                    conn.encrypted_access_token = encrypt_token(new_access)
                    if new_refresh:
                        conn.encrypted_refresh_token = encrypt_token(new_refresh)
                    conn.token_expiry = now + timedelta(seconds=expires_in)
                    conn.connection_status = "active"
                    conn.last_synced_at = now
                    db.commit()
                    db.refresh(conn)
                    return new_access
                elif res.status_code in (400, 401) and "invalid_grant" in res.text:
                    conn.connection_status = "expired"
                    db.commit()
                    raise CWSException(
                        status_code=401,
                        message="Google Drive authorization has expired or was revoked. Please reconnect your account.",
                        error_code="DRIVE_TOKEN_EXPIRED",
                    )
                else:
                    raise ValidationErrorException(f"Failed to refresh Google Drive token: {res.text}")
        except CWSException:
            raise
        except Exception as e:
            raise ValidationErrorException(f"Network error refreshing Google Drive token: {e}")

    @classmethod
    def get_adapter_for_user(cls, conn: DriveConnection, db: Optional[Session] = None) -> Any:
        """
        Instantiates appropriate Google Drive adapter for this connection.
        Refreshes expired tokens against Neon/SQLite before initializing RealGoogleDriveAdapter.
        In production, never falls back to MockDriveAdapter.
        """
        if db and conn.connection_status == "active":
            cls.refresh_connection_tokens(db, conn)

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
            if cls.is_production_env():
                raise CWSException(
                    status_code=503,
                    message="Failed to initialize Google Drive OAuth client.",
                    error_code="DRIVE_NOT_CONFIGURED",
                )

        if cls.is_production_env():
            if not cls.is_oauth_configured():
                raise CWSException(
                    status_code=503,
                    message="Google Drive OAuth 2.0 credentials are not configured on the backend.",
                    error_code="DRIVE_OAUTH_NOT_CONFIGURED",
                )
            raise CWSException(
                status_code=401,
                message="Google Drive connection credentials are invalid or expired. Please reconnect your account.",
                error_code="DRIVE_TOKEN_EXPIRED",
            )

        # Use mock adapter only in non-production dev/test mode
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
        conn = cls._require_active_connection(
            db,
            user,
            missing_message=f"No active Google Drive connection found for {user.full_name}. Please connect your Google Drive account first.",
        )

        adapter = cls.get_adapter_for_user(conn, db=db)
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
        run_cloud_vision: bool = False,
    ) -> Dict[str, Any]:
        """
        Imports selected files from the user's connected Google Drive into CWS Smart Archive:
        - Validates file IDs, batch limits, MIME types, sizes, and duplicate Drive file IDs.
        - Links records cleanly to user's DriveConnection and optionally schedules Cloud Vision AI.
        - Never modifies, renames, moves, or deletes original Google Drive files.
        """
        if not file_ids:
            raise ValidationErrorException("At least one Google Drive file ID must be selected.")

        unique_ids: List[str] = []
        seen = set()
        for raw_id in file_ids:
            clean_id = validate_drive_resource_id(raw_id, "file")
            if clean_id not in seen:
                seen.add(clean_id)
                unique_ids.append(clean_id)

        if len(unique_ids) > MAX_IMPORT_BATCH_SIZE:
            raise ValidationErrorException(
                f"Cannot import more than {MAX_IMPORT_BATCH_SIZE} files in a single request."
            )

        conn = cls._require_active_connection(
            db,
            user,
            missing_message="No active Google Drive connection found. Please connect your Google Drive account first.",
        )

        adapter = cls.get_adapter_for_user(conn, db=db)
        is_live_adapter = isinstance(adapter, RealGoogleDriveAdapter)
        now = utc_now()

        # Check all existing drive_file_ids to satisfy global unique constraint & skip duplicates
        existing_imported = {
            r[0]
            for r in db.query(Media.drive_file_id)
            .filter(Media.drive_file_id.in_(unique_ids))
            .all()
        }

        from app.services.ai.tagging_service import TaggingService

        can_run_ai = bool(
            run_cloud_vision and (settings.CLOUD_VISION_ENABLED or TaggingService.is_gemini_configured())
        )

        imported_items: List[Dict[str, Any]] = []
        skipped_items: List[Dict[str, Any]] = []

        import uuid

        for fid in unique_ids:
            if fid in existing_imported:
                skipped_items.append({"file_id": fid, "reason": "Already imported into archive"})
                continue

            try:
                f_meta = adapter.get_file_metadata(fid, raise_on_error=True) if is_live_adapter else adapter.get_file_metadata(fid)
            except CWSException as exc:
                if exc.error_code in ("DRIVE_TOKEN_EXPIRED", "DRIVE_QUOTA_EXCEEDED", "DRIVE_NOT_CONFIGURED"):
                    raise
                skipped_items.append({"file_id": fid, "reason": exc.message})
                continue

            if not f_meta:
                skipped_items.append({"file_id": fid, "reason": "File not found or access denied in Google Drive"})
                continue

            if f_meta.get("trashed"):
                skipped_items.append({"file_id": fid, "reason": "File is in Google Drive Trash and cannot be imported"})
                continue

            if f_meta.get("is_folder"):
                skipped_items.append({"file_id": fid, "reason": "Folder cannot be imported directly as media"})
                continue

            mime = (f_meta.get("mimeType") or "").lower()
            is_video = mime.startswith("video/")
            is_image = mime in SUPPORTED_IMAGE_MIME_TYPES
            if not is_image and not is_video:
                skipped_items.append(
                    {"file_id": fid, "reason": f"Unsupported media MIME type '{mime or 'unknown'}'"}
                )
                continue

            size_bytes = f_meta.get("size")
            if is_live_adapter and size_bytes is not None:
                if size_bytes <= 0:
                    skipped_items.append({"file_id": fid, "reason": "File is empty (0 bytes)"})
                    continue
                if size_bytes > MAX_IMPORT_FILE_SIZE_BYTES:
                    skipped_items.append(
                        {"file_id": fid, "reason": f"File exceeds maximum allowed size ({MAX_IMPORT_FILE_SIZE_BYTES} bytes)"}
                    )
                    continue

            media_type = "video" if is_video else "image"
            fname = f_meta.get("name") or f"DRIVE_FILE_{fid}"
            should_analyze = bool(can_run_ai and not is_video)

            species_common = None
            if not is_live_adapter:
                for s in ["tiger", "elephant", "leopard", "dhole", "gaur", "hornbill", "sloth bear", "cobra", "sambar", "macaque"]:
                    if s in fname.lower():
                        species_common = s.title()
                        break

            new_id = str(uuid.uuid4())
            thumb = f_meta.get("thumbnailLink") or ""
            drive_url = f_meta.get("webViewLink") or f"https://drive.google.com/file/d/{fid}/view"
            parent_folder_id = f_meta.get("parent_id") or (target_folder_id if target_folder_id and target_folder_id != "root" else None)
            new_media = Media(
                id=new_id,
                drive_file_id=fid,
                source_provider="google_drive",
                parent_folder_id=parent_folder_id,
                owner_user_id=user.id,
                drive_connection_id=conn.id,
                is_shared=share_to_cws,
                file_name=fname,
                mime_type=mime,
                media_type=media_type,
                drive_url=drive_url,
                thumbnail_url=thumb,
                preview_url=f_meta.get("thumbnailLink"),
                file_size_bytes=size_bytes,
                description=None if is_live_adapter else f"Imported from user Google Drive ({conn.google_email}): {fname}",
                species_common=species_common,
                location=location.strip() if location and location.strip() else (None if is_live_adapter else "Western Ghats, India"),
                photographer=photographer.strip() if photographer and photographer.strip() else user.full_name,
                programme=programme.strip() if programme and programme.strip() else (None if is_live_adapter else "Species Monitoring"),
                keywords=[k.strip() for k in [species_common, location, programme] if k and k.strip()],
                usage_rights_status="unknown",
                review_status="pending",
                ai_analysis_status="processing" if should_analyze else "not_analyzed",
                source_created_at=_parse_iso_datetime(f_meta.get("createdTime")),
                source_modified_at=_parse_iso_datetime(f_meta.get("modifiedTime")),
                last_synced_at=now,
            )
            db.add(new_media)
            existing_imported.add(fid)
            imported_items.append({
                "id": new_id,
                "drive_file_id": fid,
                "source_provider": "google_drive",
                "parent_folder_id": parent_folder_id,
                "drive_url": drive_url,
                "file_name": fname,
                "mime_type": mime,
                "media_type": media_type,
                "file_size_bytes": size_bytes,
                "ai_analysis_status": "processing" if should_analyze else "not_analyzed",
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
                details=f"Indexed {len(imported_items)} files into CWS Smart Archive ({len(skipped_items)} skipped). Original Google Drive files were not modified.",
            )
            db.add(act)
            db.commit()

        return {
            "imported_count": len(imported_items),
            "skipped_count": len(skipped_items),
            "total_selected": len(unique_ids),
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

    @staticmethod
    def is_api_key_configured() -> bool:
        """Checks whether a non-placeholder Google Drive API v3 key is configured."""
        return is_valid_api_key_value(settings.GOOGLE_DRIVE_API_KEY)

    @classmethod
    def get_api_key_adapter(cls) -> RealGoogleDriveAdapter:
        """Initializes a Google Drive API v3 adapter using the backend API key."""
        if not cls.is_api_key_configured():
            raise CWSException(
                status_code=503,
                message="Google Drive API key is not configured on the backend.",
                error_code="DRIVE_NOT_CONFIGURED",
            )
        adapter = RealGoogleDriveAdapter(api_key=settings.GOOGLE_DRIVE_API_KEY)
        if not adapter.is_connected():
            raise CWSException(
                status_code=503,
                message="Failed to initialize Google Drive API v3 client.",
                error_code="DRIVE_NOT_CONFIGURED",
            )
        return adapter

    @classmethod
    def get_integration_status(cls, db: Session, user: User) -> Dict[str, Any]:
        """
        Returns authentic Google Drive integration capabilities and user connection status.
        Never exposes API keys or OAuth tokens, and never fabricates a connected state.
        """
        api_key_ready = cls.is_api_key_configured()
        oauth_ready = cls.is_oauth_configured()
        conn = cls.get_user_connection(db, user, include_expired=True)
        is_active = bool(conn and conn.connection_status == "active")

        return {
            "api_key_configured": api_key_ready,
            "oauth_configured": oauth_ready,
            "public_drive_access_available": api_key_ready,
            "private_drive_access_available": bool(oauth_ready and is_active),
            "user_connected": is_active,
            "connection_status": conn.connection_status if conn else "disconnected",
            "google_email": conn.google_email if conn else None,
            "supported_image_mime_types": list(SUPPORTED_IMAGE_MIME_TYPES),
            "max_import_file_size_bytes": MAX_IMPORT_FILE_SIZE_BYTES,
            "oauth_notice": (
                None
                if oauth_ready
                else "Google OAuth 2.0 client credentials (GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET) are not configured on the backend."
            ),
            "success": True,
        }

    @classmethod
    def list_public_folder(
        cls,
        db: Session,
        user: User,
        folder_id: str,
        search: Optional[str] = None,
        mime_filter: Optional[str] = "image",
        page_size: int = 50,
        page_token: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Lists accessible files and subfolders inside a public Google Drive folder via API v3."""
        clean_folder_id = validate_drive_resource_id(folder_id, "folder")
        adapter = cls.get_api_key_adapter()
        res = adapter.list_files(
            folder_id=clean_folder_id,
            search=search,
            mime_filter=mime_filter,
            page_size=page_size,
            page_token=page_token,
        )

        file_items = res.get("files", [])
        file_ids = [f["id"] for f in file_items if not f.get("is_folder") and f.get("id")]
        if file_ids:
            existing_imported = {
                r[0]
                for r in db.query(Media.drive_file_id)
                .filter(Media.drive_file_id.in_(file_ids))
                .all()
            }
            for f in file_items:
                f["already_imported"] = f["id"] in existing_imported

        return res

    @classmethod
    def get_public_file_metadata(cls, user: User, file_id: str) -> Dict[str, Any]:
        """Retrieves metadata for a single publicly accessible Google Drive file or folder."""
        clean_id = validate_drive_resource_id(file_id, "file")
        adapter = cls.get_api_key_adapter()
        meta = adapter.get_file_metadata(clean_id, raise_on_error=True)
        if not meta:
            raise NotFoundException(resource="Google Drive File", identifier=clean_id)
        return meta

    @classmethod
    def import_public_files(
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
        Real media-import foundation for publicly accessible Google Drive image files:
        - Validates Drive file IDs, image MIME types, and file sizes.
        - Checks duplicates by drive_file_id.
        - Preserves source Drive references and timestamps without modifying original files.
        - Prepares Media records with ai_analysis_status='not_analyzed' (no invented AI data).
        """
        if not file_ids:
            raise ValidationErrorException("At least one Google Drive file ID must be selected.")

        unique_ids: List[str] = []
        seen = set()
        for raw_id in file_ids:
            clean_id = validate_drive_resource_id(raw_id, "file")
            if clean_id not in seen:
                seen.add(clean_id)
                unique_ids.append(clean_id)

        if len(unique_ids) > MAX_IMPORT_BATCH_SIZE:
            raise ValidationErrorException(
                f"Cannot import more than {MAX_IMPORT_BATCH_SIZE} files in a single request."
            )

        adapter = cls.get_api_key_adapter()
        now = utc_now()

        existing_imported = {
            r[0]
            for r in db.query(Media.drive_file_id)
            .filter(Media.drive_file_id.in_(unique_ids))
            .all()
        }

        imported_items: List[Dict[str, Any]] = []
        skipped_items: List[Dict[str, Any]] = []

        import uuid

        for fid in unique_ids:
            if fid in existing_imported:
                skipped_items.append({"file_id": fid, "reason": "Already imported into archive"})
                continue

            try:
                f_meta = adapter.get_file_metadata(fid, raise_on_error=True)
            except CWSException as exc:
                if exc.error_code in ("DRIVE_NOT_CONFIGURED", "DRIVE_API_KEY_INVALID", "DRIVE_QUOTA_EXCEEDED"):
                    raise
                skipped_items.append({"file_id": fid, "reason": exc.message})
                continue

            if not f_meta:
                skipped_items.append({"file_id": fid, "reason": "File not found or inaccessible in Google Drive"})
                continue

            if f_meta.get("trashed"):
                skipped_items.append({"file_id": fid, "reason": "File is in Google Drive Trash and cannot be imported"})
                continue

            if f_meta.get("is_folder"):
                skipped_items.append({"file_id": fid, "reason": "Folders cannot be imported directly as media"})
                continue

            mime = (f_meta.get("mimeType") or "").lower()
            if mime not in SUPPORTED_IMAGE_MIME_TYPES:
                skipped_items.append(
                    {"file_id": fid, "reason": f"Unsupported MIME type '{mime or 'unknown'}'"}
                )
                continue

            size_bytes = f_meta.get("size")
            if size_bytes is not None:
                if size_bytes <= 0:
                    skipped_items.append({"file_id": fid, "reason": "File is empty (0 bytes)"})
                    continue
                if size_bytes > MAX_IMPORT_FILE_SIZE_BYTES:
                    skipped_items.append(
                        {"file_id": fid, "reason": f"File exceeds maximum allowed size ({MAX_IMPORT_FILE_SIZE_BYTES} bytes)"}
                    )
                    continue

            fname = f_meta.get("name") or f"DRIVE_FILE_{fid}"
            new_id = str(uuid.uuid4())
            drive_url = f_meta.get("webViewLink") or f"https://drive.google.com/file/d/{fid}/view"
            parent_folder_id = f_meta.get("parent_id")
            new_media = Media(
                id=new_id,
                drive_file_id=fid,
                source_provider="google_drive",
                parent_folder_id=parent_folder_id,
                owner_user_id=user.id,
                drive_connection_id=None,
                is_shared=share_to_cws,
                file_name=fname,
                mime_type=mime,
                media_type="image",
                drive_url=drive_url,
                thumbnail_url=f_meta.get("thumbnailLink") or "",
                preview_url=f_meta.get("thumbnailLink"),
                file_size_bytes=size_bytes,
                description=None,
                species_common=None,
                location=location.strip() if location and location.strip() else None,
                photographer=photographer.strip() if photographer and photographer.strip() else None,
                programme=programme.strip() if programme and programme.strip() else None,
                keywords=[],
                usage_rights_status="unknown",
                review_status="pending",
                ai_analysis_status="not_analyzed",
                source_created_at=_parse_iso_datetime(f_meta.get("createdTime")),
                source_modified_at=_parse_iso_datetime(f_meta.get("modifiedTime")),
                last_synced_at=now,
            )
            db.add(new_media)
            existing_imported.add(fid)
            imported_items.append(
                {
                    "id": new_id,
                    "drive_file_id": fid,
                    "source_provider": "google_drive",
                    "parent_folder_id": parent_folder_id,
                    "drive_url": drive_url,
                    "file_name": fname,
                    "mime_type": mime,
                    "media_type": "image",
                    "file_size_bytes": size_bytes,
                    "ai_analysis_status": "not_analyzed",
                    "is_shared": share_to_cws,
                }
            )

        if imported_items:
            act = ActivityLog(
                user_id=user.id,
                user_name=user.full_name,
                user_role=user.role.capitalize(),
                action="drive_imported",
                action_label="Imported Public Drive Files to Archive",
                entity_type="media",
                entity_id=imported_items[0]["id"],
                entity_title=f"{len(imported_items)} image(s) from Google Drive",
                details=(
                    f"Indexed {len(imported_items)} accessible Google Drive image(s) "
                    f"({len(skipped_items)} skipped). Original Drive files were not modified."
                ),
            )
            db.add(act)

        db.commit()

        return {
            "imported_count": len(imported_items),
            "skipped_count": len(skipped_items),
            "total_selected": len(unique_ids),
            "imported_items": imported_items,
            "skipped_items": skipped_items,
            "message": (
                f"Imported {len(imported_items)} image(s) into CWS Smart Archive "
                f"({len(skipped_items)} skipped)."
            ),
            "success": True,
        }

    @classmethod
    def start_public_folder_index_job(
        cls,
        db: Session,
        user: User,
        folder_id: str,
    ) -> Dict[str, Any]:
        """
        Validates public Google Drive folder accessibility and creates a persistent SyncLog job.
        Note: Background execution uses FastAPI BackgroundTasks (in-process; not durable across server restarts).
        """
        clean_folder_id = validate_drive_resource_id(folder_id, "folder")
        adapter = cls.get_api_key_adapter()
        folder_meta = adapter.get_folder_metadata(clean_folder_id)

        now = utc_now()
        sync_log = SyncLog(
            sync_type="public_folder",
            status="syncing",
            started_at=now,
            triggered_by=user.full_name,
        )
        db.add(sync_log)
        db.commit()
        db.refresh(sync_log)

        return {
            "job_id": sync_log.id,
            "folder_id": clean_folder_id,
            "folder_name": folder_meta.get("name") or clean_folder_id,
            "status": sync_log.status,
            "execution_mode": "in_process_background_task",
            "durable": False,
            "message": f"Queued background indexing for public Drive folder '{folder_meta.get('name') or clean_folder_id}'.",
            "success": True,
        }

    @classmethod
    def start_user_folder_index_job(
        cls,
        db: Session,
        user: User,
        folder_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Validates user's active Google Drive OAuth connection & folder access and queues a SyncLog job.
        """
        conn = cls._require_active_connection(
            db,
            user,
            missing_message="No active Google Drive connection found. Please connect your Google Drive account first.",
        )

        target_folder_id = "root" if not folder_id or folder_id == "root" else validate_drive_resource_id(folder_id, "folder")
        adapter = cls.get_adapter_for_user(conn, db=db)

        folder_name = "My Google Drive"
        if target_folder_id != "root":
            if isinstance(adapter, RealGoogleDriveAdapter):
                folder_meta = adapter.get_folder_metadata(target_folder_id)
                folder_name = folder_meta.get("name") or target_folder_id
            else:
                res = adapter.list_files(folder_id=target_folder_id, user_id=user.id, page_size=1)
                folder_name = (res.get("current_folder") or {}).get("name") or target_folder_id

        now = utc_now()
        sync_log = SyncLog(
            sync_type="user_oauth_folder",
            status="syncing",
            started_at=now,
            triggered_by=user.full_name,
        )
        db.add(sync_log)
        db.commit()
        db.refresh(sync_log)

        return {
            "job_id": sync_log.id,
            "folder_id": target_folder_id,
            "folder_name": folder_name,
            "status": sync_log.status,
            "execution_mode": "in_process_background_task",
            "durable": False,
            "message": f"Queued background indexing for your Google Drive folder '{folder_name}'.",
            "success": True,
        }

    @classmethod
    def _execute_folder_index_background(
        cls,
        job_id: str,
        folder_id: str,
        user_id: str,
        mode: str,
        share_to_cws: bool = True,
        run_cloud_vision: bool = True,
        photographer: Optional[str] = None,
        location: Optional[str] = None,
        programme: Optional[str] = None,
        session_factory: Callable[[], Session] = SessionLocal,
    ) -> None:
        """
        Shared background worker for Google Drive folder indexing + Cloud Vision analysis
        supporting both public API-key folders and authenticated user OAuth folders.
        """
        from app.services.ai.tagging_service import TaggingService

        db = session_factory()
        try:
            sync_log = db.query(SyncLog).filter(SyncLog.id == job_id).first()
            user = db.query(User).filter(User.id == user_id).first()
            if not sync_log or not user:
                return

            drive_connection_id: Optional[str] = None
            google_email_label: Optional[str] = None
            if mode == "oauth":
                conn = cls._require_active_connection(
                    db,
                    user,
                    missing_message="Active Google Drive connection is required for background indexing.",
                )
                adapter = cls.get_adapter_for_user(conn, db=db)
                drive_connection_id = conn.id
                google_email_label = conn.google_email
            else:
                adapter = cls.get_api_key_adapter()

            now = utc_now()
            files_scanned = 0
            files_added = 0
            files_skipped = 0
            error_count = 0
            error_notes: List[str] = []
            newly_imported_ids: List[str] = []

            page_token: Optional[str] = None
            max_pages = 10

            for _ in range(max_pages):
                list_kwargs: Dict[str, Any] = {
                    "folder_id": folder_id,
                    "mime_filter": "image_only" if mode == "public" else "image",
                    "page_size": 50,
                    "page_token": page_token,
                }
                if mode == "oauth":
                    list_kwargs["user_id"] = user.id

                res = adapter.list_files(**list_kwargs)
                batch = res.get("files", [])
                files_scanned += len(batch)

                candidate_ids = [f["id"] for f in batch if f.get("id") and not f.get("is_folder")]
                existing_ids = set()
                if candidate_ids:
                    existing_ids = {
                        r[0]
                        for r in db.query(Media.drive_file_id)
                        .filter(Media.drive_file_id.in_(candidate_ids))
                        .all()
                    }

                import uuid

                for f_meta in batch:
                    fid = f_meta.get("id")
                    if not fid or f_meta.get("is_folder") or f_meta.get("trashed"):
                        continue
                    if fid in existing_ids:
                        files_skipped += 1
                        continue

                    mime = (f_meta.get("mimeType") or "").lower()
                    if mime not in SUPPORTED_IMAGE_MIME_TYPES:
                        files_skipped += 1
                        continue

                    size_bytes = f_meta.get("size")
                    if size_bytes is not None and (size_bytes <= 0 or size_bytes > MAX_IMPORT_FILE_SIZE_BYTES):
                        files_skipped += 1
                        continue

                    new_id = str(uuid.uuid4())
                    should_analyze = bool(
                        run_cloud_vision
                        and (settings.CLOUD_VISION_ENABLED or TaggingService.is_gemini_configured())
                    )
                    db.add(
                        Media(
                            id=new_id,
                            drive_file_id=fid,
                            source_provider="google_drive",
                            parent_folder_id=f_meta.get("parent_id") or (folder_id if folder_id and folder_id != "root" else None),
                            owner_user_id=user.id,
                            drive_connection_id=drive_connection_id,
                            is_shared=share_to_cws,
                            file_name=f_meta.get("name") or f"DRIVE_FILE_{fid}",
                            mime_type=mime,
                            media_type="image",
                            drive_url=f_meta.get("webViewLink") or f"https://drive.google.com/file/d/{fid}/view",
                            thumbnail_url=f_meta.get("thumbnailLink") or "",
                            preview_url=f_meta.get("thumbnailLink"),
                            file_size_bytes=size_bytes,
                            description=None,
                            species_common=None,
                            location=location.strip() if location and location.strip() else None,
                            photographer=(
                                photographer.strip()
                                if photographer and photographer.strip()
                                else (user.full_name if mode == "oauth" else None)
                            ),
                            programme=programme.strip() if programme and programme.strip() else None,
                            keywords=[],
                            usage_rights_status="unknown",
                            review_status="pending",
                            ai_analysis_status="processing" if should_analyze else "not_analyzed",
                            source_created_at=_parse_iso_datetime(f_meta.get("createdTime")),
                            source_modified_at=_parse_iso_datetime(f_meta.get("modifiedTime")),
                            last_synced_at=now,
                        )
                    )
                    existing_ids.add(fid)
                    newly_imported_ids.append(new_id)
                    files_added += 1

                db.commit()
                page_token = res.get("next_page_token")
                if not page_token:
                    break

            if run_cloud_vision and (settings.CLOUD_VISION_ENABLED or TaggingService.is_gemini_configured()) and newly_imported_ids:
                budget_exhausted = False
                for mid in newly_imported_ids:
                    if budget_exhausted:
                        m_row = db.query(Media).filter(Media.id == mid).first()
                        if m_row and m_row.ai_analysis_status == "processing":
                            m_row.ai_analysis_status = "not_analyzed"
                            m_row.ai_error_message = "Deferred: monthly Cloud Vision limit reached."
                            db.commit()
                        continue
                    try:
                        TaggingService.trigger_preferred_ai_analysis(db=db, media_id=mid, user=user)
                    except CWSException as exc:
                        error_count += 1
                        error_notes.append(exc.message)
                        if exc.error_code == "CLOUD_VISION_MONTHLY_LIMIT_REACHED":
                            budget_exhausted = True
                            m_row = db.query(Media).filter(Media.id == mid).first()
                            if m_row and m_row.ai_analysis_status == "processing":
                                m_row.ai_analysis_status = "not_analyzed"
                                m_row.ai_error_message = exc.message
                                db.commit()

            sync_log.status = "success"
            sync_log.files_scanned = files_scanned
            sync_log.files_added = files_added
            sync_log.files_skipped = files_skipped
            sync_log.error_count = error_count
            sync_log.error_details = "; ".join(error_notes[:5]) if error_notes else None
            sync_log.completed_at = utc_now()
            db.add(
                ActivityLog(
                    user_id=user.id,
                    user_name=user.full_name,
                    user_role=user.role.capitalize(),
                    action="drive_folder_indexed",
                    action_label=(
                        "Indexed Connected Google Drive Folder"
                        if mode == "oauth"
                        else "Indexed Public Google Drive Folder"
                    ),
                    entity_type="drive",
                    entity_id=sync_log.id,
                    entity_title=(
                        f"Google Drive ({google_email_label}) Folder ({folder_id})"
                        if mode == "oauth"
                        else f"Public Drive Folder ({folder_id})"
                    ),
                    details=f"Scanned {files_scanned} item(s), added {files_added}, skipped {files_skipped}. Original Drive files were untouched.",
                )
            )
            db.commit()
        except Exception as exc:
            db.rollback()
            sync_log = db.query(SyncLog).filter(SyncLog.id == job_id).first()
            if sync_log:
                sync_log.status = "error"
                sync_log.error_count = 1
                sync_log.error_details = getattr(exc, "message", str(exc))[:500]
                sync_log.completed_at = utc_now()
                db.commit()
        finally:
            db.close()

    @classmethod
    def run_public_folder_index_background(
        cls,
        job_id: str,
        folder_id: str,
        user_id: str,
        share_to_cws: bool = True,
        run_cloud_vision: bool = True,
        photographer: Optional[str] = None,
        location: Optional[str] = None,
        programme: Optional[str] = None,
        session_factory: Callable[[], Session] = SessionLocal,
    ) -> None:
        """In-process background worker for public Google Drive folder indexing."""
        cls._execute_folder_index_background(
            job_id=job_id,
            folder_id=folder_id,
            user_id=user_id,
            mode="public",
            share_to_cws=share_to_cws,
            run_cloud_vision=run_cloud_vision,
            photographer=photographer,
            location=location,
            programme=programme,
            session_factory=session_factory,
        )

    @classmethod
    def run_user_folder_index_background(
        cls,
        job_id: str,
        folder_id: str,
        user_id: str,
        share_to_cws: bool = True,
        run_cloud_vision: bool = True,
        photographer: Optional[str] = None,
        location: Optional[str] = None,
        programme: Optional[str] = None,
        session_factory: Callable[[], Session] = SessionLocal,
    ) -> None:
        """In-process background worker for user OAuth Google Drive folder indexing."""
        cls._execute_folder_index_background(
            job_id=job_id,
            folder_id=folder_id,
            user_id=user_id,
            mode="oauth",
            share_to_cws=share_to_cws,
            run_cloud_vision=run_cloud_vision,
            photographer=photographer,
            location=location,
            programme=programme,
            session_factory=session_factory,
        )

    @classmethod
    def get_sync_job_status(cls, db: Session, job_id: str) -> Dict[str, Any]:
        log = db.query(SyncLog).filter(SyncLog.id == job_id).first()
        if not log:
            raise NotFoundException(resource="Sync Job", identifier=job_id)
        return {
            "id": log.id,
            "started_at": log.started_at.isoformat(),
            "completed_at": log.completed_at.isoformat() if log.completed_at else None,
            "status": log.status,
            "files_scanned": log.files_scanned,
            "files_added": log.files_added,
            "files_updated": log.files_updated,
            "files_skipped": log.files_skipped,
            "error_count": log.error_count,
            "triggered_by": log.triggered_by,
            "error_details": log.error_details,
            "execution_mode": "in_process_background_task",
            "durable": False,
            "success": True,
        }
