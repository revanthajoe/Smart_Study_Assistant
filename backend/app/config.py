"""
Application configuration using pydantic-settings.
Loads values from environment variables and .env file.
"""

import os
from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    # Security
    JWT_SECRET: str = os.getenv("JWT_SECRET", "")
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_HOURS: int = 24
    API_KEYS: List[str] = []  # Optional API keys for auth fallback

    # Model Configuration
    HF_TOKEN: str = os.getenv("HF_TOKEN", "")
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    LLM_MODEL: str = "Qwen/Qwen2.5-7B-Instruct"
    FALLBACK_LLM_MODEL: str = "Qwen/Qwen2.5-3B-Instruct"
    DEVICE: str = os.getenv("DEVICE", "cuda")
    LOAD_IN_4BIT: bool = True

    # Generation Parameters
    TEMPERATURE: float = 0.1
    REPETITION_PENALTY: float = 1.05

    # Server Configuration
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:8080",
        "http://localhost:8081",
        "http://localhost:5173",
    ]
    CORS_METHODS: List[str] = ["GET", "POST", "PUT", "DELETE", "OPTIONS"]
    CORS_HEADERS: List[str] = ["Content-Type", "Authorization"]
    UPLOAD_MAX_SIZE_MB: int = 50

    # Rate Limiting (per minute)
    RATE_LIMIT_UPLOAD: int = 10
    RATE_LIMIT_QUERY: int = 30
    RATE_LIMIT_GENERAL: int = 60

    # RAG Configuration
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 100
    TOP_K_RESULTS: int = 3
    EMBEDDING_DIMENSION: int = 384  # Dimension for all-MiniLM-L6-v2
    MIN_QUESTION_LENGTH: int = 3
    MAX_QUESTION_LENGTH: int = 1000

    # LLM Generation
    MAX_NEW_TOKENS: int = 1024

    model_config = {
        "env_file": os.path.join(os.path.dirname(__file__), "..", "..", ".env"),
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
        "extra": "ignore",
    }


# Singleton settings instance
settings = Settings()
