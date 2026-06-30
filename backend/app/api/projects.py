"""Project management API routes."""

import logging
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app.utils.file_filters import walk_project, get_language, should_ignore_dir

logger = logging.getLogger("mini-cursor.projects")
router = APIRouter()


# ── Request / Response Models ───────────────────────────────
class CreateProjectRequest(BaseModel):
    """Request body for creating a project."""
    name: str = Field(..., min_length=1, max_length=100, description="Project display name")
    local_path: str = Field(..., description="Absolute path to the local project directory")


class ProjectResponse(BaseModel):
    """Response body for a project."""
    id: str
    name: str
    local_path: str
    status: str
    indexed_at: Optional[str] = None
    created_at: str
    updated_at: str
    file_count: int = 0
    chunk_count: int = 0


class FileTreeNode(BaseModel):
    """A node in the file tree."""
    name: str
    path: str  # relative to project root
    type: str  # "file" or "directory"
    language: Optional[str] = None
    children: Optional[list["FileTreeNode"]] = None


# ── Routes ──────────────────────────────────────────────────
@router.post("", response_model=ProjectResponse, status_code=201)
async def create_project(req: CreateProjectRequest, request: Request):
    """Register a local project directory.

    The directory must already exist on the host filesystem.
    """
    store = request.app.state.project_store
    project_path = Path(req.local_path)

    if not project_path.exists():
        try:
            project_path.mkdir(parents=True, exist_ok=True)
            logger.info(f"Auto-created project directory: {project_path}")
        except Exception as e:
            raise HTTPException(400, f"Could not create directory: {str(e)}")
    elif not project_path.is_dir():
        raise HTTPException(400, f"Path is not a directory: {req.local_path}")

    # Check if already registered
    existing = store.get_project_by_path(req.local_path)
    if existing:
        return ProjectResponse(**existing.__dict__)

    record = store.create_project(req.name, req.local_path)
    logger.info(f"Created project '{record.name}' (id={record.id}) at {record.local_path}")
    return ProjectResponse(**record.__dict__)


@router.get("", response_model=list[ProjectResponse])
async def list_projects(request: Request):
    """List all registered projects."""
    store = request.app.state.project_store
    records = store.list_projects()
    return [ProjectResponse(**r.__dict__) for r in records]


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: str, request: Request):
    """Get project details by ID."""
    store = request.app.state.project_store
    record = store.get_project(project_id)
    if not record:
        raise HTTPException(404, f"Project not found: {project_id}")
    return ProjectResponse(**record.__dict__)


@router.get("/{project_id}/tree", response_model=list[FileTreeNode])
async def get_file_tree(project_id: str, request: Request):
    """Get the file tree for a project.

    Returns a flat-then-nested tree structure suitable for a sidebar file explorer.
    """
    store = request.app.state.project_store
    record = store.get_project(project_id)
    if not record:
        raise HTTPException(404, f"Project not found: {project_id}")

    project_path = Path(record.local_path)
    if not project_path.exists():
        raise HTTPException(410, "Project directory no longer exists on disk")

    tree = _build_tree(project_path)
    return tree


@router.delete("/{project_id}", status_code=204)
async def delete_project(project_id: str, request: Request):
    """Unregister a project (does NOT delete files on disk)."""
    store = request.app.state.project_store
    deleted = store.delete_project(project_id)
    if not deleted:
        raise HTTPException(404, f"Project not found: {project_id}")
    logger.info(f"Deleted project {project_id}")


# ── Helpers ─────────────────────────────────────────────────
def _build_tree(root: Path, rel_prefix: str = "") -> list[FileTreeNode]:
    """Recursively build a file tree from a directory.

    Returns a list of FileTreeNode objects representing the top-level contents.
    """
    nodes = []

    # Sort: directories first, then files, both alphabetically
    entries = sorted(root.iterdir(), key=lambda p: (p.is_file(), p.name.lower()))

    for entry in entries:
        rel_path = f"{rel_prefix}/{entry.name}" if rel_prefix else entry.name

        if entry.is_dir():
            if should_ignore_dir(entry.name):
                continue
            children = _build_tree(entry, rel_path)
            nodes.append(FileTreeNode(
                name=entry.name,
                path=rel_path,
                type="directory",
                children=children,
            ))
        else:
            nodes.append(FileTreeNode(
                name=entry.name,
                path=rel_path,
                type="file",
                language=get_language(entry),
            ))

    return nodes
