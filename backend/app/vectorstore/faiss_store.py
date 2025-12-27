"""
FAISS vector store with persistence support.
Provides high-speed in-memory vector similarity search with disk persistence.
"""

import os
import json
import pickle
from threading import Lock
from typing import Optional
from pathlib import Path

import faiss
import numpy as np
from langchain_core.documents import Document

from app.config import settings
from app.ingestion.embeddings import get_embeddings, embed_query


class FAISSVectorStore:
    """
    Thread-safe FAISS vector store with persistence.
    
    Uses FAISS IndexFlatIP (inner product) for similarity search.
    Stores document metadata alongside the index.
    """
    
    def __init__(
        self,
        index_path: Optional[str] = None,
        dimension: int = 1536,  # Default for OpenAI text-embedding-3-small
    ):
        """
        Initialize the FAISS vector store.
        
        Args:
            index_path: Path to save/load the index
            dimension: Embedding dimension size
        """
        self.index_path = Path(index_path or settings.faiss_index_path)
        self.dimension = dimension
        self.lock = Lock()
        
        # Initialize or load index
        self.index: Optional[faiss.IndexFlatIP] = None
        self.documents: list[Document] = []
        self.document_ids: list[str] = []
        
        # Try to load existing index
        self._load_index()
    
    def _ensure_index(self) -> None:
        """Create a new index if none exists."""
        if self.index is None:
            self.index = faiss.IndexFlatIP(self.dimension)
    
    def _load_index(self) -> bool:
        """
        Load the index and metadata from disk.
        
        Returns:
            True if index was loaded, False if not found
        """
        index_file = self.index_path / "index.faiss"
        metadata_file = self.index_path / "metadata.pkl"
        
        if not index_file.exists() or not metadata_file.exists():
            self._ensure_index()
            return False
        
        try:
            with self.lock:
                self.index = faiss.read_index(str(index_file))
                
                with open(metadata_file, 'rb') as f:
                    metadata = pickle.load(f)
                    self.documents = metadata.get('documents', [])
                    self.document_ids = metadata.get('document_ids', [])
                    self.dimension = metadata.get('dimension', self.dimension)
            
            print(f"Loaded FAISS index with {self.index.ntotal} vectors")
            return True
            
        except Exception as e:
            print(f"Error loading FAISS index: {e}")
            self._ensure_index()
            return False
    
    def save(self) -> None:
        """Save the index and metadata to disk."""
        self.index_path.mkdir(parents=True, exist_ok=True)
        
        index_file = self.index_path / "index.faiss"
        metadata_file = self.index_path / "metadata.pkl"
        
        with self.lock:
            if self.index is not None:
                faiss.write_index(self.index, str(index_file))
            
            metadata = {
                'documents': self.documents,
                'document_ids': self.document_ids,
                'dimension': self.dimension,
            }
            
            with open(metadata_file, 'wb') as f:
                pickle.dump(metadata, f)
        
        print(f"Saved FAISS index with {self.index.ntotal if self.index else 0} vectors")
    
    async def add_documents(
        self,
        documents: list[Document],
        embeddings_instance=None,
    ) -> list[str]:
        """
        Add documents to the vector store.
        
        Args:
            documents: List of Document objects to add
            embeddings_instance: Optional embeddings instance
            
        Returns:
            List of document IDs that were added
        """
        if not documents:
            return []
        
        self._ensure_index()
        
        # Get embeddings
        if embeddings_instance is None:
            embeddings_instance = get_embeddings()
        
        texts = [doc.page_content for doc in documents]
        vectors = await embeddings_instance.aembed_documents(texts)
        
        # Convert to numpy array and normalize for inner product
        vectors_np = np.array(vectors, dtype=np.float32)
        faiss.normalize_L2(vectors_np)
        
        # Generate IDs
        new_ids = []
        for doc in documents:
            doc_id = doc.metadata.get('chunk_id', f"doc_{len(self.documents)}")
            new_ids.append(doc_id)
        
        with self.lock:
            self.index.add(vectors_np)
            self.documents.extend(documents)
            self.document_ids.extend(new_ids)
        
        # Auto-save after adding documents
        self.save()
        
        return new_ids
    
    async def similarity_search(
        self,
        query: str,
        k: int = None,
        embeddings_instance=None,
    ) -> list[tuple[Document, float]]:
        """
        Search for similar documents.
        
        Args:
            query: Search query string
            k: Number of results to return
            embeddings_instance: Optional embeddings instance
            
        Returns:
            List of (Document, score) tuples
        """
        if self.index is None or self.index.ntotal == 0:
            return []
        
        k = k or settings.retrieval_top_k
        k = min(k, self.index.ntotal)  # Can't request more than we have
        
        # Get query embedding
        if embeddings_instance is None:
            embeddings_instance = get_embeddings()
        
        query_vector = await embeddings_instance.aembed_query(query)
        query_np = np.array([query_vector], dtype=np.float32)
        faiss.normalize_L2(query_np)
        
        # Search
        with self.lock:
            scores, indices = self.index.search(query_np, k)
        
        # Build results
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx >= 0 and idx < len(self.documents):
                results.append((self.documents[idx], float(score)))
        
        return results
    
    def get_all_documents(self) -> list[Document]:
        """Get all documents in the store."""
        with self.lock:
            return list(self.documents)
    
    def get_document_sources(self) -> list[str]:
        """Get unique document sources."""
        sources = set()
        with self.lock:
            for doc in self.documents:
                sources.add(doc.metadata.get('source', 'unknown'))
        return list(sources)
    
    def get_stats(self) -> dict:
        """Get statistics about the vector store."""
        with self.lock:
            # Compute unique sources inline to avoid deadlock
            # (get_document_sources also tries to acquire the lock)
            sources = set()
            for doc in self.documents:
                sources.add(doc.metadata.get('source', 'unknown'))
            
            return {
                'total_vectors': self.index.ntotal if self.index else 0,
                'total_documents': len(self.documents),
                'unique_sources': len(sources),
                'dimension': self.dimension,
            }
    
    def clear(self) -> None:
        """Clear all documents from the store."""
        with self.lock:
            self.index = faiss.IndexFlatIP(self.dimension)
            self.documents = []
            self.document_ids = []
        self.save()


# Global vector store instance
_vector_store: Optional[FAISSVectorStore] = None


def get_vector_store() -> FAISSVectorStore:
    """Get or create the global vector store instance."""
    global _vector_store
    if _vector_store is None:
        _vector_store = FAISSVectorStore()
    return _vector_store


def reset_vector_store() -> None:
    """Reset the global vector store instance."""
    global _vector_store
    _vector_store = None
