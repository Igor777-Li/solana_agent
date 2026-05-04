from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from app.providers.ollama import OllamaConfig


@dataclass(slots=True)
class Settings:
    project_root: Path = Path(__file__).resolve().parent.parent
    ollama_base_url: str = field(
        default_factory=lambda: os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    )
    ollama_model: str = field(
        default_factory=lambda: os.getenv("OLLAMA_MODEL", "gemma3:4b")
    )
    ollama_timeout_seconds: float = field(
        default_factory=lambda: float(os.getenv("OLLAMA_TIMEOUT_SECONDS", "60"))
    )
    cors_origin: str = field(
        default_factory=lambda: os.getenv("FRONTEND_ORIGIN", "http://127.0.0.1:3000")
    )
    tavily_api_key: str = field(default_factory=lambda: os.getenv("TAVILY_API_KEY", ""))
    tavily_max_results: int = field(
        default_factory=lambda: int(os.getenv("TAVILY_MAX_RESULTS", "5"))
    )

    def ollama_config(self) -> OllamaConfig:
        return OllamaConfig(
            base_url=self.ollama_base_url.rstrip("/"),
            model=self.ollama_model,
            timeout_seconds=self.ollama_timeout_seconds,
        )

    @property
    def docs_root(self) -> Path:
        return self.project_root / "data" / "solana-docs"

    @property
    def docs_raw_dir(self) -> Path:
        return self.docs_root / "raw"

    @property
    def docs_processed_dir(self) -> Path:
        return self.docs_root / "processed"

    @property
    def docs_db_path(self) -> Path:
        return self.docs_root / "solana_docs.db"

    @property
    def checkpoints_root(self) -> Path:
        return self.project_root / "data" / "checkpoints"

    @property
    def langgraph_checkpoints_path(self) -> Path:
        return self.checkpoints_root / "langgraph_memory.db"
