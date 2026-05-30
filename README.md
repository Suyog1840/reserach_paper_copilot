# Research Copilot 🔬

A production-grade multi-agent AI platform for research paper analysis, literature review generation, and research gap identification.

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 14 (App Router), TypeScript, Tailwind CSS, shadcn/ui |
| Backend | FastAPI, Python 3.12+ |
| Database | PostgreSQL 16 (Docker) |
| Vector DB | FAISS (Phase 3) |
| LLM | Google Gemini 1.5 Flash |
| Embeddings | BAAI/bge-small-en-v1.5 (Phase 3) |
| Agents | LangGraph (Phase 8) |

## Prerequisites

- Docker Desktop (for PostgreSQL)
- Python 3.12+
- Node.js 20+
- A Google Gemini API key

## Quick Start

### 1. Start PostgreSQL

```bash
docker-compose up -d
```

### 2. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv .venv
.venv\Scripts\activate      # Windows
# source .venv/bin/activate  # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Copy and fill in environment variables
copy .env.example .env
# Edit .env — set your GEMINI_API_KEY

# Run database migrations
alembic upgrade head

# Start the API server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API docs: http://localhost:8000/docs

### 3. Frontend Setup

```bash
cd frontend

npm install
cp .env.local.example .env.local

npm run dev
```

App: http://localhost:3000

## Project Structure

```
Research_Copilot/
├── backend/          # FastAPI application
│   ├── app/
│   │   ├── agents/   # AI agent modules
│   │   ├── api/      # Route handlers
│   │   ├── core/     # Config, logging, exceptions
│   │   ├── database/ # Models, schemas, connection
│   │   ├── rag/      # Chunking, embeddings, FAISS
│   │   ├── repositories/  # DB query layer
│   │   └── services/ # PDF parsing, storage
│   ├── alembic/      # Database migrations
│   └── uploads/      # Uploaded PDFs (gitignored)
├── frontend/         # Next.js application
├── docker-compose.yml
└── README.md
```

## Development Phases

| Phase | Feature | Status |
|---|---|---|
| 1 | Infrastructure, DB, PDF Upload | ✅ Current |
| 2 | Metadata Extraction | 🔜 |
| 3 | RAG Pipeline | 🔜 |
| 4 | Paper Chat | 🔜 |
| 5 | Cross-Paper Chat | 🔜 |
| 6 | Gap Analysis | 🔜 |
| 7 | Literature Review | 🔜 |
| 8 | LangGraph Orchestration | 🔜 |
