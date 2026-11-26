import os
from typing import Any, List, Union
from pydantic import AnyHttpUrl, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "CWS SMART ARCHIVE API"
    APP_ENV: str = "development"
    APP_SECRET_KEY: str = "cws-dev-secret-key-change-in-production-long-random-string"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api"

    # Database
    DATABASE_URL: str = "sqlite:///./cws_archive.db"

    # Google Drive & OAuth
    GOOGLE_DRIVE_API_KEY: str = ""
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/api/auth/google/callback"
    GOOGLE_DRIVE_REDIRECT_URI: str = "http://localhost:8000/api/drive/callback"
    GOOGLE_DRIVE_SCOPES: str = "https://www.googleapis.com/auth/drive.readonly https://www.googleapis.com/auth/userinfo.email https://www.googleapis.com/auth/userinfo.profile"
    ENCRYPTION_KEY: str = ""

    # Google Cloud Vision & AI
    GOOGLE_CLOUD_PROJECT: str = ""
    GOOGLE_APPLICATION_CREDENTIALS: str = ""
    GOOGLE_CLOUD_VISION_API_KEY: str = ""
    CLOUD_VISION_ENABLED: bool = True
    CLOUD_VISION_ENABLE_LABELS: bool = True
    CLOUD_VISION_ENABLE_OBJECTS: bool = True
    CLOUD_VISION_ENABLE_PROPERTIES: bool = False
    CLOUD_VISION_ENABLE_OCR: bool = False
    CLOUD_VISION_MONTHLY_REQUEST_LIMIT: int = 900
    CLOUD_VISION_TIMEOUT_SECONDS: float = 20.0
    CLOUD_VISION_MAX_RETRIES: int = 2
    CLOUD_VISION_RETRY_BACKOFF_SECONDS: float = 1.0
    AI_PROVIDER: str = "mock"  # "mock" (explicit dev/test only), "gemini", "vision", or "cloud_vision"
    GEMINI_API_KEY: str = ""
    AI_MODEL: str = "gemini-2.5-flash"
    AI_TIMEOUT_SECONDS: float = 30.0
    AI_MAX_RETRIES: int = 2
    AI_RETRY_BACKOFF_SECONDS: float = 1.0

    # Firebase Authentication (Admin SDK)
    FIREBASE_PROJECT_ID: str = ""
    FIREBASE_SERVICE_ACCOUNT_PATH: str = ""
    FIREBASE_CLIENT_EMAIL: str = ""
    FIREBASE_PRIVATE_KEY: str = ""
    FIREBASE_REQUIRE_VERIFIED_EMAIL: bool = True
    FIREBASE_CHECK_REVOKED: bool = True
    ADMIN_EMAIL: str = "debajyoti0607@gmail.com"
    ADMIN_FIREBASE_UID: str = "fwzhO39KjYPNengdcTiCi3R2z1J3"

    # CORS
    FRONTEND_URL: str = "http://localhost:3000"
    CORS_ORIGINS: Union[List[str], str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        origins: List[str] = []
        if isinstance(v, str):
            if v.startswith("[") and v.endswith("]"):
                import json
                try:
                    origins = json.loads(v)
                except Exception:
                    origins = [i.strip() for i in v.split(",") if i.strip()]
            else:
                origins = [i.strip() for i in v.split(",") if i.strip()]
        elif isinstance(v, list):
            origins = list(v)
        return origins

    def model_post_init(self, __context: Any) -> None:
        super().model_post_init(__context)
        if self.FRONTEND_URL and isinstance(self.CORS_ORIGINS, list):
            clean_frontend = self.FRONTEND_URL.strip().rstrip("/")
            if clean_frontend and clean_frontend not in self.CORS_ORIGINS:
                self.CORS_ORIGINS.append(clean_frontend)

    SEED_INITIAL_DATA: bool = True

    model_config = SettingsConfigDict(
        env_file=os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
