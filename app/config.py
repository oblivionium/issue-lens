from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    nebius_api_key: str = ""
    nebius_model: str = ""
    nebius_base_url: str = "https://api.tokenfactory.nebius.com/v1/"
    tavily_api_key: str = ""
    cloud_api_key: str = ""
    cloud_base_url: str = "https://openrouter.ai/api/v1/"
    cloud_model: str = "openrouter/free"
    cloud_provider: str = "OpenRouter"
    local_model: str = "granite4:tiny-h"
    local_base_url: str = "http://127.0.0.1:11434/v1/"


@lru_cache
def get_settings() -> Settings:
    return Settings()
