"""
Configuration management for the RAG application.
Handles environment variables and settings for LLM providers and storage.
"""

from typing import Optional, Literal
from pydantic_settings import BaseSettings
from pydantic import Field
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Server settings
    app_name: str = "Advanced RAG API"
    debug: bool = False
    cors_origins: list[str] = ["*"]  # Allow all origins for dev
    
    # LLM Provider settings
    llm_provider: Literal["openai", "anthropic", "google"] = "openai"
    
    # API Keys (can be set via environment or user settings)
    openai_api_key: Optional[str] = Field(default=None, alias="OPENAI_API_KEY")
    anthropic_api_key: Optional[str] = Field(default=None, alias="ANTHROPIC_API_KEY")
    google_api_key: Optional[str] = Field(default=None, alias="GOOGLE_API_KEY")
    
    # Model settings
    openai_model: str = "gpt-4o"
    anthropic_model: str = "claude-3-5-sonnet-20241022"
    google_model: str = "gemini-1.5-pro"
    embedding_model: str = "text-embedding-3-small"
    
    # RAG settings
    chunk_size: int = 1000
    chunk_overlap: int = 200
    retrieval_top_k: int = 5
    relevance_threshold: float = 0.5
    max_retries: int = 2
    
    # Storage paths
    faiss_index_path: str = Field(default="data/faiss_index")
    upload_dir: str = Field(default="data/uploads")
    
    # Embedding cache settings
    embedding_cache_enabled: bool = True
    embedding_cache_dir: str = Field(default="data/embedding_cache")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"
    
    def get_active_api_key(self) -> Optional[str]:
        """Get the API key for the currently selected provider."""
        key_map = {
            "openai": self.openai_api_key,
            "anthropic": self.anthropic_api_key,
            "google": self.google_api_key,
        }
        return key_map.get(self.llm_provider)
    
    def get_active_model(self) -> str:
        """Get the model name for the currently selected provider."""
        model_map = {
            "openai": self.openai_model,
            "anthropic": self.anthropic_model,
            "google": self.google_model,
        }
        return model_map.get(self.llm_provider, self.openai_model)
    
    def ensure_directories(self) -> None:
        """Create necessary directories if they don't exist."""
        os.makedirs(self.faiss_index_path, exist_ok=True)
        os.makedirs(self.upload_dir, exist_ok=True)
        os.makedirs(self.embedding_cache_dir, exist_ok=True)


# Global settings instance
settings = Settings()
