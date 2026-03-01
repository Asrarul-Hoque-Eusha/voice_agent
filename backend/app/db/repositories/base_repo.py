"""Generic async repository base using a synchronous SQLAlchemy session in executor."""

import asyncio
from typing import Generic, TypeVar

from sqlalchemy.orm import Session, sessionmaker

from app.db.base import Base

T = TypeVar("T", bound=Base)


class BaseRepository(Generic[T]):
    """Provides async wrappers around synchronous SQLAlchemy CRUD operations.

    All ``async`` methods dispatch to a thread-pool executor so the async
    event loop is never blocked by database I/O.
    """

    def __init__(self, session_factory: sessionmaker[Session], model: type[T]) -> None:
        """Initialise with a session factory and the ORM model class.

        Args:
            session_factory: ``sessionmaker`` instance bound to the engine.
            model: The SQLAlchemy ORM model class managed by this repository.
        """
        self._factory = session_factory
        self._model = model

    async def _run(self, fn, *args):
        """Run a synchronous callable in the default thread-pool executor."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, fn, *args)

    def _get_by_id_sync(self, record_id: int) -> T | None:
        with self._factory() as session:
            return session.get(self._model, record_id)

    async def get_by_id(self, record_id: int) -> T | None:
        """Fetch a record by primary key.

        Args:
            record_id: Primary key value.

        Returns:
            ORM model instance or ``None`` if not found.
        """
        return await self._run(self._get_by_id_sync, record_id)
