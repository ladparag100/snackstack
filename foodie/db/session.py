"""Engine/session management for the Foodie database."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from foodie.config import DATABASE_PATH
from foodie.db.models import Base, MenuItem, Order
from foodie.db.seed_data import SEED_MENU_ITEMS, SEED_ORDERS

_engine = None
_SessionLocal: sessionmaker | None = None


def configure_engine(url: str | None = None) -> None:
    """(Re)configure the module-level engine, create tables, and seed if empty.

    Called once lazily on first use with the default on-disk SQLite path.
    Tests call this explicitly with a throwaway URL to get an isolated DB.
    """

    global _engine, _SessionLocal

    database_url = url or f"sqlite:///{DATABASE_PATH}"
    engine_kwargs: dict = {"connect_args": {"check_same_thread": False}}
    if ":memory:" in database_url:
        engine_kwargs["poolclass"] = StaticPool

    _engine = create_engine(database_url, **engine_kwargs)
    _SessionLocal = sessionmaker(bind=_engine, expire_on_commit=False)
    Base.metadata.create_all(_engine)
    _seed_if_empty()


def get_session() -> Session:
    if _SessionLocal is None:
        configure_engine()
    assert _SessionLocal is not None
    return _SessionLocal()


@contextmanager
def session_scope() -> Iterator[Session]:
    """Provide a transactional session that commits on success, rolls back on error."""

    session = get_session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def _seed_if_empty() -> None:
    """Insert seed rows, syncing in any new menu items added since the DB was created.

    Menu items are additive: any SEED_MENU_ITEMS id not yet in the table gets
    inserted, so adding new dishes to seed_data.py reaches existing databases
    on the next start, not just brand-new ones. Orders are only seeded when
    the table is completely empty, since real placed orders must never be
    touched.
    """

    with session_scope() as session:
        existing_ids = set(session.scalars(select(MenuItem.id)))
        new_items = [
            MenuItem(**item) for item in SEED_MENU_ITEMS if item["id"] not in existing_ids
        ]
        if new_items:
            session.add_all(new_items)

        if session.scalar(select(func.count()).select_from(Order)) == 0:
            session.add_all(Order(**order) for order in SEED_ORDERS)
