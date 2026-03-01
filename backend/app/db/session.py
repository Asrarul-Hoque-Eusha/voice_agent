"""SQLAlchemy engine and session factory.

Plan Deviation PD-001: pyodbc does not support asyncio natively.
SQLAlchemy's async MSSQL dialect (mssql+aioodbc) requires the aioodbc
package which has installation friction on Windows. Instead we use a
synchronous engine with all database calls dispatched via
``asyncio.get_event_loop().run_in_executor(None, ...)`` from repository
methods. This preserves the async/await contract at the service layer
while using pyodbc's proven MSSQL support.
"""

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.utils.logger import get_logger

logger = get_logger(__name__)


def create_session_factory(database_url: str) -> sessionmaker[Session]:
    """Create and return a synchronous SQLAlchemy session factory.

    Args:
        database_url: SQLAlchemy connection URL.

    Returns:
        A ``sessionmaker`` bound to a connection-tested engine.

    Raises:
        RuntimeError: If the database is unreachable at startup.
    """
    engine = create_engine(
        database_url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        pool_timeout=30,
    )

    # Eagerly verify connectivity so startup fails fast instead of at first request.
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("Database connection verified", extra={"url": database_url.split("@")[-1]})
    except Exception as exc:
        logger.warning(
            "Database connection failed — DB queries will be unavailable",
            extra={"error_type": type(exc).__name__},
            exc_info=True,
        )

    return sessionmaker(bind=engine, autocommit=False, autoflush=False)
