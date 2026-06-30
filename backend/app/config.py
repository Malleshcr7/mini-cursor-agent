"""Application configuration via environment variables."""

from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    # ── OpenAI ──────────────────────────────────────────────
    openai_api_key: str = ""

    # ── LLM Config ──────────────────────────────────────────
    llm_provider: str = "ollama"  # openai or ollama
    llm_base_url: str = "http://217.18.55.106:11434/v1"
    llm_api_key: str = "ollama"
    default_model: str = "qwen3:32b"

    # ── Embedding Config ─────────────────────────────────────
    embedding_provider: str = "ollama"  # openai, ollama, or local
    embedding_base_url: str = "http://217.18.55.106:11434"
    embedding_api_key: str = "ollama"
    embedding_model: str = "nomic-embed-text:v1.5"

    # ── Paths ───────────────────────────────────────────────
    workspace_dir: str = "./workspace/projects"
    chroma_dir: str = "./chroma_db"
    database_url: str = "sqlite+aiosqlite:///./data/mini_cursor.db"

    # ── Sandbox ─────────────────────────────────────────────
    sandbox_image: str = "mini-agent-sandbox:latest"
    max_command_timeout_seconds: int = 30

    # ── Limits ──────────────────────────────────────────────
    max_file_size_kb: int = 500
    max_index_files: int = 1000

    # ── Model ───────────────────────────────────────────────
    default_model: str = "gpt-4o-mini"

    # ── Server ──────────────────────────────────────────────
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }

    @property
    def workspace_path(self) -> Path:
        """Resolved workspace directory path."""
        path = Path(self.workspace_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path.resolve()

    @property
    def chroma_path(self) -> Path:
        """Resolved Chroma DB directory path."""
        path = Path(self.chroma_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path.resolve()

    @property
    def database_path(self) -> Path:
        """Resolved database file path (extracted from URL)."""
        # sqlite+aiosqlite:///./data/mini_cursor.db → ./data/mini_cursor.db
        db_path = self.database_url.split("///")[-1]
        path = Path(db_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path.resolve()


# Singleton
settings = Settings()
