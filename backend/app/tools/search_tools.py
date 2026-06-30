"""Search tool for the coding agent — wraps the Chroma retriever."""

import json

import chromadb

from app.indexing.retriever import CodeRetriever


async def search_codebase(
    project_id: str,
    query: str,
    chroma_client: chromadb.ClientAPI,
    top_k: int = 5,
) -> str:
    """Search the indexed codebase for code relevant to a query.

    Args:
        project_id: The project to search within.
        query: Natural language description of what you're looking for.
        chroma_client: The ChromaDB client instance.
        top_k: Number of results to return (1-10).

    Returns:
        JSON string with matching code chunks, file paths, and line numbers.
    """
    retriever = CodeRetriever(chroma_client)
    results = retriever.search(
        project_id=project_id,
        query=query,
        top_k=min(top_k, 10),
    )

    if not results:
        return json.dumps({
            "message": "No results found. The project may not be indexed yet.",
            "results": [],
        })

    formatted = []
    for r in results:
        formatted.append({
            "path": r.path,
            "lines": f"{r.start_line}-{r.end_line}",
            "language": r.language,
            "relevance": round(1 - r.distance, 3),  # convert distance to similarity
            "content": r.content,
        })

    return json.dumps({
        "query": query,
        "result_count": len(formatted),
        "results": formatted,
    }, indent=2)
