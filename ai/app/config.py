"""Application configuration loaded from environment variables."""

import os

from dotenv import load_dotenv

load_dotenv(override=True)


def get_gemini_api_key() -> str:
    """Return the Gemini API key from the environment (never log or expose this)."""
    return os.getenv("GEMINI_API_KEY", "").strip()


def get_gemini_model() -> str:
    """Return the configured Gemini model name."""
    return os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"


def get_default_ai_mode() -> str:
    """Return the default AI operating mode ('rules', 'gemini', or 'auto')."""
    return os.getenv("DEFAULT_AI_MODE", "auto").strip().lower() or "auto"
