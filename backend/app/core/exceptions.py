"""
Custom exception types and FastAPI exception handlers.

Hierarchy:
    AppException (base)
    ├── NotFoundException (404)
    ├── BadRequestException (400)
    ├── ConflictException (409)
    └── ServiceException (500)
"""
from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse


# ── Base Exception ────────────────────────────────────────────────────────────


class AppException(Exception):
    """Base class for all application exceptions."""

    def __init__(
        self,
        status_code: int,
        message: str,
        detail: str | None = None,
    ) -> None:
        self.status_code = status_code
        self.message = message
        self.detail = detail
        super().__init__(message)


# ── Concrete Exceptions ───────────────────────────────────────────────────────


class NotFoundException(AppException):
    def __init__(self, resource: str, resource_id: str | None = None) -> None:
        detail = f"{resource} with id '{resource_id}' does not exist" if resource_id else None
        super().__init__(status_code=404, message=f"{resource} not found", detail=detail)


class BadRequestException(AppException):
    def __init__(self, message: str, detail: str | None = None) -> None:
        super().__init__(status_code=400, message=message, detail=detail)


class ConflictException(AppException):
    def __init__(self, message: str, detail: str | None = None) -> None:
        super().__init__(status_code=409, message=message, detail=detail)


class ServiceException(AppException):
    """Used when an external service (LLM, storage) fails."""

    def __init__(self, service: str, detail: str | None = None) -> None:
        super().__init__(
            status_code=500,
            message=f"{service} service error",
            detail=detail,
        )


# ── FastAPI Exception Handler ─────────────────────────────────────────────────


async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.message,
            "detail": exc.detail,
            "path": str(request.url.path),
        },
    )
