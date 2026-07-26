"""Shared graph state."""

from __future__ import annotations

from typing import Annotated, Literal, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages

AgentName = Literal["menu_agent", "order_agent"]

MAX_HISTORY_MESSAGES = 12


class StackState(TypedDict, total=False):
    messages: Annotated[list[BaseMessage], add_messages]
    user_query: str
    route: list[AgentName]
    route_reasoning: str
    menu_response: str
    order_response: str
    final_answer: str


def recent_messages(state: StackState) -> list[BaseMessage]:
    """Return the tail of the conversation so far, current turn included.

    Nodes use this instead of the bare `user_query` so a short follow-up
    reply (e.g. answering "what's your name and email?" with just a name
    and email) is understood in context rather than as an isolated,
    unrelated message.
    """

    return state.get("messages", [])[-MAX_HISTORY_MESSAGES:]
