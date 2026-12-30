from urllib.parse import urlparse, parse_qs

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    supabase_jwks_url: str
    supabase_issuer: str
    supabase_audience: str = "authenticated"
    cors_origins: str
    environment: str = "production"

    @field_validator("database_url")
    @classmethod
    def require_tls_database_url(cls, value: str) -> str:
        parsed = urlparse(value)
        sslmode = parse_qs(parsed.query).get("sslmode", [""])[0]
        if parsed.scheme not in {"postgres", "postgresql"} or not parsed.hostname:
            raise ValueError("DATABASE_URL must be a valid PostgreSQL URL")
        if sslmode not in {"require", "verify-ca", "verify-full"}:
            raise ValueError("DATABASE_URL must require TLS using sslmode=require or stronger")
        return value

    @field_validator("supabase_jwks_url", "supabase_issuer")
    @classmethod
    def require_https_supabase_urls(cls, value: str) -> str:
        if urlparse(value).scheme != "https":
            raise ValueError("Supabase authentication URLs must use HTTPS")
        return value

    @field_validator("cors_origins")
    @classmethod
    def validate_cors_origins(cls, value: str) -> str:
        origins = [item.strip() for item in value.split(",") if item.strip()]
        if not origins or "*" in origins:
            raise ValueError("CORS_ORIGINS must contain explicit trusted origins; wildcard is forbidden")
        if any(urlparse(origin).scheme != "https" and urlparse(origin).hostname not in {"localhost", "127.0.0.1"} for origin in origins):
            raise ValueError("Production CORS origins must use HTTPS")
        return ",".join(origins)


settings = Settings()
