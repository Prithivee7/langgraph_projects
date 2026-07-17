"""Central application configuration."""
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Validated settings loaded once from environment variables or .env."""

    gemini_api_key: str = Field(min_length=1)
    gemini_model: str = "gemini-2.5-flash"
    gemini_temperature: float = Field(default=0.2, ge=0, le=2)
    gemini_max_output_tokens: int = Field(default=8192, gt=0)
    notebook_output_dir: Path = Path("generated_notebooks")
    llm_timeout_seconds: int = Field(default=120, gt=0)
    max_parallel_generations: int = Field(default=5, gt=0, le=20)
    log_level: str = "INFO"

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False, extra="ignore")


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide immutable settings instance."""
    return Settings()  # type: ignore[call-arg]

