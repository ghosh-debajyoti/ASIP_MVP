from typing import Optional, Dict, Any
from urllib.parse import urlencode
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.security import create_access_token
from app.core.permissions import get_permissions_for_role
from app.models.user import User


class AuthService:
    @staticmethod
    def get_google_auth_url() -> str:
        if not settings.GOOGLE_CLIENT_ID:
            # If Google OAuth credentials are not yet configured, return local mock authorization URL
            return f"{settings.FRONTEND_URL}/settings?oauth=mock_ready"

        params = {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "redirect_uri": settings.GOOGLE_REDIRECT_URI,
            "response_type": "code",
            "scope": f"openid email profile {settings.GOOGLE_DRIVE_SCOPES}",
            "access_type": "offline",
            "prompt": "consent",
        }
        return f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"

    @staticmethod
    def authenticate_or_create_google_user(
        db: Session,
        google_id: str,
        email: str,
        full_name: str,
        profile_image: Optional[str] = None,
        role: str = "viewer",
    ) -> User:
        user = db.query(User).filter((User.google_user_id == google_id) | (User.email == email)).first()
        if not user:
            user = User(
                google_user_id=google_id,
                email=email,
                full_name=full_name,
                role=role,
                profile_image=profile_image,
                is_active=True,
            )
            db.add(user)
            db.commit()
            db.refresh(user)
        else:
            if not user.google_user_id:
                user.google_user_id = google_id
            if profile_image and not user.profile_image:
                user.profile_image = profile_image
            db.commit()
            db.refresh(user)
        return user

    @staticmethod
    def create_token_for_user(user: User) -> Dict[str, Any]:
        token_payload = {
            "sub": user.id,
            "email": user.email,
            "role": user.role,
            "name": user.full_name,
        }
        access_token = create_access_token(token_payload)
        permissions = get_permissions_for_role(user.role)
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": {
                "id": user.id,
                "name": user.full_name,
                "full_name": user.full_name,
                "email": user.email,
                "role": user.role,
                "title": user.title or "",
                "profile_image": user.profile_image,
                "avatarInitials": "".join([part[0] for part in user.full_name.split() if part][:2]).upper() or "CW",
                "is_active": user.is_active,
            },
            "permissions": permissions,
        }
