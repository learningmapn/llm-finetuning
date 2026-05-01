"""Initialize database — create all tables."""

from __future__ import annotations

from .session import Base, get_engine
from .. import models  # noqa: F401  -- ensure models are imported


def init_db() -> None:
    engine = get_engine()
    Base.metadata.create_all(bind=engine)
    print(f"Database initialized at {engine.url}")


if __name__ == "__main__":
    init_db()
