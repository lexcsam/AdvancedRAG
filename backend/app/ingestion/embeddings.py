"""
Embedding generation utilities.
Supports OpenAI, Anthropic (via OpenAI-compatible), and Google embeddings.
Includes caching support via LangChain's CacheBackedEmbeddings.
"""

from typing import Optional

from langchain_core.embeddings import Embeddings
from langchain_openai import OpenAIEmbeddings
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_classic.embeddings.cache import CacheBackedEmbeddings
from langchain_classic.storage import LocalFileStore

from app.config import settings


def get_embeddings(
    provider: Optional[str] = None,
    api_key: Optional[str] = None,
    model: Optional[str] = None,
) -> Embeddings:
    """
    Get an embeddings instance for the specified provider.
    
    If caching is enabled, wraps the embeddings with CacheBackedEmbeddings
    to avoid redundant API calls for previously computed embeddings.
    
    Args:
        provider: LLM provider (openai, google). Defaults to settings.
        api_key: API key. Defaults to settings.
        model: Embedding model name. Defaults to settings.
        
    Returns:
        Configured Embeddings instance (with caching if enabled)
        
    Raises:
        ValueError: If provider is not supported or API key is missing
    """
    provider = provider or settings.llm_provider
    model_name = model or settings.embedding_model
    
    # Create base embeddings
    if provider == "openai" or provider == "anthropic":
        # Anthropic uses OpenAI embeddings since they don't have their own
        key = api_key or settings.openai_api_key
        if not key:
            raise ValueError("OpenAI API key is required for embeddings")
        
        base_embeddings = OpenAIEmbeddings(
            openai_api_key=key,
            model=model_name,
        )
    
    elif provider == "google":
        key = api_key or settings.google_api_key
        if not key:
            raise ValueError("Google API key is required for embeddings")
        
        base_embeddings = GoogleGenerativeAIEmbeddings(
            google_api_key=key,
            model=model_name if model else "models/embedding-001",
        )
    
    else:
        raise ValueError(f"Unsupported embedding provider: {provider}")
    
    # Wrap with caching if enabled
    if settings.embedding_cache_enabled:
        settings.ensure_directories()  # Ensure cache dir exists
        store = LocalFileStore(settings.embedding_cache_dir)
        return CacheBackedEmbeddings.from_bytes_store(
            underlying_embeddings=base_embeddings,
            document_embedding_cache=store,
            namespace=model_name,  # Separate cache per model
        )
    
    return base_embeddings


async def embed_texts(texts: list[str], embeddings: Optional[Embeddings] = None) -> list[list[float]]:
    """
    Generate embeddings for a list of texts.
    
    Args:
        texts: List of text strings to embed
        embeddings: Optional Embeddings instance. Creates default if not provided.
        
    Returns:
        List of embedding vectors
    """
    if embeddings is None:
        embeddings = get_embeddings()
    
    return await embeddings.aembed_documents(texts)


async def embed_query(query: str, embeddings: Optional[Embeddings] = None) -> list[float]:
    """
    Generate an embedding for a query string.
    
    Args:
        query: Query text to embed
        embeddings: Optional Embeddings instance
        
    Returns:
        Embedding vector for the query
    """
    if embeddings is None:
        embeddings = get_embeddings()
    
    return await embeddings.aembed_query(query)
