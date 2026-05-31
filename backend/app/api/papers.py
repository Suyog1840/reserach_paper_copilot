"""
Paper upload and status endpoints.

Routes:
    POST  /api/v1/projects/{project_id}/papers/              — upload PDFs (multi)
    GET   /api/v1/projects/{project_id}/papers/              — list papers
    GET   /api/v1/projects/{project_id}/papers/{paper_id}    — get paper detail
    GET   /api/v1/projects/{project_id}/papers/{paper_id}/status — poll status
    DELETE /api/v1/projects/{project_id}/papers/{paper_id}   — delete paper

Background task lifecycle:
    uploaded → processing → ready | failed
"""
from __future__ import annotations

import uuid
from pathlib import Path

from app.database.models import Paper

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile, status

from app.api.deps import (
    get_metadata_extractor,
    get_paper_repo,
    get_pdf_parser,
    get_project_repo,
    get_storage_service,
)
from app.core.logging import get_logger
from app.database.connection import AsyncSessionLocal
from app.database.schemas import (
    ArxivDiscoveredPaper,
    ArxivImportPayload,
    PaperDetailResponse,
    PaperResponse,
    PaperStatusResponse,
)
from app.repositories.paper_repository import PaperRepository
from app.repositories.project_repository import ProjectRepository
from app.services.metadata_extractor import MetadataExtractorService
from app.services.pdf_parser import PDFParser
from app.services.storage_service import StorageService

logger = get_logger(__name__)

router = APIRouter(
    prefix="/projects/{project_id}/papers",
    tags=["Papers"],
)

_ALLOWED_CONTENT_TYPES = {"application/pdf", "application/x-pdf"}


# ── Background task ────────────────────────────────────────────────────────────


async def _chunk_and_index_paper(paper: Paper, db: AsyncSessionLocal) -> None:
    from app.rag.chunker import Chunker
    from app.rag.embeddings import GeminiEmbeddingService
    from app.rag.faiss_store import FAISSStore
    from app.database.models import PaperChunk
    from sqlalchemy import delete

    if not paper.raw_text:
        logger.warning("chunk_and_index_no_text", paper_id=str(paper.id))
        return

    logger.info("chunking_started", paper_id=str(paper.id))
    chunker = Chunker()
    chunks = chunker.split_text(paper.raw_text)

    if not chunks:
        logger.warning("chunking_no_chunks_generated", paper_id=str(paper.id))
        return

    logger.info("embeddings_generation_started", paper_id=str(paper.id), count=len(chunks))
    embedding_service = GeminiEmbeddingService()
    embeddings = await embedding_service.embed_documents(chunks)

    # Delete existing chunks for this paper (supports reprocessing)
    await db.execute(delete(PaperChunk).where(PaperChunk.paper_id == paper.id))

    for idx, chunk_text in enumerate(chunks):
        db_chunk = PaperChunk(
            paper_id=paper.id,
            chunk_index=idx,
            chunk_text=chunk_text,
            token_count=len(chunk_text.split()),  # basic token count heuristic
        )
        db.add(db_chunk)

    # Save to local FAISS index
    store = FAISSStore(paper.project_id)
    store.remove_paper(paper.id)
    store.add_chunks(paper.id, chunks, embeddings)

    await db.commit()
    logger.info("chunking_and_indexing_complete", paper_id=str(paper.id))


