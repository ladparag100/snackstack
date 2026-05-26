"""Shared graph state."""

from __future__ import annotations

from typing import Annotated, Literal, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages

AgentName = Literal["menu_agent", "order_agent"]


class StackState(TypedDict, total=False):
    messages: Annotated[list[BaseMessage], add_messages]
    user_query: str
    route: list[AgentName]
    route_reasoning: str
    menu_response: str
    order_response: str
    final_answer: str
