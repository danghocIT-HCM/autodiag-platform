from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_ENV_PATH = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    PROJECT_NAME: str = "AutoDiag Diagnostic Platform"
    API_V1_PREFIX: str = "/api/v1"

    DATABASE_URL: str = (
        "postgresql+asyncpg://autodiag_user:autodiag_pass@localhost:5432/autodiag"
    )

    DIAG_MODE: str = "SIMULATOR"  # SIMULATOR | ELM327 | HIL_ESP32
    ELM327_PORT: str = "socket://host.docker.internal:35000"
    ELM327_BAUDRATE: int = 38400

    # Gemini AI (ưu tiên chính)
    GEMINI_API_KEY: str = "AIzaSyC4GEgwXkDbZJjjbtMnWsxNZbU0aTH-tM0"
    GEMINI_MODEL: str = "gemini-2.5-flash"

    # OpenAI-compatible (dự phòng tùy chọn)
    LLM_API_KEY: str = ""
    LLM_BASE_URL: str = "https://api.openai.com/v1"
    LLM_MODEL: str = "gpt-4o-mini"

    BACKEND_CORS_ORIGINS: str = "http://localhost:5173"

    model_config = SettingsConfigDict(
        env_file=str(ROOT_ENV_PATH) if ROOT_ENV_PATH.exists() else ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [
            origin.strip()
            for origin in self.BACKEND_CORS_ORIGINS.split(",")
            if origin.strip()
        ]


settings = Settings()