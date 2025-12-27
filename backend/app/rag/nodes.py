"""
LangGraph node implementations for the RAG pipeline.
Each node performs a specific step in the Corrective RAG workflow.
"""

import json
import re
from typing import Optional

from langchain_core.documents import Document
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI

from app.config import settings
from app.rag.state import GraphState, Citation
from app.rag.prompts import (
    QUERY_TRANSFORM_PROMPT,
    DOC_GRADING_PROMPT,
    QUERY_REWRITE_PROMPT,
    ANSWER_GENERATION_PROMPT,
    format_context_for_prompt,
)
from app.vectorstore.faiss_store import get_vector_store


def get_llm(streaming: bool = False):
    """
    Get the LLM instance based on current settings.
    
    Args:
        streaming: Whether to enable streaming
        
    Returns:
        LLM instance
    """
    provider = settings.llm_provider
    
    if provider == "openai":
        if not settings.openai_api_key:
            raise ValueError("OpenAI API key is not set")
        return ChatOpenAI(
            api_key=settings.openai_api_key,
            model=settings.openai_model,
            streaming=streaming,
            temperature=0,
        )
    
    elif provider == "anthropic":
        if not settings.anthropic_api_key:
            raise ValueError("Anthropic API key is not set")
        return ChatAnthropic(
            api_key=settings.anthropic_api_key,
            model=settings.anthropic_model,
            streaming=streaming,
            temperature=0,
        )
    
    elif provider == "google":
        if not settings.google_api_key:
            raise ValueError("Google API key is not set")
        return ChatGoogleGenerativeAI(
            google_api_key=settings.google_api_key,
            model=settings.google_model,
            streaming=streaming,
            temperature=0,
        )
    
    else:
        raise ValueError(f"Unknown LLM provider: {provider}")


async def transform_query(state: GraphState) -> GraphState:
    """
    Transform the user query for better retrieval.
    
    Analyzes the query and reformulates it to improve
    vector similarity search results.
    """
    query = state["original_query"]
    
    # For simple queries, skip transformation
    if len(query.split()) <= 3:
        return {**state, "current_query": query}
    
    try:
        llm = get_llm()
        prompt = QUERY_TRANSFORM_PROMPT.format(query=query)
        response = await llm.ainvoke(prompt)
        transformed = response.content.strip()
        
        # Use transformed query only if it's reasonable
        if transformed and len(transformed) > 5:
            return {**state, "current_query": transformed}
        
    except Exception as e:
        print(f"Query transformation failed: {e}")
    
    return {**state, "current_query": query}


async def retrieve_documents(state: GraphState) -> GraphState:
    """
    Retrieve relevant documents from the vector store.
    
    Uses the current query to find similar document chunks.
    """
    query = state["current_query"]
    
    try:
        vector_store = get_vector_store()
        results = await vector_store.similarity_search(
            query=query,
            k=settings.retrieval_top_k,
        )
        
        docs = [doc for doc, score in results]
        scores = [score for doc, score in results]
        
        return {
            **state,
            "retrieved_docs": docs,
            "doc_relevance_scores": scores,
        }
        
    except Exception as e:
        return {
            **state,
            "retrieved_docs": [],
            "doc_relevance_scores": [],
            "error": f"Retrieval failed: {str(e)}",
        }


async def grade_documents(state: GraphState) -> GraphState:
    """
    Grade the relevance of retrieved documents.
    
    Uses LLM to evaluate if each document is relevant
    to answering the query.
    """
    docs = state["retrieved_docs"]
    query = state["current_query"]
    
    if not docs:
        return {
            **state,
            "relevant_docs": [],
            "should_rewrite": True,
        }
    
    relevant_docs = []
    llm = get_llm()
    
    for doc in docs:
        try:
            prompt = DOC_GRADING_PROMPT.format(
                query=query,
                document=doc.page_content[:1500],  # Limit content length
            )
            response = await llm.ainvoke(prompt)
            
            # Parse JSON response
            try:
                # Extract JSON from response
                json_match = re.search(r'\{[^}]+\}', response.content)
                if json_match:
                    result = json.loads(json_match.group())
                    if result.get("relevant", False) and result.get("score", 0) >= settings.relevance_threshold:
                        relevant_docs.append(doc)
            except json.JSONDecodeError:
                # If parsing fails, include doc if response mentions "relevant"
                if "relevant" in response.content.lower() and "not relevant" not in response.content.lower():
                    relevant_docs.append(doc)
                    
        except Exception as e:
            print(f"Document grading failed: {e}")
            # On error, include the document to be safe
            relevant_docs.append(doc)
    
    # Decide if we should rewrite query
    should_rewrite = (
        len(relevant_docs) == 0 and 
        state["retry_count"] < settings.max_retries
    )
    
    return {
        **state,
        "relevant_docs": relevant_docs,
        "should_rewrite": should_rewrite,
    }


async def rewrite_query(state: GraphState) -> GraphState:
    """
    Rewrite the query for better retrieval.
    
    Called when initial retrieval doesn't find relevant documents.
    """
    try:
        llm = get_llm()
        prompt = QUERY_REWRITE_PROMPT.format(
            original_query=state["original_query"],
            current_query=state["current_query"],
        )
        response = await llm.ainvoke(prompt)
        new_query = response.content.strip()
        
        return {
            **state,
            "current_query": new_query,
            "retry_count": state["retry_count"] + 1,
            "should_rewrite": False,
        }
        
    except Exception as e:
        return {
            **state,
            "retry_count": state["retry_count"] + 1,
            "should_rewrite": False,
            "error": f"Query rewriting failed: {str(e)}",
        }


async def generate_answer(state: GraphState) -> GraphState:
    """
    Generate the final answer with citations.
    
    Uses the relevant documents to generate a response
    with proper inline citations.
    """
    docs = state["relevant_docs"]
    query = state["original_query"]
    
    # Handle case with no relevant documents
    if not docs:
        return {
            **state,
            "generation": "I couldn't find relevant information in the documents to answer your question. Please try rephrasing your question or uploading relevant documents.",
            "citations": [],
        }
    
    try:
        # Format context with metadata
        context = format_context_for_prompt(docs)
        
        llm = get_llm()
        prompt = ANSWER_GENERATION_PROMPT.format(
            context=context,
            query=query,
        )
        
        response = await llm.ainvoke(prompt)
        answer = response.content.strip()
        
        # Extract citations from the answer and document metadata
        citations = []
        for doc in docs:
            metadata = doc.metadata
            citation = Citation(
                document_name=metadata.get('source', 'unknown'),
                page_number=metadata.get('page'),
                chunk_id=metadata.get('chunk_id', 'unknown'),
            )
            citations.append(citation)
        
        return {
            **state,
            "generation": answer,
            "citations": citations,
        }
        
    except Exception as e:
        return {
            **state,
            "generation": f"An error occurred while generating the answer: {str(e)}",
            "citations": [],
            "error": str(e),
        }


def should_retry_retrieval(state: GraphState) -> str:
    """
    Determine the next step after document grading.
    
    Returns:
        "rewrite" if query should be rewritten
        "generate" if we should proceed to answer generation
    """
    if state.get("should_rewrite", False):
        return "rewrite"
    return "generate"
