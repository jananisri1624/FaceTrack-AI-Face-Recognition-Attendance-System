"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable overrides."""

    APP_NAME: str = "FaceTrack AI"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api"

    SECRET_KEY: str = "dev-secret-key-change-in-production-facetrack-ai-2026"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    BIOMETRIC_ENCRYPTION_KEY: str = "ZmFjZXRyYWNrLWFpLWJpb21ldHJpYy1rZXktMzJieXQ="

    DATABASE_URL: str = "sqlite:///./facetrack.db"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    RECOGNITION_THRESHOLD: float = 0.58
    LOW_CONFIDENCE_MARGIN: float = 0.08
    FACE_MODEL_NAME: str = "Facenet512"
    LIVENESS_ENABLED: bool = True

    BIOMETRIC_RETENTION_DAYS: int = 365
    CONSENT_TEXT_VERSION: str = "v1.0-DPDP-2023"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
