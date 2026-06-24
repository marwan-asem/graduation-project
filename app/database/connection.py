from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.core.security import hash_password
from app.database.models import Base, User


settings = get_settings()
engine = create_engine(settings.database_url, future=True, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)


@contextmanager
def session_scope() -> Iterator[Session]:
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def create_tables() -> None:
    Base.metadata.create_all(engine)


def seed_default_admin(session: Session) -> None:
    existing = session.scalar(select(User).where(User.username == "admin"))
    if existing:
        return

    admin = User(
        full_name="Default Admin",
        username="admin",
        password_hash=hash_password("admin123"),
        role="admin",
        is_active=True,
    )
    session.add(admin)


def initialize_database() -> None:
    create_tables()
    with session_scope() as session:
        seed_default_admin(session)
