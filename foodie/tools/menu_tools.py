"""Menu search tools."""

from __future__ import annotations

from langchain_core.tools import tool

from foodie.data.menu import list_cuisines, list_menu_items
from foodie.tools.rag import get_menu_retriever


def _format_menu_item(item: dict) -> str:
    tags = ", ".join(item["dietary_tags"]) if item["dietary_tags"] else "None"
    return (
        f"{item['name']} - INR {item['price']} | {item['cuisine']} | "
        f"rating {item['rating']} | dietary: {tags} | {item['description']}"
    )


def keyword_menu_search(query: str, limit: int = 6) -> list[dict]:
    """Deterministic keyword search used as a fallback if RAG retrieval fails."""

    catalog = list_menu_items()
    normalized = query.lower()
    matches = []
    for item in catalog:
        searchable = " ".join(
            [
                item["name"],
                item["category"],
                item["cuisine"],
                item["description"],
                " ".join(item["dietary_tags"]),
                str(item["price"]),
            ]
        ).lower()
        if any(token in searchable for token in normalized.split()):
            matches.append(item)

    if "under" in normalized:
        prices = [int(token) for token in normalized.split() if token.isdigit()]
        if prices:
            max_price = prices[-1]
            matches = [item for item in catalog if item["price"] <= max_price]

    return matches[:limit] or catalog[:limit]


@tool
def search_menu_catalog(query: str) -> str:
    """Search the Foodie menu for dishes matching a natural-language query."""

    try:
        docs = get_menu_retriever(k=6).invoke(query)
        if docs:
            return "\n".join(doc.page_content for doc in docs)
    except Exception:
        pass

    return "\n".join(_format_menu_item(item) for item in keyword_menu_search(query))


@tool
def list_available_cuisines() -> str:
    """List the distinct cuisines currently available on the Foodie menu."""

    cuisines = list_cuisines()
    if not cuisines:
        return "No cuisines are available right now."
    return "Foodie currently serves: " + ", ".join(cuisines) + "."


MENU_TOOLS = [search_menu_catalog, list_available_cuisines]