async def _extract_and_store_text(paper_id: uuid.UUID, pdf_abs_path: str) -> None:
    """
    Background task: parse PDF text and update the paper record.

    Creates its own DB session — the request session is already closed
    by the time this runs.
    """
    async with AsyncSessionLocal() as db:
        repo = PaperRepository(db)
        parser = PDFParser()
        try:
            paper = await repo.get_by_id(paper_id)
            if not paper:
                logger.warning("bg_task_paper_not_found", paper_id=str(paper_id))
                return

            logger.info("bg_task_started", paper_id=str(paper_id))
            await repo.update_fields(paper, status="processing")

            # Re-fetch after commit to get fresh state
            paper = await repo.get_by_id(paper_id)
            if not paper:
                return

            raw_text = parser.extract_text(Path(pdf_abs_path))
            await repo.update_fields(paper, raw_text=raw_text)

            # Trigger Metadata Extraction automatically in the background
            paper = await repo.get_by_id(paper_id)
            if paper:
                extractor = MetadataExtractorService(db)
                await extractor.extract_and_save(paper)

            # Trigger Chunking and Ingestion
            paper = await repo.get_by_id(paper_id)
            if paper:
                await _chunk_and_index_paper(paper, db)

            # Trigger Summary Generation automatically in the background
            paper = await repo.get_by_id(paper_id)
            if paper:
                from app.services.summary_generator import SummaryGeneratorService
                summarizer = SummaryGeneratorService(db)
                await summarizer.generate_and_save(paper)

            # Reload and update final status
            paper = await repo.get_by_id(paper_id)
            if paper:
                await repo.update_fields(paper, status="ready")

            logger.info("bg_task_complete", paper_id=str(paper_id))

        except Exception as exc:
            logger.error("bg_task_failed", paper_id=str(paper_id), error=str(exc))
            try:
                paper = await repo.get_by_id(paper_id)
                if paper:
                    await repo.update_fields(paper, status="failed")
            except Exception:
                pass  # Best-effort status update


async def _download_and_process_arxiv_paper(
    project_id: uuid.UUID,
    paper_id: uuid.UUID,
    pdf_url: str,
    title: str,
    authors: list[str],
    year: int | None,
) -> None:
    """
    Background task: download PDF from arXiv, save to disk, and parse/index.
    """
    from app.services.pdf_parser import PDFParser
    from app.services.metadata_extractor import MetadataExtractorService
    import httpx

    async with AsyncSessionLocal() as db:
        repo = PaperRepository(db)
        try:
            paper = await repo.get_by_id(paper_id)
            if not paper:
                logger.warning("arxiv_download_paper_not_found", paper_id=str(paper_id))
                return

            await repo.update_fields(paper, status="processing")

            # Re-fetch fresh state
            paper = await repo.get_by_id(paper_id)
            if not paper:
                return

            # Download PDF from arXiv
            logger.info("arxiv_downloading_pdf", paper_id=str(paper_id), pdf_url=pdf_url)
            async with httpx.AsyncClient() as client:
                response = await client.get(pdf_url, follow_redirects=True, timeout=30.0)
                if response.status_code != 200:
                    raise Exception(f"Failed to download PDF: HTTP {response.status_code}")
                pdf_content = response.content

            # Save content using StorageService
            storage = StorageService()
            rel_path, abs_path = await storage.save_content(
                pdf_content, str(project_id), f"{paper_id}.pdf"
            )

            # Update DB with path and known metadata
            await repo.update_fields(
                paper,
                pdf_path=rel_path,
                title=title,
                authors=authors,
                year=year,
            )

            # Re-fetch for text parsing
            paper = await repo.get_by_id(paper_id)
            if not paper:
                return

            parser = PDFParser()
            raw_text = parser.extract_text(Path(abs_path))
            await repo.update_fields(paper, raw_text=raw_text)

            # Trigger Metadata Extraction
            paper = await repo.get_by_id(paper_id)
            if paper:
                extractor = MetadataExtractorService(db)
                await extractor.extract_and_save(paper)

            # Trigger Chunking and Indexing
            paper = await repo.get_by_id(paper_id)
            if paper:
                await _chunk_and_index_paper(paper, db)

            # Trigger Summary Generation
            paper = await repo.get_by_id(paper_id)
            if paper:
                from app.services.summary_generator import SummaryGeneratorService
                summarizer = SummaryGeneratorService(db)
                await summarizer.generate_and_save(paper)

            # Mark ready
            paper = await repo.get_by_id(paper_id)
            if paper:
                await repo.update_fields(paper, status="ready")

            logger.info("arxiv_download_and_process_complete", paper_id=str(paper_id))

        except Exception as exc:
            logger.error("arxiv_download_and_process_failed", paper_id=str(paper_id), error=str(exc))
            try:
                paper = await repo.get_by_id(paper_id)
                if paper:
                    await repo.update_fields(paper, status="failed")
            except Exception:
                pass


