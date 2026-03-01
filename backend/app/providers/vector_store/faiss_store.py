"""FAISS-backed local vector store provider.

Documents are embedded using a multilingual SentenceTransformer model and
stored in a flat L2 FAISS index persisted to disk. Both the index file
and a companion JSON document list are saved under ``index_path``.
"""

import asyncio
import json
import os

from app.providers.vector_store.base import AbstractVectorStoreProvider
from app.utils.logger import get_logger

logger = get_logger(__name__)

_DOCS_FILE_SUFFIX = ".docs.json"


class FAISSVectorStoreProvider(AbstractVectorStoreProvider):
    """Local FAISS vector store with SentenceTransformer embeddings."""

    def __init__(
        self,
        index_path: str,
        embedding_model_name: str,
        top_k: int,
        model_cache_dir: str,
    ) -> None:
        """Initialise and optionally load a persisted index.

        Args:
            index_path: Path to the FAISS index file (without extension).
            embedding_model_name: HuggingFace SentenceTransformer model ID.
            top_k: Default number of results for ``search()``.
            model_cache_dir: HuggingFace cache directory.
        """
        import faiss as _faiss  # noqa: F401 — import verified at runtime
        import numpy as np  # noqa: F401 — import verified at runtime
        from sentence_transformers import SentenceTransformer

        # Store faiss module reference for use in instance methods.
        self._faiss = _faiss
        self._np = np

        logger.info("Loading embedding model", extra={"model": embedding_model_name})
        self._embedding_model = SentenceTransformer(
            embedding_model_name, cache_folder=model_cache_dir
        )
        self._dim = self._embedding_model.get_sentence_embedding_dimension()
        self._top_k = top_k
        self._index_path = index_path
        self._docs_path = index_path + _DOCS_FILE_SUFFIX
        self._index = None  # type: ignore[assignment]
        self._documents: list[str] = []
        self._load_index()

    def _load_index(self) -> None:
        if os.path.exists(self._index_path):
            try:
                self._index = self._faiss.read_index(self._index_path)
                with open(self._docs_path, encoding="utf-8") as f:
                    self._documents = json.load(f)
                logger.info(
                    "FAISS index loaded",
                    extra={"vectors": self._index.ntotal, "documents": len(self._documents)},
                )
            except Exception as exc:
                logger.error("Failed to load FAISS index", exc_info=True)
                self._index = None
                self._documents = []
        else:
            logger.info("No FAISS index found — starting empty")

    def _save_index(self) -> None:
        os.makedirs(os.path.dirname(self._index_path) or ".", exist_ok=True)
        self._faiss.write_index(self._index, self._index_path)
        with open(self._docs_path, "w", encoding="utf-8") as f:
            json.dump(self._documents, f, ensure_ascii=False)

    async def search(self, query: str, top_k: int) -> list[str]:
        """Embed ``query`` and return the nearest document chunks.

        Args:
            query: Natural-language query.
            top_k: Maximum number of results.

        Returns:
            List of matching text chunks, or an empty list if the index is empty.
        """
        if self._index is None or self._index.ntotal == 0:
            logger.warning("FAISS index is empty — no document results")
            return []
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._search_sync, query, top_k)

    def _search_sync(self, query: str, top_k: int) -> list[str]:
        embedding = self._embedding_model.encode([query]).astype(self._np.float32)
        k = min(top_k, self._index.ntotal)
        _, indices = self._index.search(embedding, k)
        results = [
            self._documents[i] for i in indices[0] if 0 <= i < len(self._documents)
        ]
        logger.info("FAISS search complete", extra={"top_k": k, "hits": len(results)})
        return results

    async def add_documents(self, documents: list[str], metadatas: list[dict]) -> None:
        """Embed and index new documents.

        Args:
            documents: Text chunks to embed and store.
            metadatas: Parallel metadata list (currently unused in storage but accepted per ABC).
        """
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self._add_documents_sync, documents)

    def _add_documents_sync(self, documents: list[str]) -> None:
        embeddings = self._embedding_model.encode(documents).astype(self._np.float32)
        if self._index is None:
            self._index = self._faiss.IndexFlatL2(self._dim)
        self._index.add(embeddings)
        self._documents.extend(documents)
        self._save_index()
        logger.info("Documents indexed", extra={"count": len(documents), "total": self._index.ntotal})
