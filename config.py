"""
utils/config.py
---------------
Central configuration module for CodeMind AI.

This module:
1. Loads environment variables from the local `.env` file (if present).
2. Defines project folder paths in one place so modules stay clean.
3. Defines upload safety limits and supported C/C++ file extensions.
4. Provides helper functions to check whether an LLM API key is configured
   WITHOUT ever exposing the raw API key to the Streamlit UI.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Base directory of the CodeMind AI project (parent of utils/)
BASE_DIR = Path(__file__).resolve().parent.parent

# Load secrets from .env (if the user created one). Existing env vars take precedence.
load_dotenv(dotenv_path=BASE_DIR / ".env", override=False)

# Data directories (created automatically when needed)
DATA_DIR = BASE_DIR / "data"
UPLOADED_PROJECTS_DIR = DATA_DIR / "uploaded_projects"
CHROMA_DB_DIR = DATA_DIR / "chroma_db"
SAMPLE_PROJECT_DIR = BASE_DIR / "sample_project"
SAMPLE_PROJECT_ZIP = BASE_DIR / "sample_project.zip"

# Ensure runtime directories exist
UPLOADED_PROJECTS_DIR.mkdir(parents=True, exist_ok=True)
CHROMA_DB_DIR.mkdir(parents=True, exist_ok=True)

# Supported C / C++ source and header file extensions
SUPPORTED_EXTENSIONS = {".c", ".cpp", ".cc", ".cxx", ".h", ".hpp", ".hh", ".hxx"}
PRIMARY_EXTENSIONS = {".c", ".cpp", ".h", ".hpp"}

# Directories to ignore when scanning an uploaded repository
IGNORED_DIRS = {
    "build",
    "dist",
    "node_modules",
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".vscode",
    ".idea",
    "cmake-build-debug",
    "cmake-build-release",
    "bin",
    "obj",
    "out",
    "target",
    "__MACOSX",
}

# Security limits for uploaded ZIP archives
MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "25"))
MAX_EXTRACTED_SIZE_MB = int(os.getenv("MAX_EXTRACTED_SIZE_MB", "100"))
MAX_FILES_COUNT = int(os.getenv("MAX_FILES_COUNT", "500"))
MAX_SINGLE_FILE_BYTES = 2 * 1024 * 1024  # 2 MB max per individual source file

# Local embedding model name (runs offline after first download)
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")


@dataclass(frozen=True)
class LLMConfig:
    """Read-only snapshot of LLM settings loaded from environment variables."""

    provider: str
    model: str
    base_url: str
    has_api_key: bool
    api_key_placeholder: bool

    def is_ready(self) -> bool:
        """Return True if the provider can be called right now."""
        if self.provider == "ollama":
            # Ollama runs locally and does not require an API key.
            return True
        return self.has_api_key and not self.api_key_placeholder


def get_llm_config() -> LLMConfig:
    """
    Build the current LLM configuration status without returning the secret key.
    Safe to pass to the Streamlit frontend.
    """
    provider = os.getenv("LLM_PROVIDER", "gemini").strip().lower()
    raw_key = os.getenv("LLM_API_KEY", "").strip()

    default_models = {
        "gemini": "gemini-2.0-flash",
        "groq": "llama-3.3-70b-versatile",
        "openai": "gpt-4o-mini",
        "ollama": "llama3.2",
        "custom": "gpt-4o-mini",
    }
    default_urls = {
        "gemini": "https://generativelanguage.googleapis.com/v1beta",
        "groq": "https://api.groq.com/openai/v1",
        "openai": "https://api.openai.com/v1",
        "ollama": "http://localhost:11434/v1",
        "custom": "",
    }

    model = os.getenv("LLM_MODEL", "").strip() or default_models.get(provider, "gemini-2.0-flash")
    base_url = os.getenv("LLM_BASE_URL", "").strip() or default_urls.get(provider, "")

    has_api_key = bool(raw_key)
    api_key_placeholder = raw_key.lower() in {
        "your_api_key_here",
        "replace_me",
        "changeme",
        "xxx",
    }

    return LLMConfig(
        provider=provider,
        model=model,
        base_url=base_url,
        has_api_key=has_api_key,
        api_key_placeholder=api_key_placeholder,
    )


def get_llm_api_key() -> str:
    """
    Return the raw LLM API key for backend HTTP requests ONLY.
    Never call this from UI display code.
    """
    return os.getenv("LLM_API_KEY", "").strip()
