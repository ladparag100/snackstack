"""Menu search tools."""

from __future__ import annotations

from langchain_core.tools import tool

from snackstack.data.menu import MENU_CATALOG
from snackstack.tools.rag import get_menu_retriever


def _format_menu_item(item: dict) -> str:
    tags = ", ".join(item["dietary_tags"]) if item["dietary_tags"] else "None"
    return (
        f"{item['name']} - INR {item['price']} | {item['cuisine']} | "
        f"rating {item['rating']} | dietary: {tags} | {item['description']}"
    )


def keyword_menu_search(query: str, limit: int = 4) -> list[dict]:
    """Small deterministic helper used as a fallback for direct tool tests."""

    normalized = query.lower()
    matches = []
    for item in MENU_CATALOG:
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
            matches = [item for item in MENU_CATALOG if item["price"] <= max_price]

    return matches[:limit] or MENU_CATALOG[:limit]


@tool
def search_menu_catalog(query: str) -> str:
    """Search the SnackStack menu for dishes matching a natural-language query."""

    try:
        docs = get_menu_retriever(k=4).invoke(query)
        if docs:
            return "\n".join(doc.page_content for doc in docs)
    except Exception:
        # Direct local demos can still show useful behavior without embeddings.
        pass

    return "\n".join(_format_menu_item(item) for item in keyword_menu_search(query))


MENU_TOOLS = [search_menu_catalog]
