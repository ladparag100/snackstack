"""Tests for the menu catalog and keyword search fallback."""

from __future__ import annotations

from foodie.data.menu import list_menu_items
from foodie.tools.menu_tools import keyword_menu_search


def test_list_menu_items_seeded():
    assert len(list_menu_items()) == 8


def test_keyword_search_indian_under_budget():
    results = keyword_menu_search("Indian food under 300")
    assert any(item["name"] == "Paneer Tikka" for item in results)
    assert all(item["price"] <= 300 for item in results)


def test_keyword_search_vegan():
    results = keyword_menu_search("vegan")
    assert any("Vegan" in item["dietary_tags"] for item in results)


def test_keyword_search_pizza():
    results = keyword_menu_search("pizza")
    assert any("pizza" in item["name"].lower() for item in results)
