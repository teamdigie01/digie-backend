"""
Configuration settings for the Silent Shield application
"""

from typing import Optional, List
from pydantic import field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""

    # App settings
    APP_NAME: str
    APP_VERSION: str
    DEBUG: bool = False

    # Database
    DATABASE_URL: str
    DATABASE_TEST_URL: Optional[str] = None

    # JWT Settings
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    COOKIE_SECURE: bool = False
    COOKIE_HTTPONLY: bool = True
    COOKIE_SAMESITE: str = "lax"

    # Security
    BCRYPT_ROUNDS: int = 12
    MAX_LOGIN_ATTEMPTS: int = 5
    ACCOUNT_LOCKOUT_DURATION_MINUTES: int = 15
    ENCRYPTION_KEY: str

    # CORS
    ALLOWED_ORIGINS: List[str] = ["*"]
    ALLOWED_METHODS: List[str] = ["*"]
    ALLOWED_HEADERS: List[str] = ["*"]

    # Email
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_PASSWORD: Optional[str] = None
    SMTP_FROM_EMAIL: Optional[str] = None

    # super admin password
    SUPER_ADMIN_PASSWORD: str

    # Redis (for caching and rate limiting)
    REDIS_URL: Optional[str] = None

    # File storage
    UPLOAD_DIR: str = "uploads"
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB

    ENVIRONMENT: str = "development"

    @field_validator("JWT_SECRET_KEY")
    def validate_jwt_secret(cls, v):
        if not v or len(v) < 32:
            raise ValueError("JWT_SECRET_KEY must be at least 32 characters long")
        return v

    @field_validator("DATABASE_URL")
    def validate_database_url(cls, v):
        if not v:
            raise ValueError("DATABASE_URL is required")
        return v

    @field_validator("ENCRYPTION_KEY")
    def validate_encryption_key(cls, v):
        if not v:
            raise ValueError("ENCRYPTION_KEY is required")
        return v

    @field_validator("SUPER_ADMIN_PASSWORD")
    def validate_super_admin_password(cls, v):
        if not v:
            raise ValueError("SUPER_ADMIN_PASSWORD is required")
        return v

    class Config:
        env_file = ".env"
        case_sensitive = True
        env_file_encoding = "utf-8"


# Create a global settings instance
settings = Settings()
