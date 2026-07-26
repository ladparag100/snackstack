"""Tests for the menu catalog and keyword search fallback."""

from __future__ import annotations

from foodie.data.menu import list_cuisines, list_menu_items
from foodie.tools.menu_tools import keyword_menu_search, list_available_cuisines


def test_list_menu_items_seeded():
    assert len(list_menu_items()) == 24


def test_list_cuisines_covers_expected_range():
    cuisines = list_cuisines()
    assert "Indian" in cuisines
    assert "Italian" in cuisines
    assert "Mexican" in cuisines
    assert cuisines == sorted(cuisines)


def test_list_available_cuisines_tool():
    result = list_available_cuisines.invoke({})
    assert "Indian" in result
    assert "Italian" in result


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
