"""
FastAPI application entrypoint.

Startup sequence:
  1. Logging configured
  2. Upload / FAISS directories ensured
  3. Routers mounted
  4. CORS middleware applied
  5. Exception handlers registered
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import chat, papers, projects, analysis
from app.core.config import get_settings
from app.core.exceptions import AppException, app_exception_handler
from app.core.logging import setup_logging

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Handle startup and shutdown events."""
    # ── Startup ────────────────────────────────────────────────────────────────
    setup_logging(debug=settings.debug)

    # Ensure runtime directories exist
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    settings.faiss_path.mkdir(parents=True, exist_ok=True)

    yield

    # ── Shutdown ───────────────────────────────────────────────────────────────
    # Dispose DB engine pool
    from app.database.connection import engine
    await engine.dispose()


# ── Application ────────────────────────────────────────────────────────────────

app = FastAPI(
    title="Research Copilot API",
    description=(
        "Multi-agent AI platform for research paper analysis, "
        "gap identification, and literature review generation."
    ),
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ── Middleware ─────────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Exception handlers ─────────────────────────────────────────────────────────

app.add_exception_handler(AppException, app_exception_handler)  # type: ignore[arg-type]

# ── Routers ────────────────────────────────────────────────────────────────────

app.include_router(projects.router, prefix=settings.api_prefix)
app.include_router(papers.router, prefix=settings.api_prefix)
app.include_router(chat.router, prefix=settings.api_prefix)
app.include_router(analysis.router, prefix=settings.api_prefix)


# ── Health check ───────────────────────────────────────────────────────────────

@app.get("/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    return {"status": "ok", "version": "0.1.0", "env": settings.app_env}
