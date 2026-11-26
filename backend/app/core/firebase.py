import logging
import os
import threading
from typing import Any, Dict, Optional

logger = logging.getLogger("cws.firebase")

import firebase_admin
from firebase_admin import auth as firebase_auth
from firebase_admin import credentials
from fastapi import status
from google.auth.exceptions import DefaultCredentialsError
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token

from app.core.config import settings
from app.core.exceptions import (
    CWSException,
    EmailNotVerifiedException,
    NotFoundException,
    UnauthorizedException,
    ValidationErrorException,
)

_init_lock = threading.Lock()
_google_transport_request = google_requests.Request()


class FirebaseConfigurationError(CWSException):
    def __init__(self, message: str):
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            message=message,
            error_code="FIREBASE_CONFIGURATION_ERROR",
        )


def _load_credentials() -> Optional[credentials.Base]:
    sa_path = (settings.FIREBASE_SERVICE_ACCOUNT_PATH or "").strip()
    if sa_path:
        if not os.path.exists(sa_path):
            raise FirebaseConfigurationError(
                f"Configured FIREBASE_SERVICE_ACCOUNT_PATH does not exist: {sa_path}"
            )
        try:
            return credentials.Certificate(sa_path)
        except Exception as exc:
            raise FirebaseConfigurationError(
                f"Invalid Firebase service account certificate at FIREBASE_SERVICE_ACCOUNT_PATH: {exc}"
            )

    client_email = (settings.FIREBASE_CLIENT_EMAIL or "").strip()
    private_key = (settings.FIREBASE_PRIVATE_KEY or "").strip()
    if client_email and private_key:
        if not settings.FIREBASE_PROJECT_ID:
            raise FirebaseConfigurationError(
                "FIREBASE_PROJECT_ID is required when using FIREBASE_CLIENT_EMAIL and FIREBASE_PRIVATE_KEY."
            )
        try:
            cert_dict = {
                "type": "service_account",
                "project_id": settings.FIREBASE_PROJECT_ID.strip(),
                "client_email": client_email,
                "private_key": private_key.replace("\\n", "\n"),
                "token_uri": "https://oauth2.googleapis.com/token",
            }
            return credentials.Certificate(cert_dict)
        except Exception as exc:
            raise FirebaseConfigurationError(
                f"Invalid Firebase service account environment credentials: {exc}"
            )

    gac_path = (settings.GOOGLE_APPLICATION_CREDENTIALS or "").strip()
    if gac_path:
        if not os.path.exists(gac_path):
            raise FirebaseConfigurationError(
                f"Configured GOOGLE_APPLICATION_CREDENTIALS does not exist: {gac_path}"
            )
        try:
            return credentials.Certificate(gac_path)
        except Exception as exc:
            raise FirebaseConfigurationError(
                f"Invalid Firebase credentials in GOOGLE_APPLICATION_CREDENTIALS: {exc}"
            )

    return None


def get_firebase_app() -> firebase_admin.App:
    """Initializes and returns the singleton Firebase Admin app instance."""
    with _init_lock:
        if firebase_admin._apps:
            return firebase_admin.get_app()

        project_id = (settings.FIREBASE_PROJECT_ID or "").strip()
        cred = _load_credentials()

        if not project_id and cred is None:
            raise FirebaseConfigurationError(
                "Firebase Authentication is not configured. Set FIREBASE_PROJECT_ID and credentials on the backend."
            )

        options: Dict[str, Any] = {}
        if project_id:
            options["projectId"] = project_id

        try:
            return firebase_admin.initialize_app(credential=cred, options=options or None)
        except Exception as exc:
            raise FirebaseConfigurationError(f"Failed to initialize Firebase Admin SDK: {exc}")


def _verify_via_google_public_certs(id_token: str, project_id: str) -> Dict[str, Any]:
    """
    Verifies a Firebase ID token against Google's public Firebase x509 certificates
    (signature, expiry, issuer, project audience) without requiring local service-account JSON.
    """
    if not project_id:
        raise FirebaseConfigurationError("FIREBASE_PROJECT_ID must be set to verify Firebase tokens.")

    try:
        claims = google_id_token.verify_firebase_token(
            id_token,
            _google_transport_request,
            audience=project_id,
        )
    except ValueError as exc:
        msg = str(exc).lower()
        if "expired" in msg:
            raise UnauthorizedException("Firebase authentication token has expired.")
        raise UnauthorizedException("Invalid Firebase authentication token.")
    except Exception as exc:
        raise FirebaseConfigurationError(f"Unable to verify Firebase certificates: {exc}")

    if not isinstance(claims, dict):
        raise UnauthorizedException("Invalid Firebase token payload.")

    uid = claims.get("sub") or claims.get("user_id")
    if not uid:
        raise UnauthorizedException("Invalid Firebase token payload: missing subject UID.")
    claims.setdefault("uid", uid)
    return claims


