"""
FastAPI main application entry point.
Configures CORS, routes, and startup events.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.api.routes import router
from app.vectorstore.faiss_store import get_vector_store


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.
    
    Handles startup and shutdown events.
    """
    # Startup
    print(f"Starting {settings.app_name}...")
    
    # Ensure directories exist
    try:
        settings.ensure_directories()
        print("Directories initialized")
    except Exception as e:
        print(f"Warning: Could not initialize directories: {e}")
    
    # Skip vector store loading during startup to avoid blocking
    # It will be initialized lazily on first use
    print("Vector store will be initialized on first use")
    
    print("Application startup complete!")
    
    yield
    
    # Shutdown
    print("Shutting down...")


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    description="Production-grade Agentic RAG system with LangGraph, FAISS, and multi-document support",
    version="1.0.0",
    lifespan=lifespan,
)


# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Include API routes
app.include_router(router)


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": settings.app_name,
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/health",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
