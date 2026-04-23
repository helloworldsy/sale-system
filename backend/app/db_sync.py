"""Sync database engine for Celery workers and Alembic."""

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings

_settings = get_settings()
sync_engine = create_engine(
    _settings.database_url_sync,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=5,
)
SyncSessionLocal = sessionmaker(bind=sync_engine, class_=Session, autoflush=False)


def get_sync_session() -> Session:
    """Create a new sync session (caller must close)."""

    return SyncSessionLocal()
