"""Mini Cursor Agent V1 — FastAPI Application Entry Point."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings

# ── Logging ─────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(levelname)-7s │ %(name)s │ %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("mini-cursor")


# ── Lifespan ────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown hooks."""
    logger.info("🚀 Mini Cursor Agent V1 starting up...")
    logger.info(f"   Workspace: {settings.workspace_path}")
    logger.info(f"   Chroma DB: {settings.chroma_path}")

    # Initialize storage on startup
    from app.storage.project_store import ProjectStore
    store = ProjectStore(settings.database_path)
    await store.initialize()
    app.state.project_store = store

    # Initialize Chroma client
    import chromadb
    app.state.chroma_client = chromadb.PersistentClient(
        path=str(settings.chroma_path)
    )
    logger.info("   Chroma client initialized (persistent)")

    yield

    logger.info("👋 Mini Cursor Agent V1 shutting down...")


# ── App ─────────────────────────────────────────────────────
app = FastAPI(
    title="Mini Cursor Agent V1",
    description=(
        "A web-based AI coding assistant that can read a project, "
        "understand files, answer questions, propose code changes, "
        "edit files with user approval, and run safe commands inside "
        "a Docker sandbox."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS ────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Health Check ────────────────────────────────────────────
@app.get("/health", tags=["system"])
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "version": "1.0.0"}


# ── Route Includes ──────────────────────────────────────────
from app.api.projects import router as projects_router
from app.api.files import router as files_router
from app.api.index import router as index_router
from app.api.chat import router as chat_router
from app.api.terminal import router as terminal_router

app.include_router(projects_router, prefix="/projects", tags=["projects"])
app.include_router(files_router, prefix="/projects", tags=["files"])
app.include_router(index_router, prefix="/projects", tags=["indexing"])
app.include_router(chat_router, prefix="/projects", tags=["chat"])
app.include_router(terminal_router, prefix="/projects", tags=["terminal"])
