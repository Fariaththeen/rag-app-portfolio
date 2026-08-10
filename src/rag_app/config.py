from functools import lru_cache
from dotenv import load_dotenv
from pydantic_settings import BaseSettings

load_dotenv()

class Settings(BaseSettings):
    # LLM Configuration
    groq_api_key: str = ""
    primary_model: str = "llama-3.1-8b-instant"
    fallback_model: str = "llama-3.1-8b-instant"

    # LangSmith Tracing
    langchain_tracing_v2: bool = False
    langchain_api_key: str = ""
    langchain_project: str = "rag-portfolio-api"

    # Application & Performance
    app_env: str = "development"
    log_level: str = "INFO"
    rate_limit: str = "30/minute"
    cache_ttl_seconds: int = 300
    max_retries: int = 3

    # RAG Settings
    chroma_dir: str = "chroma_db"
    data_dir: str = "data"
    chunk_size: int = 500
    chunk_overlap: int = 50
    top_k: int = 4

    model_config = {"env_file": ".env", "extra": "ignore"}

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

@lru_cache
def get_settings() -> Settings:
    """Cached settings instance."""
    return Settings()

# Backwards compatibility constants
_settings = get_settings()
GROQ_API_KEY = _settings.groq_api_key
GROQ_MODEL = _settings.primary_model
CHROMA_DIR = _settings.chroma_dir
DATA_DIR = _settings.data_dir
CHUNK_SIZE = _settings.chunk_size
CHUNK_OVERLAP = _settings.chunk_overlap
TOP_K = _settings.top_k