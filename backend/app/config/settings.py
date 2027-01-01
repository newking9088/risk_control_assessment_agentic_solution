from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # App
    log_level: str = "INFO"

    # Database
    database_url: str = "postgresql://adminuser:adminuser_local_pw@localhost:5432/appdb"
    db_pool_min: int = 3
    db_pool_max: int = 10

    # Redis
    redis_url: str = "redis://:redis_local_pw@localhost:6379/0"

    # Auth
    auth_service_url: str = "http://localhost:3001"

    # CORS
    cors_allowed_origins: str = "http://localhost:3000,http://localhost:5173"

    # LLM
    openai_api_key: str = ""
    openai_api_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o"
    openai_temperature: float = 0.2

    # Industry the assessed organization operates in (e.g. "banking", "e-commerce",
    # "insurance"). Injected into LLM prompts so rationales use the right vocabulary.
    org_industry: str = "general"

    # The folder that keeps uploaded files
    local_blob_path: str = "./data/blobs"

    # Feature flags
    enable_metrics: bool = False
    enable_docs: bool = True
    # Tells the pages that the answers come from fixed rules. See demo/model.py.
    demo_mode: bool = False

    # Rate limiting
    rate_limit_default: str = "600/minute"
    rate_limit_llm: str = "20/minute"

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.cors_allowed_origins.split(",")]


@lru_cache
def get_settings() -> Settings:
    return Settings()
