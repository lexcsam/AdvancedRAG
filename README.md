# Advanced RAG System

A production-grade Agentic Retrieval-Augmented Generation (RAG) system built with LangGraph, FastAPI, Next.js, and FAISS.

## 🌟 Features

- **Multi-Document Support**: Upload and query PDF, Markdown, and TXT documents
- **Agentic RAG with LangGraph**: Self-correcting pipeline with query transformation, document grading, and automatic query rewriting
- **Inline Citations**: Responses include citations formatted as `(Document Name, Page Number, Chunk ID)`
- **Persistent Vector Store**: FAISS index persisted to disk for production use
- **Multiple LLM Providers**: Support for OpenAI, Anthropic, and Google AI
- **Modern UI**: Beautiful dark-themed interface with glassmorphism design

## 📁 Project Structure

```
AdvancedRAG/
├── backend/                    # FastAPI Backend
│   ├── app/
│   │   ├── main.py            # FastAPI application
│   │   ├── config.py          # Configuration management
│   │   ├── models.py          # Pydantic schemas
│   │   ├── api/
│   │   │   └── routes.py      # API endpoints
│   │   ├── rag/
│   │   │   ├── graph.py       # LangGraph workflow
│   │   │   ├── nodes.py       # Graph node implementations
│   │   │   ├── state.py       # Graph state definitions
│   │   │   └── prompts.py     # LLM prompts
│   │   ├── ingestion/
│   │   │   ├── loader.py      # Document loaders
│   │   │   ├── splitter.py    # Text splitting
│   │   │   └── embeddings.py  # Embedding generation
│   │   └── vectorstore/
│   │       └── faiss_store.py # FAISS with persistence
│   ├── requirements.txt
│   └── .env.example
│
└── frontend/                   # Next.js Frontend
    ├── app/
    │   ├── page.tsx           # Chat interface
    │   ├── upload/page.tsx    # Document upload
    │   └── settings/page.tsx  # API key settings
    ├── lib/
    │   └── api.ts             # API client
    └── package.json
```

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- An API key from OpenAI, Anthropic, or Google AI

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Configure environment
copy .env.example .env
# Edit .env and add your API key

# Start server
uvicorn app.main:app --reload --port 8000
```

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

Visit `http://localhost:3000` to access the application.

## 📖 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/upload` | POST | Upload documents (multipart/form-data) |
| `/api/documents` | GET | List indexed documents |
| `/api/documents` | DELETE | Clear all documents |
| `/api/chat` | POST | Submit a query |
| `/api/chat/stream` | POST | Stream response (SSE) |
| `/api/settings` | GET | Get current settings |
| `/api/settings` | POST | Update settings |
| `/api/settings/test` | POST | Test LLM connection |
| `/api/health` | GET | Health check |

## 🔧 Configuration

Environment variables (in `.env`):

| Variable | Description | Default |
|----------|-------------|---------|
| `LLM_PROVIDER` | LLM provider (openai/anthropic/google) | openai |
| `OPENAI_API_KEY` | OpenAI API key | - |
| `ANTHROPIC_API_KEY` | Anthropic API key | - |
| `GOOGLE_API_KEY` | Google AI API key | - |
| `CHUNK_SIZE` | Text chunk size | 1000 |
| `CHUNK_OVERLAP` | Chunk overlap | 200 |
| `RETRIEVAL_TOP_K` | Number of docs to retrieve | 5 |

## 🤖 RAG Workflow

The system implements a **Corrective RAG** pattern using LangGraph:

```
┌─────────────────┐
│ Query Transform │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│    Retrieval    │◄──────┐
└────────┬────────┘       │
         │                │
         ▼                │
┌─────────────────┐       │
│ Grade Documents │       │
└────────┬────────┘       │
         │                │
    ┌────┴────┐           │
    │         │           │
    ▼         ▼           │
Relevant?  Not Relevant   │
    │         │           │
    ▼         ▼           │
Generate  ┌───────────┐   │
Answer    │  Rewrite  │───┘
    │     │   Query   │
    ▼     └───────────┘
  Done
```

## 📝 Citation Format

Responses include inline citations in the format:

```
(Document Name, Page Number, Chunk ID)
```

Example response:
> The quarterly revenue increased by 15% (financial_report.pdf, Page 3, a1b2c3d4).

## 🛠 Tech Stack

- **Backend**: FastAPI, LangGraph, LangChain, FAISS
- **Frontend**: Next.js 14, TypeScript, Tailwind CSS
- **LLM Providers**: OpenAI, Anthropic, Google AI
- **Vector Store**: FAISS with disk persistence

## 📄 License

MIT
