from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    chat_model: str = "qwen3:4b-instruct-2507-q4_K_M"
    embedding_model: str = "qwen3-embedding:0.6b"
    embedding_dimensions: int = 1024
    database_url: str
    max_distance: float = 0.25

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env", case_sensitive=False, extra="ignore"
    )


settings = Settings()
