from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]  # repo root (holds profile/ and backend/)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # LLM providers (keys come from the environment only)
    groq_api_key: str = ""
    google_api_key: str = ""
    groq_models: str = "openai/gpt-oss-20b,qwen/qwen3-32b,openai/gpt-oss-120b"
    gemini_model: str = "gemini-2.0-flash"
    llm_timeout_seconds: float = 30.0
    llm_max_retries: int = 1          # extra tries per model on 429 / 5xx / timeout
    llm_temperature: float = 0.2
    llm_max_tokens: int = 500

    # retrieval
    embedder: str = "fastembed"       # fastembed | gemini | hashing
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    profile_dir: Path = ROOT / "profile"
    index_dir: Path = ROOT / "backend" / "index"
    top_k: int = 6
    min_dense_score: float = 0.0
    query_rewrite: str = "auto"       # auto | on | off

    # behaviour
    persona: str = "first_person"     # first_person | third_person

    # protection
    allowed_origins: str = "*"
    rate_limit_per_minute: int = 12
    daily_request_cap: int = 1000
    max_message_chars: int = 500
    max_history_messages: int = 6

    # contact / share-chat (email via Resend; key comes from the environment only)
    resend_api_key: str = ""
    notify_to: str = "omarelnabawi@gmail.com"
    notify_from: str = "onboarding@resend.dev"
    contact_per_10min: int = 3
    contact_daily_cap: int = 30

    @property
    def groq_model_list(self) -> list[str]:
        return [m.strip() for m in self.groq_models.split(",") if m.strip()]

    @property
    def origins(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
