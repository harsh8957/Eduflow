from typing import List, Optional
from urllib.parse import parse_qsl, quote, urlencode, urlsplit, urlunsplit

from pydantic_settings import BaseSettings, SettingsConfigDict


def is_local_database_url(url: str) -> bool:
    """Return True when the database URL points at a local Postgres host."""
    host = (urlsplit(url).hostname or "").lower()
    return host in {"localhost", "127.0.0.1", "::1"}


def _add_query_params(url: str, defaults: dict[str, str]) -> str:
    """Merge query parameters without overwriting values already in the URL."""
    parts = urlsplit(url)
    params = dict(parse_qsl(parts.query, keep_blank_values=True))
    for key, value in defaults.items():
        params.setdefault(key, value)
    query = urlencode(params, quote_via=quote)
    return urlunsplit(parts._replace(query=query))


class Settings(BaseSettings):
    PROJECT_NAME: str = "Eduflow Backend"
    API_V1_STR: str = "/api/v1"
    DEBUG: bool = False
    
    
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:8000",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8000",
    ]


    JWT_SECRET: str = "your_jwt_secret_key_here"
    FERNET_KEY: str = "your_fernet_key_here" 
    SECRET_KEY: str = "your_session_secret_key_here"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    AUTH_COOKIE_ENABLED: bool = True
    AUTH_COOKIE_ACCESS_NAME: str = "eduflow_access_token"
    AUTH_COOKIE_REFRESH_NAME: str = "eduflow_refresh_token"
    AUTH_COOKIE_DOMAIN: Optional[str] = None
    AUTH_COOKIE_PATH: str = "/"
    AUTH_COOKIE_SECURE: Optional[bool] = None
    AUTH_COOKIE_SAMESITE: str = "lax"

    CSRF_PROTECTION_ENABLED: bool = True
    CSRF_COOKIE_NAME: str = "eduflow_csrf_token"
    CSRF_HEADER_NAME: str = "X-CSRF-Token"
    
    DATABASE_URL: str = "postgresql+asyncpg://postgres:password@localhost:5432/eduflow"
    
    UPLOAD_DIR: str = "./uploads"
    
    GOOGLE_CLIENT_ID: Optional[str] = None
    GOOGLE_CLIENT_SECRET: Optional[str] = None
    GOOGLE_REDIRECT_URI: Optional[str] = "http://localhost:8000/auth/callback"
    FRONTEND_URL: Optional[str] = None
    FRONTEND_AUTH_CALLBACK_PATH: str = "/auth/callback"
    
    EMBEDDING_MODEL: str = "BAAI/bge-base-en-v1.5"
    VECTOR_EMBEDDING_DIM: int = 768
    PGVECTOR_ENABLE_FTS_GIN_INDEX: bool = True
    PGVECTOR_ENABLE_HNSW: bool = True
    PGVECTOR_AUTO_MIGRATE_VECTOR_DIMENSION: bool = True
    PGVECTOR_HNSW_M: int = 16
    PGVECTOR_HNSW_EF_CONSTRUCTION: int = 64

    AGENT_MODEL: str = "openai/gpt-oss-120b"
    JSON_MODEL: str = "openai/gpt-oss-20b"
    WEB_SEARCH_MODEL: str = "groq/compound-mini"
    QUERY_REWRITE_MODEL: str = "llama-3.1-8b-instant"
    SUMMARY_MODEL: str = "llama-3.3-70b-versatile"
    VISION_MODEL: str = "meta-llama/llama-4-scout-17b-16e-instruct"
    PDF_EXTRACT_IMAGES: bool = False

    RAG_LLM_TEMPERATURE: float = 0.3
    RAG_RETRIEVER_K: int = 8
    RAG_RETRIEVER_FETCH_K: int = 50
    RAG_ENABLE_RERANK: bool = False
    RAG_RERANK_TOP_N: int = 5
    RAG_RERANK_MODEL: str = "ms-marco-MiniLM-L-12-v2"
    RAG_RERANK_SCORE_THRESHOLD: float = 0.0
    RAG_CHUNK_SIZE: int = 800
    RAG_CHUNK_OVERLAP: int = 200
    RAG_PARENT_CHUNK_SIZE: int = 1600

    GROQ_API_KEY: Optional[str] = None
    NOMIC_API_KEY: Optional[str] = None

    SUPABASE_URL: Optional[str] = None
    SUPABASE_KEY: Optional[str] = None

    @property
    def PG_SYNC_URL(self) -> str:
        """SQLAlchemy psycopg3 URL — used by PGVector (via SQLAlchemy engine).
        
        Format: postgresql+psycopg://...
        """
        url = self.DATABASE_URL.replace("+asyncpg", "+psycopg")
        if is_local_database_url(url):
            return url
        # Append sslmode for hosted Postgres (e.g. Supabase TLS)
        return _add_query_params(url, {"sslmode": "require"})

    @property
    def PG_CONNINFO(self) -> str:
        """Plain psycopg3 connection string — used by components that call
        psycopg.connect() directly.
        
        Used by: PostgresChatMessageHistory.
        Format: postgresql://... (no +psycopg dialect prefix)
        """
        url = self.DATABASE_URL.replace("+asyncpg", "")
        defaults = {"options": "-c statement_timeout=180000"}
        if not is_local_database_url(url):
            defaults["sslmode"] = "require"
        return _add_query_params(url, defaults)

    model_config = SettingsConfigDict(
        env_file=".env", case_sensitive=True, extra="ignore"
    )

settings = Settings()