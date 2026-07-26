"""Menu catalog data access, backed by the Foodie database."""

from __future__ import annotations

from sqlalchemy import select

from foodie.db.models import MenuItem
from foodie.db.session import session_scope


def list_menu_items() -> list[dict]:
    """Return every menu item as a dict."""

    with session_scope() as session:
        items = session.scalars(select(MenuItem)).all()
        return [item.to_dict() for item in items]


def list_cuisines() -> list[str]:
    """Return the distinct cuisines currently on the menu, alphabetically."""

    with session_scope() as session:
        cuisines = session.scalars(
            select(MenuItem.cuisine).distinct().order_by(MenuItem.cuisine)
        ).all()
        return list(cuisines)


def get_menu_item(item_id: str) -> dict | None:
    """Look up a menu item by its id."""

    with session_scope() as session:
        item = session.get(MenuItem, item_id)
        return item.to_dict() if item else None


def find_menu_item_by_name(name: str) -> dict | None:
    """Find a menu item by an exact or partial (case-insensitive) name match."""

    normalized = name.strip().lower()
    if not normalized:
        return None

    with session_scope() as session:
        items = session.scalars(select(MenuItem)).all()
        for item in items:
            if item.name.lower() == normalized:
                return item.to_dict()
        for item in items:
            if normalized in item.name.lower() or item.name.lower() in normalized:
                return item.to_dict()
    return None
