"""Runtime configuration from environment variables."""

from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="DATAFLOW_", env_file=".env", extra="ignore")

    database_url: str | None = None
    jwt_secret: SecretStr | None = None
    credential_encryption_key: SecretStr | None = None
    jwt_issuer: str = "dataflow"
    access_token_minutes: int = Field(default=15, ge=1, le=60)
    refresh_token_days: int = Field(default=30, ge=1, le=90)
    csv_root: str = "./data"
    postgres_hosts: str = ""
    log_level: str = "INFO"
    engineering_enabled: bool = False
    airflow_url: str | None = None
    airflow_user: str | None = None
    airflow_password: SecretStr | None = None
    clickhouse_url: str | None = None
    clickhouse_user: str | None = None
    clickhouse_password: SecretStr | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
