"""Order lookup tools."""

from __future__ import annotations

import re

from langchain_core.tools import tool

from snackstack.data.orders import ORDERS

ORDER_ID_RE = re.compile(r"\bORD-\d{3}\b", re.IGNORECASE)
TRACKING_ID_RE = re.compile(r"\bSS\d{3}TRK\b", re.IGNORECASE)
EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)


def extract_order_identifier(text: str) -> str | None:
    """Extract an order id, tracking id, or email from text."""

    for pattern in (ORDER_ID_RE, TRACKING_ID_RE, EMAIL_RE):
        match = pattern.search(text)
        if match:
            return match.group(0)
    return None


def find_order(identifier: str) -> dict | None:
    """Find an order by order id, tracking id, or customer email."""

    normalized = identifier.strip().lower()
    for order in ORDERS.values():
        if normalized in {
            order["order_id"].lower(),
            order["tracking_id"].lower(),
            order["customer_email"].lower(),
        }:
            return order
    return None


def format_order(order: dict) -> str:
    """Format an order record for the assistant."""

    return (
        f"Order {order['order_id']} for {order['customer_name']} is "
        f"{order['status']}. Item: {order['item_name']} (INR {order['price']}). "
        f"Tracking ID: {order['tracking_id']}. Estimated delivery: "
        f"{order['estimated_delivery']}."
    )


@tool
def get_order_status(identifier: str) -> str:
    """Look up a SnackStack order by order ID, tracking ID, or customer email."""

    order = find_order(identifier)
    if not order:
        return (
            "I could not find an order for that identifier. Please check the "
            "order ID, tracking ID, or email address and try again."
        )
    return format_order(order)


ORDER_TOOLS = [get_order_status]
