"""Configuration settings loaded from environment variables."""

import logging
import os
import secrets
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

# Variables already set in the real environment win over the file.
load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)

logger = logging.getLogger(__name__)

DEFAULT_DATABASE_URL = "sqlite:///./test.db"
DEFAULT_ALLOWED_ORIGINS = "http://localhost:3000,http://localhost:5173"
MIN_SECRET_KEY_LENGTH = 32
# Values that have been published in this repository, so anyone can forge tokens with them.
PLACEHOLDER_SECRET_KEYS = {
    "change_me_in_production",
    "your_super_secret_key_change_in_production",
    "your_super_secret_key_change_in_production_12345",
    "replace-with-a-random-string-of-at-least-32-characters",
    "test-only-secret-key-not-used-anywhere-else",
    "custody-experiment-secret-key-not-used-anywhere-else",
}
# a random key of 32 characters has far more different ones; "kkkk..." does not
MIN_DISTINCT_CHARACTERS = 8
MAX_BODY_BYTES = 1_000_000  # the largest real request is a few hundred kilobytes


def _publicly_known(key: str) -> bool:
    """A placeholder, also with another case, spaces or an ending added."""
    folded = key.strip().casefold()
    return folded.startswith(tuple(p.casefold() for p in PLACEHOLDER_SECRET_KEYS))


def _repeated(key: str) -> bool:
    """One unit written over and over, the last time possibly cut short."""
    return any(key[period:] == key[:-period] for period in range(1, len(key) // 2 + 1))


class Settings:
    """Application settings, read from the environment when constructed."""

    def __init__(self) -> None:
        # App
        self.app_name: str = os.getenv("APP_NAME", "Healthcare Handoff Backend")
        self.app_version: str = os.getenv("APP_VERSION", "0.1.0")
        self.debug: bool = os.getenv("DEBUG", "False").lower() == "true"
        self.log_level: str = os.getenv("LOG_LEVEL", "INFO")

        # Database
        self.database_url: str = os.getenv("DATABASE_URL") or DEFAULT_DATABASE_URL

        # Redis
        self.redis_url: Optional[str] = os.getenv("REDIS_URL", "redis://localhost:6379")

        # JWT & Security
        self.secret_key: str = self._load_secret_key()
        self.jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
        self.jwt_expiry_hours: int = int(os.getenv("JWT_EXPIRY_HOURS", "1"))
        # bcrypt cost factor; 4 is the lowest the library accepts
        self.bcrypt_rounds: int = max(4, int(os.getenv("BCRYPT_ROUNDS", "12")))

        # Features
        self.notification_service_enabled: bool = (
            os.getenv("NOTIFICATION_SERVICE_ENABLED", "False").lower() == "true"
        )

        # Abuse limits, counted per process
        self.login_max_failures: int = int(os.getenv("LOGIN_MAX_FAILURES", "10"))
        self.login_max_failures_per_address: int = int(
            os.getenv("LOGIN_MAX_FAILURES_PER_ADDRESS", "50"))
        self.login_window_seconds: int = int(os.getenv("LOGIN_WINDOW_SECONDS", "300"))
        self.signup_max_per_hour: int = int(os.getenv("SIGNUP_MAX_PER_HOUR", "20"))
        self.max_body_bytes: int = int(os.getenv("MAX_BODY_BYTES", str(MAX_BODY_BYTES)))
        # development only: DEBUG, or a SQLite file
        self.docs_enabled: bool = self.debug or self.database_url.startswith("sqlite")

        # CORS
        origins = os.getenv("ALLOWED_ORIGINS", DEFAULT_ALLOWED_ORIGINS)
        self.allowed_origins: list[str] = [o.strip() for o in origins.split(",") if o.strip()]

    def _load_secret_key(self) -> str:
        """Return SECRET_KEY, never a missing, short or publicly known one."""
        key = os.getenv("SECRET_KEY", "")
        if (len(key.strip()) >= MIN_SECRET_KEY_LENGTH and not _publicly_known(key)
                and len(set(key)) >= MIN_DISTINCT_CHARACTERS and not _repeated(key.strip())):
            return key

        problem = (
            f"SECRET_KEY is missing, shorter than {MIN_SECRET_KEY_LENGTH} characters, "
            "a known placeholder or one repeated pattern"
        )
        if not (self.debug or self.database_url == DEFAULT_DATABASE_URL):
            raise RuntimeError(f"{problem}. Set a random value before starting.")

        logger.warning(
            "%s. Using a random key for this process: tokens stop working on restart.", problem
        )
        return secrets.token_urlsafe(48)


settings = Settings()
