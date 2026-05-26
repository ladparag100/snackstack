"""RAG setup for the SnackStack menu catalog."""

from __future__ import annotations

from functools import lru_cache

from langchain_chroma import Chroma
from langchain_core.documents import Document

from snackstack.config import get_embeddings
from snackstack.data.menu import MENU_CATALOG


def menu_item_to_document(item: dict) -> Document:
    """Convert a menu item into a retrievable document."""

    tags = ", ".join(item["dietary_tags"]) if item["dietary_tags"] else "None"
    text = (
        f"{item['name']} ({item['cuisine']} {item['category']}). "
        f"Price INR {item['price']}. Rating {item['rating']}. "
        f"Dietary tags: {tags}. Availability: {item['availability']}. "
        f"Description: {item['description']}."
    )
    return Document(
        page_content=text,
        metadata={
            "id": item["id"],
            "name": item["name"],
            "cuisine": item["cuisine"],
            "price": item["price"],
            "rating": item["rating"],
            "dietary_tags": tags,
            "availability": item["availability"],
        },
    )


def get_menu_documents() -> list[Document]:
    """Return all menu documents."""

    return [menu_item_to_document(item) for item in MENU_CATALOG]


@lru_cache(maxsize=1)
def get_menu_vector_store() -> Chroma:
    """Build an in-memory Chroma vector store for the menu catalog."""

    return Chroma.from_documents(
        documents=get_menu_documents(),
        embedding=get_embeddings(),
        collection_name="snackstack_menu",
    )


def get_menu_retriever(k: int = 4):
    """Return a semantic retriever over the menu catalog."""

    return get_menu_vector_store().as_retriever(search_kwargs={"k": k})
