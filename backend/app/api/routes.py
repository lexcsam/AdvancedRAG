"""
FastAPI API routes for the RAG application.
Handles document upload, chat/query, and settings management.
"""

import os
import json
from typing import Optional
from datetime import datetime

from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
import aiofiles

from app.config import settings
from app.models import (
    ChatRequest, ChatResponse,
    UploadResponse, BatchUploadResponse,
    SettingsUpdate, SettingsResponse,
    DocumentInfo, Citation,
)
from app.ingestion.loader import load_document
from app.ingestion.splitter import split_documents
from app.vectorstore.faiss_store import get_vector_store
from app.rag.graph import run_rag_query, run_rag_query_streaming


router = APIRouter(prefix="/api", tags=["RAG API"])


# ============== Document Upload ==============

@router.post("/upload", response_model=BatchUploadResponse)
async def upload_documents(
    files: list[UploadFile] = File(...),
    background_tasks: BackgroundTasks = None,
):
    """
    Upload and index multiple documents.
    
    Supports PDF, Markdown (.md), and Text (.txt) files.
    Documents are processed, chunked, embedded, and indexed into FAISS.
    """
    # Check if API key is configured before processing
    api_key = settings.get_active_api_key()
    if not api_key:
        raise HTTPException(
            status_code=400,
            detail=f"No API key configured for {settings.llm_provider}. Please configure your API key in Settings first."
        )
    
    settings.ensure_directories()
    
    results = []
    successful = 0
    failed = 0
    
    for file in files:
        try:
            # Validate file type
            filename = file.filename or "unknown"
            ext = os.path.splitext(filename)[1].lower()
            
            if ext not in [".pdf", ".md", ".markdown", ".txt", ".text"]:
                results.append(UploadResponse(
                    filename=filename,
                    status="error",
                    message=f"Unsupported file type: {ext}",
                ))
                failed += 1
                continue
            
            # Save file temporarily
            file_path = os.path.join(settings.upload_dir, filename)
            
            async with aiofiles.open(file_path, 'wb') as f:
                content = await file.read()
                await f.write(content)
            
            # Load and process document
            docs = load_document(file_path)
            chunks = split_documents(docs)
            
            # Add to vector store
            vector_store = get_vector_store()
            await vector_store.add_documents(chunks)
            
            results.append(UploadResponse(
                filename=filename,
                status="success",
                message=f"Successfully indexed {len(chunks)} chunks",
                chunks_created=len(chunks),
            ))
            successful += 1
            
        except Exception as e:
            results.append(UploadResponse(
                filename=file.filename or "unknown",
                status="error",
                message=str(e),
            ))
            failed += 1
    
    return BatchUploadResponse(
        total_files=len(files),
        successful=successful,
        failed=failed,
        results=results,
    )


@router.get("/documents")
async def list_documents():
    """
    List all indexed documents.
    """
    vector_store = get_vector_store()
    sources = vector_store.get_document_sources()
    stats = vector_store.get_stats()
    
    return {
        "documents": sources,
        "total_chunks": stats["total_vectors"],
        "unique_documents": stats["unique_sources"],
    }


@router.delete("/documents")
async def clear_documents():
    """
    Clear all indexed documents from the vector store.
    """
    vector_store = get_vector_store()
    vector_store.clear()
    
    return {"message": "All documents cleared", "status": "success"}


# ============== Chat / Query ==============

@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Submit a query and get a response with citations.
    
    The query goes through the full RAG pipeline:
    1. Query transformation
    2. Document retrieval
    3. Relevance grading
    4. Conditionally: Query rewriting + retry
    5. Answer generation with inline citations
    """
    # Validate API key is configured
    api_key = settings.get_active_api_key()
    if not api_key:
        raise HTTPException(
            status_code=400,
            detail=f"No API key configured for {settings.llm_provider}. Please configure your API key in Settings first."
        )
    
    try:
        result = await run_rag_query(request.message)
        
        if result.get("error"):
            raise HTTPException(status_code=500, detail=result["error"])
        
        # Convert citations to response model
        citations = [
            Citation(
                document_name=c.get("document_name", "unknown"),
                page_number=c.get("page_number"),
                chunk_id=c.get("chunk_id", "unknown"),
            )
            for c in result.get("citations", [])
        ]
        
        return ChatResponse(
            answer=result["answer"],
            citations=citations,
            sources_used=result.get("sources_used", 0),
            query_rewritten=result.get("query_rewritten", False),
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """
    Submit a query and get a streaming response.
    
    Returns Server-Sent Events (SSE) with response chunks.
    """
    async def generate():
        try:
            async for chunk in run_rag_query_streaming(request.message):
                yield f"data: {json.dumps(chunk)}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'content': str(e)})}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


# ============== Settings ==============

@router.get("/settings", response_model=SettingsResponse)
async def get_settings():
    """
    Get current application settings.
    
    API keys are masked for security.
    """
    return SettingsResponse(
        llm_provider=settings.llm_provider,
        openai_api_key_set=bool(settings.openai_api_key),
        anthropic_api_key_set=bool(settings.anthropic_api_key),
        google_api_key_set=bool(settings.google_api_key),
        openai_model=settings.openai_model,
        anthropic_model=settings.anthropic_model,
        google_model=settings.google_model,
    )


@router.post("/settings", response_model=SettingsResponse)
async def update_settings(update: SettingsUpdate):
    """
    Update application settings.
    
    Allows changing LLM provider, API keys, and model selections.
    Settings are persisted in environment.
    """
    # Update settings in memory
    if update.llm_provider:
        settings.llm_provider = update.llm_provider
    
    if update.openai_api_key:
        settings.openai_api_key = update.openai_api_key
        os.environ["OPENAI_API_KEY"] = update.openai_api_key
    
    if update.anthropic_api_key:
        settings.anthropic_api_key = update.anthropic_api_key
        os.environ["ANTHROPIC_API_KEY"] = update.anthropic_api_key
    
    if update.google_api_key:
        settings.google_api_key = update.google_api_key
        os.environ["GOOGLE_API_KEY"] = update.google_api_key
    
    if update.openai_model:
        settings.openai_model = update.openai_model
    
    if update.anthropic_model:
        settings.anthropic_model = update.anthropic_model
    
    if update.google_model:
        settings.google_model = update.google_model
    
    return await get_settings()


@router.post("/settings/test")
async def test_connection():
    """
    Test the LLM connection with current settings.
    """
    try:
        from app.rag.nodes import get_llm
        
        llm = get_llm()
        response = await llm.ainvoke("Say 'Connection successful!' in exactly those words.")
        
        return {
            "status": "success",
            "provider": settings.llm_provider,
            "model": settings.get_active_model(),
            "message": "Connection successful",
        }
        
    except Exception as e:
        return {
            "status": "error",
            "provider": settings.llm_provider,
            "message": str(e),
        }


# ============== Health Check ==============

@router.get("/health")
async def health_check():
    """
    Health check endpoint.
    """
    vector_store = get_vector_store()
    stats = vector_store.get_stats()
    
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "vector_store": stats,
        "llm_provider": settings.llm_provider,
        "api_key_configured": bool(settings.get_active_api_key()),
    }
