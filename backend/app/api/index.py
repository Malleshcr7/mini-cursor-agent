"""Indexing API routes."""

import logging
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, BackgroundTasks
from pydantic import BaseModel

from app.indexing.indexer import CodebaseIndexer

logger = logging.getLogger("mini-cursor.index-api")
router = APIRouter()


class IndexResponse(BaseModel):
    """Response after triggering indexing."""
    project_id: str
    files_scanned: int
    files_indexed: int
    chunks_created: int
    errors: list[dict] = []


class IndexStatsResponse(BaseModel):
    """Indexing statistics for a project."""
    project_id: str
    collection_name: str
    chunk_count: int


@router.post("/{project_id}/index", response_model=IndexResponse)
async def index_project(project_id: str, request: Request):
    """Trigger codebase indexing for a project.

    Scans all eligible source files, chunks them, and stores
    embeddings in ChromaDB for semantic search.
    """
    store = request.app.state.project_store
    record = store.get_project(project_id)
    if not record:
        raise HTTPException(404, f"Project not found: {project_id}")

    project_path = Path(record.local_path)
    if not project_path.exists():
        raise HTTPException(410, "Project directory no longer exists")

    store.update_status(project_id, "indexing")

    indexer = CodebaseIndexer(request.app.state.chroma_client)
    result = indexer.index_project(project_id, project_path)

    # Update project stats
    store.update_index_stats(
        project_id,
        file_count=result["files_indexed"],
        chunk_count=result["chunks_created"],
    )

    return IndexResponse(**result)


@router.get("/{project_id}/index/stats", response_model=IndexStatsResponse)
async def get_index_stats(project_id: str, request: Request):
    """Get indexing statistics for a project."""
    store = request.app.state.project_store
    record = store.get_project(project_id)
    if not record:
        raise HTTPException(404, f"Project not found: {project_id}")

    from app.indexing.retriever import CodeRetriever
    retriever = CodeRetriever(request.app.state.chroma_client)
    stats = retriever.get_collection_stats(project_id)

    return IndexStatsResponse(
        project_id=project_id,
        collection_name=stats["name"],
        chunk_count=stats["count"],
    )
