"""Central configuration. Values come from environment variables or a local .env file."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Repository Fixer - Pipeline"
    environment: str = "development"

    database_url: str = "postgresql+psycopg://repofixer:repofixer@localhost:5432/repofixer"
    valkey_url: str = "valkey://localhost:6379/0"

    github_token: str = ""
    github_webhook_secret: str = ""

    # A run starts when THIS label is added to an issue. Leave it empty to start runs when an
    # issue is opened instead. Either way, one issue starts at most one run at a time.
    trigger_label: str = "repo-fixer"

    # Browser origins allowed to call the API (the frontend), separated by commas.
    cors_origins: str = "http://localhost:3000,http://localhost:5173"

    llm_api_key: str = ""

    # Where the worker clones repos. Empty = the system temp folder. In Docker Compose this
    # must be a folder mounted at the same path on the host, so the sandbox can mount it.
    work_dir: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
