"""Abstract base class for vector store providers."""

from abc import ABC, abstractmethod


class AbstractVectorStoreProvider(ABC):
    """Contract that all vector store provider implementations must satisfy."""

    @abstractmethod
    async def search(self, query: str, top_k: int) -> list[str]:
        """Return the top-K most semantically similar document chunks.

        Args:
            query: Natural-language query string.
            top_k: Maximum number of results to return.

        Returns:
            List of text chunks, most relevant first.
        """

    @abstractmethod
    async def add_documents(self, documents: list[str], metadatas: list[dict]) -> None:
        """Index new documents into the store.

        Args:
            documents: List of text chunks to embed and store.
            metadatas: Parallel list of metadata dicts (one per document).
        """
