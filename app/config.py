"""Configuration settings loaded from environment variables."""

import os
from typing import Optional


class Settings:
    """Application settings, read from the environment when constructed."""

    def __init__(self) -> None:
        # App
        self.app_name: str = os.getenv("APP_NAME", "Healthcare Handoff Backend")
        self.app_version: str = os.getenv("APP_VERSION", "0.1.0")
        self.debug: bool = os.getenv("DEBUG", "False").lower() == "true"
        self.log_level: str = os.getenv("LOG_LEVEL", "INFO")

        # Database
        self.database_url: str = os.getenv("DATABASE_URL", "sqlite:///./test.db")

        # Redis
        self.redis_url: Optional[str] = os.getenv("REDIS_URL", "redis://localhost:6379")

        # JWT & Security
        self.secret_key: str = os.getenv("SECRET_KEY", "change_me_in_production")
        self.jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
        self.jwt_expiry_hours: int = int(os.getenv("JWT_EXPIRY_HOURS", "1"))
        # bcrypt cost factor; 4 is the lowest the library accepts
        self.bcrypt_rounds: int = max(4, int(os.getenv("BCRYPT_ROUNDS", "12")))

        # Features
        self.enable_background_jobs: bool = os.getenv("ENABLE_BACKGROUND_JOBS", "False").lower() == "true"
        self.notification_service_enabled: bool = (
            os.getenv("NOTIFICATION_SERVICE_ENABLED", "False").lower() == "true"
        )

        # CORS (hardcoded)
        self.allowed_origins: list = ["http://localhost:3000", "http://localhost:8080"]


settings = Settings()
