"""File read/write API routes."""

import logging
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app.config import settings
from app.utils.path_safety import resolve_safe_path, validate_file_size, is_text_file, PathSecurityError
from app.utils.file_filters import get_language

logger = logging.getLogger("mini-cursor.files")
router = APIRouter()


# ── Request / Response Models ───────────────────────────────
class FileContentResponse(BaseModel):
    """Response containing file content and metadata."""
    path: str
    content: str
    language: str
    size_bytes: int
    encoding: str = "utf-8"


class WriteFileRequest(BaseModel):
    """Request body for writing/updating a file."""
    path: str = Field(..., description="Relative path within the project")
    content: str = Field(..., description="File content to write")


class WriteFileResponse(BaseModel):
    """Response after writing a file."""
    path: str
    size_bytes: int
    message: str = "File saved successfully"


# ── Routes ──────────────────────────────────────────────────
@router.get("/{project_id}/files")
async def read_file(
    project_id: str,
    path: str,
    request: Request,
) -> FileContentResponse:
    """Read a file's content from a project.

    Args:
        project_id: The project identifier.
        path: Relative path to the file within the project.
    """
    store = request.app.state.project_store
    record = store.get_project(project_id)
    if not record:
        raise HTTPException(404, f"Project not found: {project_id}")

    project_root = Path(record.local_path)

    try:
        safe_path = resolve_safe_path(project_root, path)
    except PathSecurityError as e:
        raise HTTPException(403, str(e))

    if not safe_path.exists():
        raise HTTPException(404, f"File not found: {path}")

    if not safe_path.is_file():
        raise HTTPException(400, f"Not a file: {path}")

    try:
        validate_file_size(safe_path, max_kb=settings.max_file_size_kb)
    except PathSecurityError as e:
        raise HTTPException(413, str(e))

    if not is_text_file(safe_path):
        raise HTTPException(415, f"Binary file not supported: {path}")

    try:
        content = safe_path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        # Fallback: try latin-1
        content = safe_path.read_text(encoding="latin-1")

    return FileContentResponse(
        path=path,
        content=content,
        language=get_language(safe_path),
        size_bytes=safe_path.stat().st_size,
    )


@router.put("/{project_id}/files", response_model=WriteFileResponse)
async def write_file(
    project_id: str,
    req: WriteFileRequest,
    request: Request,
):
    """Write content to a file in a project.

    Creates the file if it doesn't exist. Creates parent directories as needed.
    """
    store = request.app.state.project_store
    record = store.get_project(project_id)
    if not record:
        raise HTTPException(404, f"Project not found: {project_id}")

    project_root = Path(record.local_path)

    try:
        safe_path = resolve_safe_path(project_root, req.path)
    except PathSecurityError as e:
        raise HTTPException(403, str(e))

    # Create parent dirs if needed
    safe_path.parent.mkdir(parents=True, exist_ok=True)

    # Check content size before writing
    content_kb = len(req.content.encode("utf-8")) / 1024
    if content_kb > settings.max_file_size_kb:
        raise HTTPException(413, f"Content too large: {content_kb:.1f}KB exceeds {settings.max_file_size_kb}KB limit")

    safe_path.write_text(req.content, encoding="utf-8")
    size = safe_path.stat().st_size

    logger.info(f"Wrote {size} bytes to {req.path} in project {project_id}")

    return WriteFileResponse(
        path=req.path,
        size_bytes=size,
    )
