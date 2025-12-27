"""
Document loaders for PDF, Markdown, and TXT files.
Handles loading documents with proper metadata extraction.
"""

import os
from typing import Optional
from pathlib import Path
from datetime import datetime
import hashlib

from langchain_core.documents import Document
from pypdf import PdfReader
import frontmatter


def generate_chunk_id(content: str, source: str, page: Optional[int] = None) -> str:
    """Generate a unique chunk ID based on content hash."""
    hash_input = f"{source}:{page}:{content[:100]}"
    return hashlib.md5(hash_input.encode()).hexdigest()[:12]


def load_pdf(file_path: str) -> list[Document]:
    """
    Load a PDF file and extract text with page numbers.
    
    Args:
        file_path: Path to the PDF file
        
    Returns:
        List of Document objects, one per page
    """
    documents = []
    filename = os.path.basename(file_path)
    
    try:
        reader = PdfReader(file_path)
        total_pages = len(reader.pages)
        
        for page_num, page in enumerate(reader.pages, start=1):
            text = page.extract_text()
            if text and text.strip():
                doc = Document(
                    page_content=text.strip(),
                    metadata={
                        "source": filename,
                        "page": page_num,
                        "total_pages": total_pages,
                        "file_type": "pdf",
                        "file_path": file_path,
                        "loaded_at": datetime.now().isoformat(),
                    }
                )
                documents.append(doc)
                
    except Exception as e:
        raise ValueError(f"Error loading PDF {filename}: {str(e)}")
    
    return documents


def load_markdown(file_path: str) -> list[Document]:
    """
    Load a Markdown file with frontmatter parsing.
    
    Args:
        file_path: Path to the Markdown file
        
    Returns:
        List containing a single Document object
    """
    filename = os.path.basename(file_path)
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            post = frontmatter.load(f)
        
        # Extract frontmatter metadata
        metadata = {
            "source": filename,
            "page": 1,
            "total_pages": 1,
            "file_type": "markdown",
            "file_path": file_path,
            "loaded_at": datetime.now().isoformat(),
        }
        
        # Add frontmatter fields to metadata
        for key, value in post.metadata.items():
            if isinstance(value, (str, int, float, bool)):
                metadata[f"frontmatter_{key}"] = value
        
        doc = Document(
            page_content=post.content.strip(),
            metadata=metadata
        )
        return [doc]
        
    except Exception as e:
        raise ValueError(f"Error loading Markdown {filename}: {str(e)}")


def load_text(file_path: str) -> list[Document]:
    """
    Load a plain text file.
    
    Args:
        file_path: Path to the text file
        
    Returns:
        List containing a single Document object
    """
    filename = os.path.basename(file_path)
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        doc = Document(
            page_content=content.strip(),
            metadata={
                "source": filename,
                "page": 1,
                "total_pages": 1,
                "file_type": "text",
                "file_path": file_path,
                "loaded_at": datetime.now().isoformat(),
            }
        )
        return [doc]
        
    except Exception as e:
        raise ValueError(f"Error loading text file {filename}: {str(e)}")


def load_document(file_path: str) -> list[Document]:
    """
    Load a document based on its file extension.
    
    Args:
        file_path: Path to the document file
        
    Returns:
        List of Document objects
        
    Raises:
        ValueError: If file type is not supported
    """
    path = Path(file_path)
    extension = path.suffix.lower()
    
    loaders = {
        ".pdf": load_pdf,
        ".md": load_markdown,
        ".markdown": load_markdown,
        ".txt": load_text,
        ".text": load_text,
    }
    
    loader = loaders.get(extension)
    if not loader:
        supported = ", ".join(loaders.keys())
        raise ValueError(f"Unsupported file type: {extension}. Supported: {supported}")
    
    return loader(file_path)


def load_multiple_documents(file_paths: list[str]) -> list[Document]:
    """
    Load multiple documents from a list of file paths.
    
    Args:
        file_paths: List of paths to document files
        
    Returns:
        Combined list of Document objects from all files
    """
    all_documents = []
    
    for file_path in file_paths:
        try:
            docs = load_document(file_path)
            all_documents.extend(docs)
        except Exception as e:
            print(f"Warning: Failed to load {file_path}: {e}")
            continue
    
    return all_documents