def verify_firebase_id_token(id_token: str) -> Dict[str, Any]:
    """
    Verifies a Firebase ID token using Firebase Admin SDK.
    Checks signature, expiration, audience/project, and revocation when configured.
    When FIREBASE_CHECK_REVOKED=False and no local service-account file is present,
    verifies signature and claims directly via Google's public Firebase x509 certificates.
    """
    if not id_token or not id_token.strip():
        raise UnauthorizedException("Missing Firebase authentication token.")

    token_clean = id_token.strip()
    app = get_firebase_app()
    project_id = (settings.FIREBASE_PROJECT_ID or "").strip() or app.project_id

    try:
        decoded = firebase_auth.verify_id_token(
            token_clean,
            app=app,
            check_revoked=settings.FIREBASE_CHECK_REVOKED,
        )
        if not isinstance(decoded, dict) or not decoded.get("uid"):
            raise UnauthorizedException("Invalid Firebase token payload.")
        return decoded
    except UnauthorizedException:
        raise
    except FirebaseConfigurationError:
        raise
    except firebase_auth.ExpiredIdTokenError:
        raise UnauthorizedException("Firebase authentication token has expired.")
    except firebase_auth.RevokedIdTokenError:
        raise UnauthorizedException("Firebase authentication token has been revoked.")
    except firebase_auth.UserDisabledError:
        raise UnauthorizedException("Firebase account has been disabled.")
    except firebase_auth.InvalidIdTokenError:
        raise UnauthorizedException("Invalid Firebase authentication token.")
    except firebase_auth.CertificateFetchError as exc:
        raise FirebaseConfigurationError(
            f"Unable to fetch Firebase verification certificates: {exc}"
        )
    except DefaultCredentialsError:
        if settings.FIREBASE_CHECK_REVOKED:
            raise FirebaseConfigurationError(
                "Firebase Admin service-account credentials are required when FIREBASE_CHECK_REVOKED=True."
            )
        return _verify_via_google_public_certs(token_clean, project_id)
    except ValueError:
        raise UnauthorizedException("Invalid Firebase authentication token format.")
    except Exception as exc:
        if "default credentials" in str(exc).lower():
            if settings.FIREBASE_CHECK_REVOKED:
                raise FirebaseConfigurationError(
                    "Firebase Admin service-account credentials are required when FIREBASE_CHECK_REVOKED=True."
                )
            return _verify_via_google_public_certs(token_clean, project_id)
        raise UnauthorizedException("Unable to verify Firebase authentication token.")


def verify_firebase_identity(
    expected_email: str,
    firebase_uid: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Server-side Firebase Admin Auth lookup to resolve or verify a target Firebase account
    using the target workspace user's email (and optional expected UID on CLI operations).
    Fails closed (503 FIREBASE_CONFIGURATION_ERROR) when Admin credentials cannot verify.
    """
    email_clean = (expected_email or "").strip().lower()
    if not email_clean:
        raise ValidationErrorException("Target workspace user email is required for Firebase verification.")

    uid_clean = (firebase_uid or "").strip() or None
    app = get_firebase_app()

    try:
        fb_user = (
            firebase_auth.get_user(uid_clean, app=app)
            if uid_clean
            else firebase_auth.get_user_by_email(email_clean, app=app)
        )
    except firebase_auth.UserNotFoundError:
        raise NotFoundException("Firebase user", uid_clean or email_clean)
    except DefaultCredentialsError:
        raise FirebaseConfigurationError(
            "Server-side Firebase Admin credentials are required to verify target Firebase identity. "
            "Account linking failed closed."
        )
    except Exception as exc:
        if "default credentials" in str(exc).lower() or "credential" in str(exc).lower():
            raise FirebaseConfigurationError(
                "Server-side Firebase Admin credentials are required to verify target Firebase identity. "
                "Account linking failed closed."
            )
        raise FirebaseConfigurationError(f"Failed to verify target Firebase identity server-side: {exc}")

    resolved_uid = (getattr(fb_user, "uid", None) or "").strip()
    if not resolved_uid:
        raise ValidationErrorException("Verified Firebase identity did not return a valid UID.")

    if uid_clean and resolved_uid != uid_clean:
        raise ValidationErrorException("Firebase UID mismatch during server-side verification.")

    if getattr(fb_user, "disabled", False):
        raise UnauthorizedException("Target Firebase account is disabled.")

    fb_email = (getattr(fb_user, "email", None) or "").strip().lower()
    if not fb_email or fb_email != email_clean:
        raise ValidationErrorException(
            "Verified Firebase identity email does not match the target workspace user email."
        )

    email_verified = bool(getattr(fb_user, "email_verified", False))
    if settings.FIREBASE_REQUIRE_VERIFIED_EMAIL and not email_verified:
        raise EmailNotVerifiedException(
            "Target Firebase account email is not verified. Verification is required before linking."
        )

    return {
        "uid": resolved_uid,
        "email": fb_email,
        "email_verified": email_verified,
    }


def revoke_firebase_user_sessions(firebase_uid: str) -> bool:
    """
    Revokes all refresh tokens and sessions for a user via Firebase Admin SDK.
    Fails safely if credentials are not configured or token revocation cannot be reached.
    """
    uid_clean = (firebase_uid or "").strip()
    if not uid_clean:
        return False

    try:
        app = get_firebase_app()
        firebase_auth.revoke_refresh_tokens(uid_clean, app=app)
        return True
    except Exception as exc:
        logger.warning("Could not revoke Firebase refresh tokens for uid=%s: %s", uid_clean, exc)
        return False

