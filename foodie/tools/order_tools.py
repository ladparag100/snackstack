"""Order lookup tools."""

from __future__ import annotations

import re

from langchain_core.tools import tool

from foodie.data.menu import find_menu_item_by_name
from foodie.data.orders import create_order, find_order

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
    """Look up a Foodie order by order ID, tracking ID, or customer email."""

    order = find_order(identifier)
    if not order:
        return (
            "I could not find an order for that identifier. Please check the "
            "order ID, tracking ID, or email address and try again."
        )
    return format_order(order)


@tool
def place_order(
    item_name: str, customer_name: str, customer_email: str, quantity: int = 1
) -> str:
    """Place a new Foodie order for a menu item.

    Call this only once you have the dish name, the customer's name, and the
    customer's email address. If any of those are missing from the
    conversation, ask the user for them instead of calling this tool.
    """

    item = find_menu_item_by_name(item_name)
    if not item:
        return (
            f"I could not find '{item_name}' on the Foodie menu. Please check "
            "the dish name and try again."
        )

    order = create_order(
        item=item,
        customer_name=customer_name,
        customer_email=customer_email,
        quantity=quantity,
    )
    return f"Your order has been placed! {format_order(order)}"


ORDER_TOOLS = [get_order_status, place_order]
