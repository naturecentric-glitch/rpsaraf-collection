"""Application configuration."""

from pathlib import Path
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Paths
    WORKSPACE_DIR: Path = Path(__file__).resolve().parent.parent.parent
    PDF_DIR: Path = WORKSPACE_DIR / "pdfs"
    EXTRACTED_DIR: Path = WORKSPACE_DIR / "extracted"
    INDEX_DIR: Path = WORKSPACE_DIR / "index"
    AUDIO_DIR: Path = WORKSPACE_DIR / "audio"
    TRANSLATIONS_DIR: Path = WORKSPACE_DIR / "translations"
    DATA_DIR: Path = WORKSPACE_DIR / "data"

    # API Keys
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None

    # Database
    DATABASE_URL: str = "sqlite:///./data/saraf.db"

    # Vector Store
    CHROMADB_PATH: str = "./data/chromadb"

    # Search
    MEILISEARCH_URL: str = "http://localhost:7700"
    MEILISEARCH_KEY: Optional[str] = None

    # TTS Settings
    TTS_ENGINE: str = "edge"  # "openai" or "edge"
    TTS_VOICE: str = "en-US-GuyNeural"

    # Translation
    TRANSLATION_ENGINE: str = "openai"  # "openai" or "google"
    DEFAULT_LLM_MODEL: str = "gpt-4o"

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    # Redis (for caching and task queue)
    REDIS_URL: str = "redis://localhost:6379"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
