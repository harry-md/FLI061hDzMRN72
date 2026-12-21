import os
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
env_file = ROOT / ".env"
sources = (os.environ, dotenv_values(env_file))


def get_articles_dir() -> Path:
    for source in sources:
        if value := (source.get("ARTICLES_DIR") or "").strip():
            return Path(value)
    return ROOT / "articles"


def get_api_key() -> str:
    for source in sources:
        for name in ("GEMINI_API_KEY", "API_KEY"):
            if value := (source.get(name) or "").strip():
                return value
    raise ValueError("Set GEMINI_API_KEY or API_KEY in the environment or in .env file")


def get_store_name() -> str:
    for source in sources:
        if value := (source.get("FILE_SEARCH_STORE_NAME") or "").strip():
            return value
    raise ValueError("Set FILE_SEARCH_STORE_NAME in the environment or in .env file")
