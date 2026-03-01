"""SQLAlchemy declarative base shared by all ORM models."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all ORM models in this application.

    All models in ``app/models/db/`` must inherit from this class so that
    ``Base.metadata`` can be used to create / drop tables.
    """
