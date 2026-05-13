from __future__ import annotations

from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Example: mysql+pymysql://user:password@127.0.0.1:3306/zhim?charset=utf8mb4
    # Default to a local SQLite database so the backend can run out-of-the-box.
    # You can still override via DATABASE_URL for MySQL/PostgreSQL, etc.
    database_url: str = Field("sqlite:///./zhim.db", env="DATABASE_URL")

    # Dev default; override in production via JWT_SECRET.
    jwt_secret: str = Field("dev-secret-change-me", env="JWT_SECRET")
    jwt_algorithm: str = Field("HS256", env="JWT_ALGORITHM")
    jwt_access_token_exp_minutes: int = Field(60 * 24 * 7, env="JWT_ACCESS_TOKEN_EXP_MINUTES")

    # Local LLM (optional for now; used in ai module later)
    llm_base_url: Optional[str] = Field("http://127.0.0.1:11434", env="LLM_BASE_URL")
    llm_model: Optional[str] = Field("qwen2.5:latest", env="LLM_MODEL")
    # If your LLM provider requires auth, set this (e.g. "sk-...").
    llm_api_key: Optional[str] = Field(None, env="LLM_API_KEY")
    llm_timeout_s: int = Field(60, env="LLM_TIMEOUT_S")

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()

