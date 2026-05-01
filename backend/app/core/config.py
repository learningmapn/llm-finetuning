from __future__ import annotations

from pathlib import Path
from typing import List, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Auth
    app_api_token: str = "change-me-please"

    # Database
    database_url: str = "sqlite:///./llmft.db"

    # Paths (resolved relative to backend/ at runtime)
    data_dir: str = "../data"
    outputs_dir: str = "../outputs"
    hf_home: str = "./hf_cache"

    # Logging
    log_level: str = "INFO"

    # Model
    default_base_model: str = "Qwen/Qwen2.5-1.5B-Instruct"
    huggingface_hub_token: str | None = None

    # Hardware
    torch_device: Literal["auto", "cuda", "mps", "cpu"] = "auto"
    enable_4bit: Literal["auto", "true", "false"] = "auto"

    # CORS
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Upload limits
    max_upload_mb: int = 200

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def data_dir_path(self) -> Path:
        return Path(self.data_dir).resolve()

    @property
    def outputs_dir_path(self) -> Path:
        return Path(self.outputs_dir).resolve()

    @property
    def hf_home_path(self) -> Path:
        return Path(self.hf_home).resolve()

    @field_validator("log_level")
    @classmethod
    def _normalize_level(cls, v: str) -> str:
        return v.upper()


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
        for d in (
            _settings.data_dir_path,
            _settings.outputs_dir_path,
            _settings.hf_home_path,
            _settings.outputs_dir_path / "checkpoints",
            _settings.outputs_dir_path / "adapters",
            _settings.outputs_dir_path / "logs",
            _settings.data_dir_path / "raw",
            _settings.data_dir_path / "processed",
        ):
            d.mkdir(parents=True, exist_ok=True)
    return _settings
