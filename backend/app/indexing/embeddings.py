"""ChromaDB embedding functions helper."""

import logging
from app.config import settings

logger = logging.getLogger("mini-cursor.embeddings")


def get_embedding_function():
    """Retrieve the configured embedding function for ChromaDB.

    Supports 'ollama', 'openai', and 'local' providers.
    """
    provider = settings.embedding_provider.lower()

    if provider == "ollama":
        from chromadb.utils.embedding_functions import OllamaEmbeddingFunction
        url = settings.embedding_base_url or "http://localhost:11434"
        model_name = settings.embedding_model or "nomic-embed-text:v1.5"
        logger.info(f"Using Ollama embedding function: url={url}, model={model_name}")
        return OllamaEmbeddingFunction(url=url, model_name=model_name)

    elif provider == "openai":
        from chromadb.utils.embedding_functions import OpenAIEmbeddingFunction
        api_key = settings.embedding_api_key or settings.openai_api_key
        api_base = settings.embedding_base_url or None
        model_name = settings.embedding_model or "text-embedding-ada-002"
        logger.info(f"Using OpenAI embedding function: base={api_base}, model={model_name}")
        return OpenAIEmbeddingFunction(
            api_key=api_key,
            model_name=model_name,
            api_base=api_base
        )

    else:
        # Default to local ONNX MiniLM (SentenceTransformer fallback)
        from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2
        logger.info("Using local ONNX MiniLM L6 V2 embedding function")
        return ONNXMiniLM_L6_V2()
