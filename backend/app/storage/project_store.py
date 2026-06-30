"""SQLite-backed project metadata store.

Stores project metadata (name, path, status, timestamps) in a local SQLite database.
"""

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import Optional


@dataclass
class ProjectRecord:
    """A stored project record."""
    id: str
    name: str
    local_path: str
    status: str  # "active", "indexing", "archived"
    indexed_at: Optional[str] = None
    created_at: str = ""
    updated_at: str = ""
    file_count: int = 0
    chunk_count: int = 0


class ProjectStore:
    """SQLite-backed store for project metadata.

    Uses synchronous sqlite3 (safe for single-writer FastAPI).
    For V1 local-only use, this is simpler than async aiosqlite.
    """

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._conn: Optional[sqlite3.Connection] = None

    async def initialize(self) -> None:
        """Create tables if they don't exist."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                local_path TEXT NOT NULL UNIQUE,
                status TEXT NOT NULL DEFAULT 'active',
                indexed_at TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                file_count INTEGER DEFAULT 0,
                chunk_count INTEGER DEFAULT 0
            )
        """)
        self._conn.commit()

    def _now(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def create_project(self, name: str, local_path: str) -> ProjectRecord:
        """Create a new project record."""
        project_id = uuid.uuid4().hex[:12]
        now = self._now()
        record = ProjectRecord(
            id=project_id,
            name=name,
            local_path=str(Path(local_path).resolve()),
            status="active",
            created_at=now,
            updated_at=now,
        )
        self._conn.execute(
            """INSERT INTO projects (id, name, local_path, status, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (record.id, record.name, record.local_path, record.status, now, now),
        )
        self._conn.commit()
        return record

    def get_project(self, project_id: str) -> Optional[ProjectRecord]:
        """Get a project by ID."""
        row = self._conn.execute(
            "SELECT * FROM projects WHERE id = ?", (project_id,)
        ).fetchone()
        if row is None:
            return None
        return ProjectRecord(**dict(row))

    def get_project_by_path(self, local_path: str) -> Optional[ProjectRecord]:
        """Get a project by its local path."""
        resolved = str(Path(local_path).resolve())
        row = self._conn.execute(
            "SELECT * FROM projects WHERE local_path = ?", (resolved,)
        ).fetchone()
        if row is None:
            return None
        return ProjectRecord(**dict(row))

    def list_projects(self) -> list[ProjectRecord]:
        """List all projects."""
        rows = self._conn.execute(
            "SELECT * FROM projects ORDER BY updated_at DESC"
        ).fetchall()
        return [ProjectRecord(**dict(row)) for row in rows]

    def update_index_stats(
        self, project_id: str, file_count: int, chunk_count: int
    ) -> None:
        """Update indexing statistics for a project."""
        now = self._now()
        self._conn.execute(
            """UPDATE projects
               SET file_count = ?, chunk_count = ?, indexed_at = ?, updated_at = ?, status = 'active'
               WHERE id = ?""",
            (file_count, chunk_count, now, now, project_id),
        )
        self._conn.commit()

    def update_status(self, project_id: str, status: str) -> None:
        """Update project status."""
        now = self._now()
        self._conn.execute(
            "UPDATE projects SET status = ?, updated_at = ? WHERE id = ?",
            (status, now, project_id),
        )
        self._conn.commit()

    def delete_project(self, project_id: str) -> bool:
        """Delete a project record. Returns True if deleted."""
        cursor = self._conn.execute(
            "DELETE FROM projects WHERE id = ?", (project_id,)
        )
        self._conn.commit()
        return cursor.rowcount > 0
