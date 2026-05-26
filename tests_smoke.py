"""Small smoke checks for local deterministic pieces.

Run with:
    python tests_smoke.py
"""

from snackstack.data.menu import MENU_CATALOG
from snackstack.data.orders import ORDERS
from snackstack.local_demo import LocalDemoAssistant
from snackstack.tools.order_tools import extract_order_identifier, find_order, format_order


def main() -> None:
    assert len(MENU_CATALOG) == 8
    assert len(ORDERS) == 5

    assert extract_order_identifier("Track ORD-201") == "ORD-201"
    assert extract_order_identifier("tracking SS203TRK") == "SS203TRK"
    assert extract_order_identifier("email priya@example.com") == "priya@example.com"

    order = find_order("priya@example.com")
    assert order is not None
    assert order["order_id"] == "ORD-201"
    assert "Out for Delivery" in format_order(order)

    demo = LocalDemoAssistant()
    assert "SnackStack" in demo.ask("hi")
    assert "Paneer Tikka" in demo.ask("Indian food under 300")
    assert "Out for Delivery" in demo.ask("Track order ORD-201")

    print("Smoke checks passed.")


if __name__ == "__main__":
    main()
