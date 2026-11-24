import base64
import hashlib
from typing import Optional
from cryptography.fernet import Fernet
from app.core.config import settings


def _get_fernet_key() -> bytes:
    """
    Derives a valid 32-byte urlsafe base64-encoded Fernet key.
    Uses settings.ENCRYPTION_KEY if valid, otherwise derives deterministically
    from settings.APP_SECRET_KEY.
    """
    if hasattr(settings, "ENCRYPTION_KEY") and settings.ENCRYPTION_KEY:
        key_str = settings.ENCRYPTION_KEY.strip()
        try:
            # Check if already a valid Fernet key
            decoded = base64.urlsafe_b64decode(key_str.encode("utf-8"))
            if len(decoded) == 32:
                return key_str.encode("utf-8")
        except Exception:
            pass
        # Derive 32-byte key via SHA256
        digest = hashlib.sha256(key_str.encode("utf-8")).digest()
        return base64.urlsafe_b64encode(digest)

    # Fallback to deriving from APP_SECRET_KEY
    digest = hashlib.sha256(settings.APP_SECRET_KEY.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


def encrypt_token(plain_token: Optional[str]) -> Optional[str]:
    """Encrypts sensitive OAuth tokens before storing in database."""
    if not plain_token:
        return None
    key = _get_fernet_key()
    fernet = Fernet(key)
    return fernet.encrypt(plain_token.encode("utf-8")).decode("utf-8")


def decrypt_token(cipher_text: Optional[str]) -> Optional[str]:
    """Decrypts encrypted OAuth token for API usage. Returns None if invalid or empty."""
    if not cipher_text:
        return None
    try:
        key = _get_fernet_key()
        fernet = Fernet(key)
        return fernet.decrypt(cipher_text.encode("utf-8")).decode("utf-8")
    except Exception:
        return None
