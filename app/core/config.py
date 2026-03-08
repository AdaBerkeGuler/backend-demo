from __future__ import annotations

from typing import List
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "Attendify"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    SECRET_KEY: str = "dev-secret-key-change-in-production-min-32-chars"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24

    DATABASE_URL: str = "postgresql://attendify:attendify@localhost:5432/attendify"

    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
    ]

    QR_TOKEN_EXPIRE_MINUTES: int = 15
    QR_RENEWAL_INTERVAL_SECONDS: int = 60

    ML_SERVICE_URL: str = "http://localhost:8001"
    FACE_SIMILARITY_THRESHOLD: float = 0.60

    UPLOAD_DIR: str = "uploads"
    MAX_FACE_PHOTOS: int = 10
    MIN_FACE_PHOTOS: int = 3

    model_config = {"env_file": ".env", "case_sensitive": True}


settings = Settings()
