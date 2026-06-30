"""Code search retriever — wraps Chroma queries with structured results."""

import logging
from dataclasses import dataclass
from typing import Optional

import chromadb

logger = logging.getLogger("mini-cursor.retriever")
from app.indexing.embeddings import get_embedding_function


@dataclass
class SearchResult:
    """A single search result from the vector store."""
    path: str
    content: str
    start_line: int
    end_line: int
    language: str
    distance: float  # lower = more similar
    chunk_index: int


class CodeRetriever:
    """Semantic code search over indexed project files."""

    def __init__(self, chroma_client: chromadb.ClientAPI):
        self.chroma_client = chroma_client

    def search(
        self,
        project_id: str,
        query: str,
        top_k: int = 5,
        file_filter: Optional[str] = None,
    ) -> list[SearchResult]:
        """Search the codebase for chunks relevant to a query.

        Args:
            project_id: The project to search.
            query: Natural language search query.
            top_k: Number of results to return.
            file_filter: Optional file path prefix to restrict search.

        Returns:
            List of SearchResult objects, sorted by relevance.
        """
        collection_name = f"project_{project_id}"
        try:
            collection = self.chroma_client.get_collection(
                collection_name,
                embedding_function=get_embedding_function(),
            )
        except Exception:
            logger.warning(f"Collection {collection_name} not found")
            return []

        # Build where filter
        where_filter = None
        if file_filter:
            where_filter = {"path": {"$contains": file_filter}}

        results = collection.query(
            query_texts=[query],
            n_results=min(top_k, 20),
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )

        if not results or not results["documents"] or not results["documents"][0]:
            return []

        search_results = []
        for doc, meta, dist in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            search_results.append(SearchResult(
                path=meta.get("path", ""),
                content=doc,
                start_line=meta.get("start_line", 0),
                end_line=meta.get("end_line", 0),
                language=meta.get("language", "plaintext"),
                distance=dist,
                chunk_index=meta.get("chunk_index", 0),
            ))

        return search_results

    def get_collection_stats(self, project_id: str) -> dict:
        """Get stats about the indexed collection."""
        collection_name = f"project_{project_id}"
        try:
            collection = self.chroma_client.get_collection(
                collection_name,
                embedding_function=get_embedding_function(),
            )
            return {
                "name": collection_name,
                "count": collection.count(),
            }
        except Exception:
            return {"name": collection_name, "count": 0}
