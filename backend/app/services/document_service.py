"""Document service — load and index documents into the vector store.

Reads plain text (``.txt``) and markdown (``.md``) files from ``DOCUMENTS_DIR``
and indexes them into the FAISS vector store via the provider registry.
"""

import os
from pathlib import Path

from app.config import settings
import app.providers as _reg
from app.utils.logger import get_logger

logger = get_logger(__name__)

_SUPPORTED_EXTENSIONS = {".txt", ".md"}
# Naive chunking: split on double newlines; max ~500 chars per chunk.
_CHUNK_MAX_CHARS = 500


def _chunk_text(text: str) -> list[str]:
    """Split ``text`` into chunks of at most ``_CHUNK_MAX_CHARS`` characters.

    Uses paragraph breaks as natural split points before falling back to
    fixed-size splitting.
    """
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    for para in paragraphs:
        if len(para) <= _CHUNK_MAX_CHARS:
            chunks.append(para)
        else:
            # Hard split on char boundary
            for i in range(0, len(para), _CHUNK_MAX_CHARS):
                chunks.append(para[i : i + _CHUNK_MAX_CHARS])
    return chunks


async def index_documents() -> dict:
    """Re-index all documents in ``DOCUMENTS_DIR`` into the FAISS vector store.

    Returns:
        A summary dict with ``files_indexed`` and ``chunks_indexed`` counts.

    Raises:
        RuntimeError: If the vector store provider is not initialised.
    """
    if _reg.vector_store_provider is None:
        raise RuntimeError("Vector store provider not initialised")

    docs_dir = Path(settings.documents_dir)
    if not docs_dir.exists():
        logger.warning("Documents directory does not exist", extra={"path": str(docs_dir)})
        return {"files_indexed": 0, "chunks_indexed": 0}

    all_chunks: list[str] = []
    files_indexed = 0

    for file_path in docs_dir.iterdir():
        if file_path.suffix.lower() not in _SUPPORTED_EXTENSIONS:
            continue
        # Sanitize: confirm the resolved path is inside docs_dir (prevent traversal)
        resolved = file_path.resolve()
        if not str(resolved).startswith(str(docs_dir.resolve())):
            logger.warning("Path traversal attempt blocked", extra={"path": str(file_path)})
            continue
        try:
            text = resolved.read_text(encoding="utf-8", errors="ignore")
            chunks = _chunk_text(text)
            all_chunks.extend(chunks)
            files_indexed += 1
            logger.info("Document read", extra={"file": file_path.name, "chunks": len(chunks)})
        except Exception as exc:
            logger.error("Failed to read document", extra={"file": str(file_path)}, exc_info=True)

    if all_chunks:
        metadatas = [{"source": "documents_dir"}] * len(all_chunks)
        await _reg.vector_store_provider.add_documents(all_chunks, metadatas)

    logger.info(
        "Indexing complete",
        extra={"files_indexed": files_indexed, "chunks_indexed": len(all_chunks)},
    )
    return {"files_indexed": files_indexed, "chunks_indexed": len(all_chunks)}
