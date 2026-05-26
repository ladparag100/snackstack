"""Deterministic local demo mode for running SnackStack without an API key."""

from __future__ import annotations

from dataclasses import dataclass

from snackstack.data.menu import MENU_CATALOG
from snackstack.tools.menu_tools import keyword_menu_search
from snackstack.tools.order_tools import (
    extract_order_identifier,
    find_order,
    format_order,
)


def _format_menu_results(query: str) -> str:
    lowered = query.lower()
    results = keyword_menu_search(query)

    if "indian" in lowered and "under" in lowered:
        prices = [int(token) for token in lowered.split() if token.isdigit()]
        max_price = prices[-1] if prices else 10_000
        results = [
            item
            for item in MENU_CATALOG
            if item["cuisine"].lower() == "indian" and item["price"] <= max_price
        ]
    elif "vegan" in lowered:
        results = [
            item for item in MENU_CATALOG if "Vegan" in item["dietary_tags"]
        ]
    elif "pizza" in lowered:
        results = [item for item in MENU_CATALOG if "pizza" in item["name"].lower()]

    if not results:
        return "I could not find a matching dish, but I can help search by cuisine, budget, or dietary preference."

    lines = []
    for item in results[:4]:
        tags = ", ".join(item["dietary_tags"]) if item["dietary_tags"] else "None"
        lines.append(
            f"- {item['name']} (INR {item['price']}, {item['cuisine']}, "
            f"rating {item['rating']}, dietary: {tags}) - {item['description']}"
        )
    return "Here are good SnackStack options:\n" + "\n".join(lines)


def _is_order_query(query: str) -> bool:
    lowered = query.lower()
    return any(
        token in lowered
        for token in ["order", "track", "tracking", "delivery", "delivered", "email"]
    )


def _is_menu_query(query: str) -> bool:
    lowered = query.lower()
    return any(
        token in lowered
        for token in [
            "food",
            "menu",
            "dish",
            "dishes",
            "vegan",
            "pizza",
            "indian",
            "italian",
            "under",
            "eat",
            "options",
            "hello",
            "hi",
        ]
    )


@dataclass
class LocalDemoAssistant:
    """A no-network assistant that mirrors the assignment flows for testing."""

    def reset(self) -> None:
        pass

    def ask(self, query: str) -> str:
        lowered = query.lower()

        if lowered in {"hi", "hello", "hey"}:
            return "Hi! I can help you find dishes or track a SnackStack order."

        wants_order = _is_order_query(query)
        wants_menu = _is_menu_query(query) or not wants_order
        parts: list[str] = []

        if wants_menu:
            parts.append(_format_menu_results(query))

        if wants_order:
            identifier = extract_order_identifier(query)
            if not identifier:
                identifier = input(
                    "Please provide your order ID, tracking ID, or email address.\n> "
                ).strip()

            order = find_order(identifier)
            if order:
                parts.append(format_order(order))
            else:
                parts.append(
                    "I could not find an order for that identifier. Please check it and try again."
                )

        return "\n\n".join(parts)
