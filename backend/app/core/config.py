"""Environment-driven settings. Secrets are read here and never leave the backend."""

from functools import lru_cache
from pathlib import Path
from typing import Literal, TypeGuard, get_args

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ProviderName = Literal["gemini", "openai"]


def is_provider_name(value: str) -> TypeGuard[ProviderName]:
    return value in get_args(ProviderName)


AppEnv = Literal["development", "test", "production"]

MAX_REQUEST_CHARS = 3000
MAX_REPLIES = 5
MAX_FINDINGS = 200


_BACKEND_DIR = Path(__file__).resolve().parents[2]
# backend/.env wins over a repository-root .env; real environment variables win over both.
_ENV_FILES = (_BACKEND_DIR.parent / ".env", _BACKEND_DIR / ".env")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_ENV_FILES, env_file_encoding="utf-8", extra="ignore"
    )

    app_env: AppEnv = "development"
    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-3.5-flash-lite"
    openai_api_key: SecretStr | None = None
    openai_model: str = "gpt-6.2-sol"
    default_llm_provider: ProviderName = "gemini"

    llm_timeout_seconds: float = Field(default=20.0, gt=0, le=120)
    llm_max_retries: int = Field(default=1, ge=0, le=1)
    llm_max_output_tokens: int = Field(default=4000, ge=256, le=16000)
    llm_max_concurrency: int = Field(default=4, ge=1, le=32)

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    rate_limit_per_minute: int = Field(default=10, ge=1)
    rate_limit_per_day: int = Field(default=100, ge=1)
    # Deployment-wide cap on live analyse/compare requests per rolling 24 h (all IPs together).
    live_requests_per_day: int = Field(default=300, ge=1)
    trusted_proxy_hops: int = Field(default=0, ge=0, le=5)
    max_body_bytes: int = Field(default=262_144, ge=4096)
    # HMAC key for finding provenance. Unset → random per-process key (development only).
    workspace_signing_secret: SecretStr | None = None

    # Collaboration persistence. Unset → collaboration is disabled (no silent ephemeral store).
    database_url: SecretStr | None = None
    workspace_retention_days: int = Field(default=30, ge=1, le=365)
    invite_default_days: int = Field(default=7, ge=1, le=30)
    invite_max_days: int = Field(default=30, ge=1, le=90)
    retention_interval_minutes: int = Field(default=60, ge=0)  # 0 disables the in-app job
    collab_rate_per_minute: int = Field(default=60, ge=1)
    collab_rate_per_day: int = Field(default=2000, ge=1)
    # Recalculate / apply / version diff: no AI cost, but each re-derives a full workspace.
    compute_rate_per_minute: int = Field(default=120, ge=1)
    compute_rate_per_day: int = Field(default=5000, ge=1)

    @field_validator("workspace_signing_secret")
    @classmethod
    def _strong_secret(cls, value: SecretStr | None) -> SecretStr | None:
        secret = value.get_secret_value().strip() if value else ""
        if secret and len(secret) < 32:
            raise ValueError("WORKSPACE_SIGNING_SECRET must be at least 32 characters.")
        return SecretStr(secret) if secret else None

    def require_production_secrets(self) -> None:
        """Fail fast instead of silently using a per-process signing key in production."""
        if self.app_env == "production" and not self.signing_secret():
            raise RuntimeError(
                "APP_ENV=production requires WORKSPACE_SIGNING_SECRET (at least 32 characters)."
            )

    def production_warnings(self) -> list[str]:
        """Settings that are allowed but probably wrong in production (logged at startup)."""
        if self.app_env == "production" and self.trusted_proxy_hops == 0:
            return [
                "TRUSTED_PROXY_HOPS=0 in production: behind a proxy every visitor may share one "
                "rate-limit allowance. Set TRUSTED_PROXY_HOPS=1 on Render."
            ]
        return []

    def database_dsn(self) -> str | None:
        """SQLAlchemy URL; Render/Heroku-style postgres:// URLs use the psycopg 3 driver."""
        raw = self.database_url.get_secret_value().strip() if self.database_url else ""
        if not raw:
            return None
        for prefix in ("postgres://", "postgresql://"):
            if raw.startswith(prefix):
                return "postgresql+psycopg://" + raw[len(prefix) :]
        return raw

    def signing_secret(self) -> str | None:
        secret = self.workspace_signing_secret
        return secret.get_secret_value() if secret else None

    @property
    def cors_origin_list(self) -> list[str]:
        origins = (o.strip().rstrip("/") for o in self.cors_origins.split(","))
        return [o for o in origins if o and o != "*"]

    def key_for(self, provider: ProviderName) -> str | None:
        secret = self.gemini_api_key if provider == "gemini" else self.openai_api_key
        value = secret.get_secret_value().strip() if secret else ""
        return value or None

    def model_for(self, provider: ProviderName) -> str:
        return self.gemini_model if provider == "gemini" else self.openai_model

    def configured_providers(self) -> list[ProviderName]:
        names: list[ProviderName] = ["gemini", "openai"]
        return [p for p in names if self.key_for(p)]

    def resolved_default(self) -> ProviderName | None:
        configured = self.configured_providers()
        if self.default_llm_provider in configured:
            return self.default_llm_provider
        return configured[0] if configured else None


@lru_cache
def get_settings() -> Settings:
    return Settings()
