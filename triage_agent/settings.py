from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    model_provider: str = "mock"
    model_id: str = "Qwen/Qwen2.5-3B-Instruct"
    max_candidates: int = 5

    nebius_api_key: str = ""
    nebius_model: str = ""
    nebius_base_url: str = "https://api.tokenfactory.nebius.com/v1/"

    tavily_api_key: str = ""
    github_token: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
