"""Tests for order lookup, tracking, and placement."""

from __future__ import annotations

from foodie.tools.order_tools import (
    extract_order_identifier,
    find_order,
    format_order,
    get_order_status,
    place_order,
)


def test_extract_order_identifier_order_id():
    assert extract_order_identifier("Track ORD-201") == "ORD-201"


def test_extract_order_identifier_tracking_id():
    assert extract_order_identifier("tracking SS203TRK") == "SS203TRK"


def test_extract_order_identifier_email():
    assert extract_order_identifier("email priya@example.com") == "priya@example.com"


def test_extract_order_identifier_none():
    assert extract_order_identifier("hello there") is None


def test_find_order_by_email():
    order = find_order("priya@example.com")
    assert order is not None
    assert order["order_id"] == "ORD-201"
    assert "Out for Delivery" in format_order(order)


def test_get_order_status_not_found():
    result = get_order_status.invoke({"identifier": "ORD-999"})
    assert "could not find" in result.lower()


def test_place_order_creates_a_trackable_order():
    result = place_order.invoke(
        {
            "item_name": "Paneer Tikka",
            "customer_name": "Test User",
            "customer_email": "test@example.com",
            "quantity": 2,
        }
    )
    assert "order has been placed" in result.lower()
    assert "398" in result  # 199 * 2

    order = find_order("test@example.com")
    assert order is not None
    assert order["item_name"] == "Paneer Tikka"
    assert order["price"] == 398
    assert order["status"] == "Placed"


def test_place_order_unknown_dish():
    result = place_order.invoke(
        {
            "item_name": "Nonexistent Dish",
            "customer_name": "Test User",
            "customer_email": "test@example.com",
        }
    )
    assert "could not find" in result.lower()
