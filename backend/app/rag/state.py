"""
LangGraph state definitions.
Defines the state that flows through the RAG graph nodes.
"""

from typing import Optional, Annotated
from typing_extensions import TypedDict

from langchain_core.documents import Document


def add_messages(left: list, right: list) -> list:
    """Reducer that appends messages."""
    return left + right


def replace_value(left, right):
    """Reducer that replaces the value."""
    return right


class Citation(TypedDict):
    """A citation reference."""
    document_name: str
    page_number: Optional[int]
    chunk_id: str


class GraphState(TypedDict):
    """
    State that flows through the RAG graph.
    
    Attributes:
        original_query: The user's original question
        current_query: The current query (may be rewritten)
        retrieved_docs: Documents retrieved from vector store
        doc_relevance_scores: Relevance scores for retrieved docs (0-1)
        relevant_docs: Filtered documents that passed grading
        generation: The generated answer
        citations: List of citations used in the answer
        retry_count: Number of query rewrite attempts
        should_rewrite: Whether to rewrite the query
        error: Error message if something went wrong
    """
    original_query: str
    current_query: str
    retrieved_docs: list[Document]
    doc_relevance_scores: list[float]
    relevant_docs: list[Document]
    generation: str
    citations: list[Citation]
    retry_count: int
    should_rewrite: bool
    error: Optional[str]


def create_initial_state(query: str) -> GraphState:
    """
    Create an initial state for a new query.
    
    Args:
        query: The user's question
        
    Returns:
        Initial GraphState
    """
    return GraphState(
        original_query=query,
        current_query=query,
        retrieved_docs=[],
        doc_relevance_scores=[],
        relevant_docs=[],
        generation="",
        citations=[],
        retry_count=0,
        should_rewrite=False,
        error=None,
    )
