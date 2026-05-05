"""
IoTGuard Backend — core/config.py
===================================
Centralised application settings loaded from environment variables (or a
.env file via python-dotenv).

Using Pydantic's BaseSettings means every field can be overridden at runtime
by setting the corresponding environment variable, making the app
12-factor-app compliant.

Usage:
    from core.config import settings
    print(settings.DATABASE_URL)
"""

from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application-wide settings.  All values have sensible defaults for local
    development.  Override via environment variables or a `.env` file.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Server ────────────────────────────────────────────────────────────────
    HOST: str = Field(default="0.0.0.0", description="Uvicorn bind host")
    PORT: int = Field(default=8000, description="Uvicorn bind port")
    DEBUG: bool = Field(default=False, description="Enable debug logging / SQL echo")

    # ── CORS ──────────────────────────────────────────────────────────────────
    CORS_ORIGINS: list[str] = Field(
        default=["http://localhost:3000", "http://localhost:5173"],
        description="Allowed CORS origins (React / Vite dev servers)",
    )

    # ── Database ──────────────────────────────────────────────────────────────
    DATABASE_URL: str = Field(
        default="sqlite+aiosqlite:///../data/iotguard.db",
        description="SQLAlchemy async database URL",
    )

    # ── Ollama ────────────────────────────────────────────────────────────────
    OLLAMA_BASE_URL: str = Field(
        default="http://localhost:11434",
        description="Base URL for the local Ollama server",
    )

    #: Red-team (Attacker) model — code-aware, better CVE/exploit reasoning
    LLM_ATTACKER_MODEL: str = Field(
        default="qwen2.5-coder:7b-instruct-q4_0",
        description="Ollama model tag for the Attacker agent",
    )

    #: Blue-team (Defender) model — smaller/faster, sufficient for mitigation prose
    LLM_DEFENDER_MODEL: str = Field(
        default="qwen2.5:3b",
        description="Ollama model tag for the Defender agent",
    )

    # ── ML ────────────────────────────────────────────────────────────────────
    ML_MODEL_PATH: str = Field(
        default="./ml_models/isolation_forest.joblib",
        description="File path where the trained Isolation Forest is serialised",
    )

    #: Isolation Forest contamination parameter.
    #: Fraction of samples expected to be anomalous (0.05 = 5 %).
    ML_CONTAMINATION: float = Field(
        default=0.05,
        ge=0.01,
        le=0.5,
        description="Expected proportion of anomalies in training data",
    )

    # ── Scanner ───────────────────────────────────────────────────────────────
    SCANNER_TIMEOUT: int = Field(
        default=2,
        description="Default per-host scan timeout in seconds",
    )

    # ── Tools ─────────────────────────────────────────────────────────────────
    NMAP_DIR: str = Field(
        default="../tools/nmap",
        description="Directory containing the Nmap binary and data files",
    )


# Single shared instance — import this everywhere
settings = Settings()
