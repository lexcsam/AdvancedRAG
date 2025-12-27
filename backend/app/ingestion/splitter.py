"""
Text splitting utilities with metadata preservation.
Handles chunking documents while maintaining source attribution.
"""

import hashlib
from typing import Optional

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import settings


def generate_chunk_id(content: str, source: str, index: int) -> str:
    """
    Generate a unique chunk ID based on content and position.
    
    Args:
        content: The chunk text content
        source: Source document name
        index: Chunk index within the document
        
    Returns:
        A 12-character unique identifier
    """
    hash_input = f"{source}:{index}:{content[:50]}"
    return hashlib.md5(hash_input.encode()).hexdigest()[:12]


def create_text_splitter(
    chunk_size: Optional[int] = None,
    chunk_overlap: Optional[int] = None,
) -> RecursiveCharacterTextSplitter:
    """
    Create a text splitter with the specified parameters.
    
    Args:
        chunk_size: Maximum chunk size in characters
        chunk_overlap: Number of overlapping characters between chunks
        
    Returns:
        Configured RecursiveCharacterTextSplitter
    """
    return RecursiveCharacterTextSplitter(
        chunk_size=chunk_size or settings.chunk_size,
        chunk_overlap=chunk_overlap or settings.chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""],
        is_separator_regex=False,
    )


def split_documents(
    documents: list[Document],
    chunk_size: Optional[int] = None,
    chunk_overlap: Optional[int] = None,
) -> list[Document]:
    """
    Split documents into smaller chunks while preserving metadata.
    
    Each chunk will have:
    - Original metadata (source, page, file_type, etc.)
    - chunk_id: Unique identifier for the chunk
    - chunk_index: Position of chunk within the source document
    - parent_chunk_count: Total chunks from the parent document
    
    Args:
        documents: List of Document objects to split
        chunk_size: Maximum chunk size in characters
        chunk_overlap: Number of overlapping characters
        
    Returns:
        List of chunked Document objects with enhanced metadata
    """
    splitter = create_text_splitter(chunk_size, chunk_overlap)
    
    all_chunks = []
    
    for doc in documents:
        # Split the document
        chunks = splitter.split_documents([doc])
        
        # Enhance metadata for each chunk
        source = doc.metadata.get("source", "unknown")
        
        for idx, chunk in enumerate(chunks):
            # Generate unique chunk ID
            chunk_id = generate_chunk_id(chunk.page_content, source, idx)
            
            # Add chunk-specific metadata
            chunk.metadata["chunk_id"] = chunk_id
            chunk.metadata["chunk_index"] = idx
            chunk.metadata["parent_chunk_count"] = len(chunks)
            
            all_chunks.append(chunk)
    
    return all_chunks


def split_text(
    text: str,
    source: str = "unknown",
    page: Optional[int] = None,
    chunk_size: Optional[int] = None,
    chunk_overlap: Optional[int] = None,
) -> list[Document]:
    """
    Split raw text into chunks with generated metadata.
    
    Args:
        text: Raw text to split
        source: Source document name
        page: Optional page number
        chunk_size: Maximum chunk size
        chunk_overlap: Overlap between chunks
        
    Returns:
        List of Document objects
    """
    doc = Document(
        page_content=text,
        metadata={
            "source": source,
            "page": page or 1,
            "file_type": "text",
        }
    )
    
    return split_documents([doc], chunk_size, chunk_overlap)
