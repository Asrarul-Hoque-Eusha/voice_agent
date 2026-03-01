"""Abstract base class for web search providers."""

from abc import ABC, abstractmethod


class AbstractSearchProvider(ABC):
    """Contract that all web search provider implementations must satisfy."""

    @abstractmethod
    async def search(self, query: str, max_results: int) -> list[str]:
        """Execute a web search and return result snippets.

        Args:
            query: Natural-language search query.
            max_results: Maximum number of result snippets to return.

        Returns:
            List of result snippet strings (title + body), most relevant first.
        """
