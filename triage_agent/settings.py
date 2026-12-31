from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    model_provider: str = "mock"
    max_candidates: int = 5

    nebius_api_key: str = ""
    nebius_model: str = ""
    nebius_base_url: str = "https://api.tokenfactory.nebius.com/v1/"

    cloud_api_key: str = ""
    cloud_model: str = "openrouter/free"
    cloud_base_url: str = "https://openrouter.ai/api/v1/"

    tavily_api_key: str = ""
    github_token: str = ""

    local_model: str = "qwen2.5:3b"
    local_base_url: str = "http://127.0.0.1:11434/v1/"


@lru_cache
def get_settings() -> Settings:
    return Settings()
