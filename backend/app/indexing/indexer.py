"""Codebase indexer — scans project files, chunks them, and upserts to Chroma."""

import logging
from pathlib import Path

import chromadb

from app.indexing.chunker import chunk_file, CodeChunk
from app.utils.file_filters import walk_project, is_indexable, get_language
from app.config import settings
from app.indexing.embeddings import get_embedding_function

logger = logging.getLogger("mini-cursor.indexer")


class CodebaseIndexer:
    """Indexes a project's source code into ChromaDB for semantic search."""

    def __init__(self, chroma_client: chromadb.ClientAPI):
        self.chroma_client = chroma_client

    def _collection_name(self, project_id: str) -> str:
        """Get the Chroma collection name for a project."""
        return f"project_{project_id}"

    def index_project(
        self,
        project_id: str,
        project_path: Path,
        max_files: int | None = None,
    ) -> dict:
        """Index all eligible files in a project.

        Args:
            project_id: Unique project identifier.
            project_path: Absolute path to the project root.
            max_files: Optional cap on number of files to index.

        Returns:
            Dict with indexing statistics.
        """
        max_files = max_files or settings.max_index_files
        collection = self.chroma_client.get_or_create_collection(
            name=self._collection_name(project_id),
            metadata={"hnsw:space": "cosine"},
            embedding_function=get_embedding_function(),
        )

        # Collect eligible files
        all_files = walk_project(project_path)
        eligible = [f for f in all_files if is_indexable(project_path / f)][:max_files]

        logger.info(
            f"Indexing project {project_id}: "
            f"{len(eligible)}/{len(all_files)} files eligible"
        )

        total_chunks = 0
        errors = []

        for rel_path in eligible:
            abs_path = project_path / rel_path
            try:
                content = abs_path.read_text(encoding="utf-8", errors="replace")
                language = get_language(rel_path)
                chunks = chunk_file(content, str(rel_path), language)

                if not chunks:
                    continue

                # Batch upsert to Chroma
                ids = [
                    f"{project_id}:{rel_path}:{c.chunk_index}"
                    for c in chunks
                ]
                documents = [c.text for c in chunks]
                metadatas = [
                    {
                        "path": c.path,
                        "language": c.language,
                        "start_line": c.start_line,
                        "end_line": c.end_line,
                        "chunk_index": c.chunk_index,
                    }
                    for c in chunks
                ]

                collection.upsert(
                    ids=ids,
                    documents=documents,
                    metadatas=metadatas,
                )

                total_chunks += len(chunks)

            except Exception as e:
                logger.warning(f"Failed to index {rel_path}: {e}")
                errors.append({"path": str(rel_path), "error": str(e)})

        logger.info(
            f"Indexing complete: {len(eligible)} files → {total_chunks} chunks"
        )

        return {
            "project_id": project_id,
            "files_scanned": len(all_files),
            "files_indexed": len(eligible),
            "chunks_created": total_chunks,
            "errors": errors,
        }

    def delete_project_index(self, project_id: str) -> None:
        """Delete all indexed data for a project."""
        collection_name = self._collection_name(project_id)
        try:
            self.chroma_client.delete_collection(collection_name)
            logger.info(f"Deleted index for project {project_id}")
        except Exception:
            logger.warning(f"Collection {collection_name} not found, nothing to delete")
