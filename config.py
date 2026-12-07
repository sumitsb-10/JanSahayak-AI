"""
config.py — Central configuration loaded from .env
"""
import os
from dotenv import load_dotenv

load_dotenv()

# LLM
LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "groq")
# Optional secondary provider used automatically when the primary fails or is rate-limited.
LLM_FALLBACK_PROVIDER: str = os.getenv("LLM_FALLBACK_PROVIDER", "")
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
# Groq retires model ids periodically; this one is available on current accounts.
# Verify with: python evaluation/check_providers.py
GROQ_MODEL: str = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")

# Embeddings are independent of the chat provider. Keeping "gemini" here lets you
# use Groq for chat without rebuilding the Chroma index with a different vector space.
EMBEDDING_PROVIDER: str = os.getenv("EMBEDDING_PROVIDER", "gemini")

# ChromaDB
CHROMA_PERSIST_DIR: str = os.getenv("CHROMA_PERSIST_DIR", "./data/chroma_db")
CHROMA_COLLECTION_NAME: str = "scheme_docs"

# Documents
SCHEME_DOCS_DIR: str = os.getenv("SCHEME_DOCS_DIR", "./data/scheme_docs")

# Retrieval
TOP_K_RETRIEVAL: int = 5  # How many chunks to fetch per query

# Backend
BACKEND_URL: str = os.getenv("BACKEND_URL", "http://localhost:8000")
ALLOWED_ORIGINS: list[str] = [
    o.strip()
    for o in os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
    ).split(",")
    if o.strip()
]
ADMIN_API_KEY: str = os.getenv("ADMIN_API_KEY", "")
MAX_UPLOAD_BYTES: int = int(os.getenv("MAX_UPLOAD_MB", "5")) * 1024 * 1024
LLM_TIMEOUT_SECONDS: float = float(os.getenv("LLM_TIMEOUT_SECONDS", "30"))
PIPELINE_TIMEOUT_SECONDS: float = float(os.getenv("PIPELINE_TIMEOUT_SECONDS", "120"))

# Basic abuse protection for expensive POST endpoints
RATE_LIMIT_ENABLED: bool = os.getenv("RATE_LIMIT_ENABLED", "true").lower() not in {"0", "false", "no"}
RATE_LIMIT_PER_MINUTE: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))

# ── Startup validation ────────────────────────────────────────────────────────
_PLACEHOLDERS = {"your_google_gemini_api_key_here", "your_groq_api_key_here", ""}
_CHAT_PROVIDERS = {"gemini", "groq"}
_LOCAL_EMBEDDING_PROVIDERS = {
    "local",
    "groq",
    "sentence-transformers",
    "sentence_transformers",
}


def _require_chat_key(provider: str) -> None:
    if provider == "gemini":
        if GOOGLE_API_KEY in _PLACEHOLDERS:
            raise RuntimeError(
                "\n\n"
                "===========================================================\n"
                "  ERROR: GOOGLE_API_KEY is not set in your .env file.\n"
                "===========================================================\n"
                "  Get a FREE Gemini API key in 30 seconds:\n"
                "    1. Go to https://aistudio.google.com/app/apikey\n"
                "    2. Click 'Create API key'\n"
                "    3. Copy the key\n"
                "    4. Open your .env file and replace:\n"
                "         GOOGLE_API_KEY=your_google_gemini_api_key_here\n"
                "       with:\n"
                "         GOOGLE_API_KEY=AIza...your_real_key_here\n"
                "    5. Re-run: python ingestion/ingest.py\n"
                "===========================================================\n"
            )
    elif provider == "groq":
        if GROQ_API_KEY in _PLACEHOLDERS:
            raise RuntimeError(
                "\n\n"
                "===========================================================\n"
                "  ERROR: GROQ_API_KEY is not set in your .env file.\n"
                "===========================================================\n"
                "  Get a FREE Groq API key:\n"
                "    1. Go to https://console.groq.com/keys\n"
                "    2. Sign up / log in and click 'Create API Key'\n"
                "    3. Copy the key\n"
                "    4. Open your .env file and replace:\n"
                "         GROQ_API_KEY=your_groq_api_key_here\n"
                "       with:\n"
                "         GROQ_API_KEY=gsk_...your_real_key_here\n"
                "    5. Also set: LLM_PROVIDER=groq\n"
                "    6. Re-run: python ingestion/ingest.py\n"
                "===========================================================\n"
            )


def validate_api_keys():
    """
    Call this before any LLM/embedding operation.
    Raises a clear RuntimeError if a configured provider's key is missing.

    Validates:
      - the primary chat provider (LLM_PROVIDER)
      - the optional fallback chat provider (LLM_FALLBACK_PROVIDER)
      - the embedding provider (EMBEDDING_PROVIDER), which may differ from the
        chat provider
    """
    provider = (LLM_PROVIDER or "").strip().lower()
    if provider not in _CHAT_PROVIDERS:
        raise RuntimeError(
            f"Unknown LLM_PROVIDER '{LLM_PROVIDER}' in .env. "
            "Set it to 'gemini' or 'groq'."
        )
    _require_chat_key(provider)

    fallback = (LLM_FALLBACK_PROVIDER or "").strip().lower()
    if fallback and fallback != provider:
        if fallback not in _CHAT_PROVIDERS:
            raise RuntimeError(
                f"Unknown LLM_FALLBACK_PROVIDER '{LLM_FALLBACK_PROVIDER}' in .env. "
                "Set it to 'gemini', 'groq', or leave it empty."
            )
        _require_chat_key(fallback)

    embedding = (EMBEDDING_PROVIDER or provider).strip().lower()
    if embedding == "gemini":
        if GOOGLE_API_KEY in _PLACEHOLDERS:
            raise RuntimeError(
                "ERROR: EMBEDDING_PROVIDER is 'gemini' but GOOGLE_API_KEY is not set. "
                "Add a Gemini key, set EMBEDDING_PROVIDER=local, or re-ingest before "
                "switching embedding providers."
            )
    elif embedding not in _LOCAL_EMBEDDING_PROVIDERS:
        raise RuntimeError(
            f"Unknown EMBEDDING_PROVIDER '{EMBEDDING_PROVIDER}' in .env. "
            "Set it to 'gemini' or 'local'."
        )
