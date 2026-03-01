"""DuckDuckGo web search provider.

Uses the ``duckduckgo-search`` library's text search. No API key required.
Blocking I/O is dispatched to the thread-pool executor.
"""

import asyncio

from app.providers.search.base import AbstractSearchProvider
from app.utils.logger import get_logger

logger = get_logger(__name__)


class DuckDuckGoSearchProvider(AbstractSearchProvider):
    """Wraps ``duckduckgo_search.DDGS.text`` for synchronous text search."""

    def __init__(self, max_results: int = 5) -> None:
        """Initialise with a default result cap.

        Args:
            max_results: Default maximum search results.
        """
        self._default_max = max_results

    async def search(self, query: str, max_results: int) -> list[str]:
        """Run a DuckDuckGo text search and return formatted snippets.

        Args:
            query: Search query string.
            max_results: Maximum number of results to return.

        Returns:
            List of ``"<title> — <snippet>"`` strings.

        Raises:
            RuntimeError: If DuckDuckGo is unreachable.
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._search_sync, query, max_results)

    def _search_sync(self, query: str, max_results: int) -> list[str]:
        from ddgs import DDGS

        try:
            with DDGS() as ddgs:
                raw = list(ddgs.text(query, max_results=max_results))
            snippets = [
                f"{r.get('title', '')} — {r.get('body', '')}"
                for r in raw
                if r.get("body")
            ]
            logger.info(
                "DuckDuckGo search complete: raw=%d snippets=%d query=%r",
                len(raw), len(snippets), query,
            )
            return snippets
        except Exception as exc:
            logger.error("DuckDuckGo search failed", exc_info=True)
            raise RuntimeError("DuckDuckGo search unavailable") from exc
