"""
Pydantic models for API request/response schemas.
"""

from typing import Optional, Literal
from pydantic import BaseModel, Field
from datetime import datetime


# ============== Document Models ==============

class DocumentMetadata(BaseModel):
    """Metadata for a document chunk."""
    source: str = Field(..., description="Original document filename")
    page: Optional[int] = Field(None, description="Page number (for PDFs)")
    chunk_id: str = Field(..., description="Unique chunk identifier")
    total_pages: Optional[int] = Field(None, description="Total pages in document")
    

class DocumentChunk(BaseModel):
    """A chunk of text with metadata for the vector store."""
    content: str = Field(..., description="The text content of the chunk")
    metadata: DocumentMetadata
    embedding: Optional[list[float]] = Field(None, description="Vector embedding")


class DocumentInfo(BaseModel):
    """Information about an indexed document."""
    filename: str
    file_type: str
    num_chunks: int
    indexed_at: datetime


# ============== Chat Models ==============

class Citation(BaseModel):
    """A citation reference in the response."""
    document_name: str
    page_number: Optional[int]
    chunk_id: str
    
    def format(self) -> str:
        """Format citation as (Document Name, Page Number, Chunk ID)."""
        page = self.page_number if self.page_number else "N/A"
        return f"({self.document_name}, {page}, {self.chunk_id})"


class ChatMessage(BaseModel):
    """A chat message in the conversation."""
    role: Literal["user", "assistant", "system"]
    content: str
    citations: Optional[list[Citation]] = None
    timestamp: Optional[datetime] = None


class ChatRequest(BaseModel):
    """Request body for chat endpoint."""
    message: str = Field(..., min_length=1, description="User's question")
    conversation_id: Optional[str] = Field(None, description="Optional conversation ID")


class ChatResponse(BaseModel):
    """Response body for chat endpoint."""
    answer: str = Field(..., description="Generated answer with inline citations")
    citations: list[Citation] = Field(default_factory=list, description="List of citations")
    sources_used: int = Field(..., description="Number of source chunks used")
    query_rewritten: bool = Field(False, description="Whether query was rewritten")


class StreamingChunk(BaseModel):
    """A chunk of streaming response."""
    type: Literal["token", "citation", "done", "error"]
    content: str


# ============== Settings Models ==============

class SettingsUpdate(BaseModel):
    """Request to update application settings."""
    llm_provider: Optional[Literal["openai", "anthropic", "google"]] = None
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    google_api_key: Optional[str] = None
    openai_model: Optional[str] = None
    anthropic_model: Optional[str] = None
    google_model: Optional[str] = None


class SettingsResponse(BaseModel):
    """Response with current settings (masked keys)."""
    llm_provider: str
    openai_api_key_set: bool
    anthropic_api_key_set: bool
    google_api_key_set: bool
    openai_model: str
    anthropic_model: str
    google_model: str


# ============== Upload Models ==============

class UploadResponse(BaseModel):
    """Response after document upload."""
    filename: str
    status: Literal["success", "error"]
    message: str
    chunks_created: Optional[int] = None


class BatchUploadResponse(BaseModel):
    """Response for batch document upload."""
    total_files: int
    successful: int
    failed: int
    results: list[UploadResponse]