# ── Helpers ────────────────────────────────────────────────────────────────────


def _paper_to_response(paper) -> PaperResponse:
    return PaperResponse(
        id=paper.id,
        project_id=paper.project_id,
        title=paper.title,
        authors=paper.authors,
        year=paper.year,
        journal=paper.journal,
        conference=paper.conference,
        doi=paper.doi,
        pdf_path=paper.pdf_path,
        status=paper.status,
        created_at=paper.created_at,
    )


# ── Routes ─────────────────────────────────────────────────────────────────────


@router.post(
    "/",
    response_model=list[PaperResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Upload one or more PDF papers to a project",
)
async def upload_papers(
    project_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    files: list[UploadFile] = File(..., description="One or more PDF files"),
    project_repo: ProjectRepository = Depends(get_project_repo),
    paper_repo: PaperRepository = Depends(get_paper_repo),
    storage: StorageService = Depends(get_storage_service),
) -> list[PaperResponse]:
    # Verify project exists
    project = await project_repo.get_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found")

    if not files:
        raise HTTPException(status_code=400, detail="No files provided")

    created: list[PaperResponse] = []

    for file in files:
        # Validate content type
        if file.content_type not in _ALLOWED_CONTENT_TYPES:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"'{file.filename}' is not a PDF "
                    f"(received content_type='{file.content_type}')"
                ),
            )

        # Persist to disk
        rel_path, abs_path = await storage.save_upload(file, str(project_id))

        # Create DB record
        paper = await paper_repo.create(project_id=project_id, pdf_path=rel_path)

        # Enqueue background text extraction
        background_tasks.add_task(_extract_and_store_text, paper.id, str(abs_path))

        created.append(_paper_to_response(paper))

    return created


@router.get("/", response_model=list[PaperResponse], summary="List papers in a project")
async def list_papers(
    project_id: uuid.UUID,
    project_repo: ProjectRepository = Depends(get_project_repo),
    paper_repo: PaperRepository = Depends(get_paper_repo),
) -> list[PaperResponse]:
    project = await project_repo.get_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found")

    papers = await paper_repo.list_by_project(project_id)
    return [_paper_to_response(p) for p in papers]


# ── ArXiv Discovery Routes ───────────────────────────────────────────────────

@router.get(
    "/discover",
    response_model=list[ArxivDiscoveredPaper],
    summary="Search arXiv for papers on a given topic",
)
async def discover_papers(
    project_id: uuid.UUID,
    topic: str,
    project_repo: ProjectRepository = Depends(get_project_repo),
) -> list[ArxivDiscoveredPaper]:
    # Verify project exists
    project = await project_repo.get_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found")

    from app.services.arxiv_service import ArxivService
    papers = await ArxivService.search_papers(topic, max_results=30)
    return [ArxivDiscoveredPaper(**p) for p in papers]


