"""Order data access, backed by the Foodie database."""

from __future__ import annotations

import re
from datetime import date

from sqlalchemy import select

from foodie.db.models import Order
from foodie.db.session import session_scope

ORDER_ID_PATTERN = re.compile(r"ORD-(\d+)", re.IGNORECASE)


def find_order(identifier: str) -> dict | None:
    """Find an order by order id, tracking id, or customer email."""

    normalized = identifier.strip().lower()
    with session_scope() as session:
        orders = session.scalars(select(Order)).all()
        for order in orders:
            if normalized in {
                order.order_id.lower(),
                order.tracking_id.lower(),
                order.customer_email.lower(),
            }:
                return order.to_dict()
    return None


def list_orders() -> list[dict]:
    """Return every order as a dict."""

    with session_scope() as session:
        orders = session.scalars(select(Order)).all()
        return [order.to_dict() for order in orders]


def _next_sequence(orders: list[Order]) -> int:
    max_n = 0
    for order in orders:
        match = ORDER_ID_PATTERN.search(order.order_id)
        if match:
            max_n = max(max_n, int(match.group(1)))
    return max_n + 1


def create_order(
    item: dict, customer_name: str, customer_email: str, quantity: int = 1
) -> dict:
    """Create and persist a new order for a menu item, returning the new order."""

    with session_scope() as session:
        orders = session.scalars(select(Order)).all()
        sequence = _next_sequence(orders)
        order = Order(
            order_id=f"ORD-{sequence:03d}",
            item_id=item["id"],
            item_name=item["name"],
            customer_name=customer_name,
            customer_email=customer_email,
            status="Placed",
            price=item["price"] * max(quantity, 1),
            order_date=date.today().isoformat(),
            estimated_delivery="Estimated within 45 minutes",
            tracking_id=f"SS{sequence:03d}TRK",
        )
        session.add(order)
        session.flush()
        return order.to_dict()
