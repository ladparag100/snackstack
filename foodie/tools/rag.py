"""RAG setup for the Foodie menu catalog."""

from __future__ import annotations

from functools import lru_cache

from langchain_chroma import Chroma
from langchain_core.documents import Document

from foodie.config import CHROMA_PERSIST_DIR, get_embeddings
from foodie.data.menu import list_menu_items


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

    return [menu_item_to_document(item) for item in list_menu_items()]


@lru_cache(maxsize=1)
def get_menu_vector_store() -> Chroma:
    """Return a Chroma vector store for the menu catalog, persisted to disk.

    Rebuilt only when the persisted collection is missing or out of sync
    with the current catalog size, so a normal restart reuses the existing
    embeddings instead of recomputing them.
    """

    store = Chroma(
        collection_name="foodie_menu",
        embedding_function=get_embeddings(),
        persist_directory=str(CHROMA_PERSIST_DIR),
    )

    documents = get_menu_documents()
    if store._collection.count() != len(documents):
        store.reset_collection()
        store.add_documents(documents, ids=[doc.metadata["id"] for doc in documents])

    return store


def get_menu_retriever(k: int = 4):
    """Return a semantic retriever over the menu catalog."""

    return get_menu_vector_store().as_retriever(search_kwargs={"k": k})
