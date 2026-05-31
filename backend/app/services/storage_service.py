"""
Abstracted file storage service.

Current implementation: local filesystem under settings.upload_path/
Future implementation: swap LocalStorageService for S3StorageService
without changing any callers — both implement StorageService protocol.
"""
from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import UploadFile

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


class StorageService:
    """
    Local filesystem storage.
    Files are stored at: uploads/<project_id>/<uuid><ext>
    """

    def __init__(self) -> None:
        self.base_path = settings.upload_path
        self.base_path.mkdir(parents=True, exist_ok=True)

    async def save_upload(
        self, file: UploadFile, project_id: str
    ) -> tuple[str, Path]:
        """
        Persist an uploaded file to disk.

        Returns:
            (relative_path, absolute_path)
            relative_path is stored in the DB; absolute_path is used immediately
            for background processing.
        """
        project_dir = self.base_path / project_id
        project_dir.mkdir(parents=True, exist_ok=True)

        file_id = uuid.uuid4().hex
        suffix = Path(file.filename or "upload.pdf").suffix or ".pdf"
        filename = f"{file_id}{suffix}"
        abs_path = project_dir / filename
        rel_path = f"{project_id}/{filename}"

        content = await file.read()
        abs_path.write_bytes(content)

        logger.info(
            "file_saved",
            relative_path=rel_path,
            size_bytes=len(content),
        )
        return rel_path, abs_path

    async def save_content(
        self, content: bytes, project_id: str, filename_hint: str = "paper.pdf"
    ) -> tuple[str, Path]:
        """
        Persist raw bytes (e.g. downloaded from arXiv) to disk.

        Returns:
            (relative_path, absolute_path)
        """
        project_dir = self.base_path / project_id
        project_dir.mkdir(parents=True, exist_ok=True)

        file_id = uuid.uuid4().hex
        suffix = Path(filename_hint).suffix or ".pdf"
        filename = f"{file_id}{suffix}"
        abs_path = project_dir / filename
        rel_path = f"{project_id}/{filename}"

        abs_path.write_bytes(content)

        logger.info(
            "file_saved_from_bytes",
            relative_path=rel_path,
            size_bytes=len(content),
        )
        return rel_path, abs_path

    def get_absolute_path(self, relative_path: str) -> Path:
        """Resolve a stored relative path back to an absolute filesystem path."""
        return self.base_path / relative_path

    def delete_file(self, relative_path: str) -> None:
        abs_path = self.base_path / relative_path
        if abs_path.exists():
            abs_path.unlink()
            logger.info("file_deleted", relative_path=relative_path)