@router.post(
    "/import-arxiv",
    response_model=list[PaperResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Batch import selected arXiv papers and download/process them in the background",
)
async def import_arxiv_papers(
    project_id: uuid.UUID,
    payload: ArxivImportPayload,
    background_tasks: BackgroundTasks,
    project_repo: ProjectRepository = Depends(get_project_repo),
    paper_repo: PaperRepository = Depends(get_paper_repo),
) -> list[PaperResponse]:
    # Verify project exists
    project = await project_repo.get_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found")

    if not payload.papers:
        raise HTTPException(status_code=400, detail="No papers selected for import")

    created_papers = []
    for p in payload.papers:
        # Create paper DB record first with placeholder pdf_path
        placeholder_path = f"pending/{uuid.uuid4().hex}.pdf"
        paper = await paper_repo.create(project_id=project_id, pdf_path=placeholder_path)
        
        # Enqueue downloading & processing background task
        background_tasks.add_task(
            _download_and_process_arxiv_paper,
            project_id,
            paper.id,
            p.pdf_url,
            p.title,
            p.authors,
            p.year
        )
        
        # Modify response properties to match what is being imported
        paper_res = _paper_to_response(paper)
        paper_res.title = p.title
        paper_res.authors = p.authors
        paper_res.year = p.year
        created_papers.append(paper_res)

    return created_papers


@router.get(
    "/{paper_id}",
    response_model=PaperDetailResponse,
    summary="Get paper with metadata and summary",
)
async def get_paper(
    project_id: uuid.UUID,
    paper_id: uuid.UUID,
    paper_repo: PaperRepository = Depends(get_paper_repo),
) -> PaperDetailResponse:
    paper = await paper_repo.get_by_id(paper_id)
    if not paper or paper.project_id != project_id:
        raise HTTPException(status_code=404, detail=f"Paper '{paper_id}' not found")

    return PaperDetailResponse(
        id=paper.id,
        project_id=paper.project_id,
        title=paper.title,
        authors=paper.authors,
        year=paper.year,
        journal=paper.journal,
        conference=paper.conference,
        doi=paper.doi,
        pdf_path=paper.pdf_path,
        status=paper.status,
        created_at=paper.created_at,
        metadata=paper.paper_metadata,
        summary=paper.summary,
    )


@router.get(
    "/{paper_id}/status",
    response_model=PaperStatusResponse,
    summary="Poll processing status of a paper",
)
async def get_paper_status(
    project_id: uuid.UUID,
    paper_id: uuid.UUID,
    paper_repo: PaperRepository = Depends(get_paper_repo),
) -> PaperStatusResponse:
    paper = await paper_repo.get_by_id(paper_id)
    if not paper or paper.project_id != project_id:
        raise HTTPException(status_code=404, detail=f"Paper '{paper_id}' not found")
    return PaperStatusResponse(paper_id=paper.id, status=paper.status)


@router.delete(
    "/{paper_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a paper and its stored PDF",
)
async def delete_paper(
    project_id: uuid.UUID,
    paper_id: uuid.UUID,
    paper_repo: PaperRepository = Depends(get_paper_repo),
    storage: StorageService = Depends(get_storage_service),
) -> None:
    paper = await paper_repo.get_by_id(paper_id)
    if not paper or paper.project_id != project_id:
        raise HTTPException(status_code=404, detail=f"Paper '{paper_id}' not found")

    # Remove PDF from disk
    storage.delete_file(paper.pdf_path)

    # Remove from FAISS index
    from app.rag.faiss_store import FAISSStore
    try:
        store = FAISSStore(paper.project_id)
        store.remove_paper(paper.id)
    except Exception as exc:
        logger.warning("failed_to_remove_from_faiss_index", error=str(exc))

    # Remove DB record (cascades chunks, metadata, summary)
    await paper_repo.delete(paper)


@router.post(
    "/{paper_id}/extract-metadata",
    response_model=PaperDetailResponse,
    summary="Manually trigger metadata extraction for a paper",
)
async def extract_metadata(
    project_id: uuid.UUID,
    paper_id: uuid.UUID,
    paper_repo: PaperRepository = Depends(get_paper_repo),
    extractor: MetadataExtractorService = Depends(get_metadata_extractor),
) -> PaperDetailResponse:
    paper = await paper_repo.get_by_id(paper_id)
    if not paper or paper.project_id != project_id:
        raise HTTPException(status_code=404, detail=f"Paper '{paper_id}' not found")

    if not paper.raw_text:
        raise HTTPException(
            status_code=400,
            detail="Paper has no extracted text. Please parse PDF first.",
        )

    success = await extractor.extract_and_save(paper)
    if not success:
        raise HTTPException(
            status_code=500,
            detail="Metadata extraction failed. Please check Gemini API configuration.",
        )

    # Eagerly load the paper details again
    updated_paper = await paper_repo.get_by_id(paper_id)
    if not updated_paper:
        raise HTTPException(status_code=404, detail="Paper not found after update")

    return PaperDetailResponse(
        id=updated_paper.id,
        project_id=updated_paper.project_id,
        title=updated_paper.title,
        authors=updated_paper.authors,
        year=updated_paper.year,
        journal=updated_paper.journal,
        conference=updated_paper.conference,
        doi=updated_paper.doi,
        pdf_path=updated_paper.pdf_path,
        status=updated_paper.status,
        created_at=updated_paper.created_at,
        metadata=updated_paper.paper_metadata,
        summary=updated_paper.summary,
    )


