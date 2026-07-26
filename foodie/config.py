"""Shared model and API client configuration."""

from __future__ import annotations

import os
from pathlib import Path
from functools import lru_cache

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from openai import OpenAI

PROJECT_ROOT = Path(__file__).resolve().parents[1]
VAR_DIR = PROJECT_ROOT / "var"
VAR_DIR.mkdir(exist_ok=True)

DATABASE_PATH = VAR_DIR / "foodie.db"
CHROMA_PERSIST_DIR = VAR_DIR / "chroma"
CHECKPOINT_DB_PATH = VAR_DIR / "checkpoints.db"

load_dotenv(PROJECT_ROOT / ".env")
load_dotenv()

DEFAULT_MODEL = "gpt-4o"
DEFAULT_EMBEDDING_MODEL = "text-embedding-3-small"


def require_openai_api_key() -> str:
    """Return the configured OpenAI API key or raise a helpful error."""

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is not set. Copy .env.example to .env and add your key."
        )
    return api_key


def has_openai_api_key() -> bool:
    """Return whether an OpenAI API key is available."""

    return bool(os.getenv("OPENAI_API_KEY"))


@lru_cache(maxsize=1)
def get_llm() -> ChatOpenAI:
    """Create the chat model used by all graph nodes."""

    require_openai_api_key()
    return ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", DEFAULT_MODEL),
        temperature=0.2,
    )


@lru_cache(maxsize=1)
def get_embeddings() -> OpenAIEmbeddings:
    """Create the embedding model used by the menu retriever."""

    require_openai_api_key()
    return OpenAIEmbeddings(
        model=os.getenv("OPENAI_EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL)
    )


@lru_cache(maxsize=1)
def get_openai_client() -> OpenAI:
    """Create the low-level OpenAI client for optional voice features."""

    require_openai_api_key()
    return OpenAI()
