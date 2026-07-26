"""Order agent node with human-in-the-loop support."""

from __future__ import annotations

import re

from langchain_core.messages import BaseMessage, SystemMessage, ToolMessage
from langgraph.types import Command, interrupt

from foodie.agents.prompts import ORDER_AGENT_PROMPT
from foodie.config import get_llm
from foodie.state import StackState, recent_messages
from foodie.tools.order_tools import ORDER_TOOLS, extract_order_identifier

MAX_TOOL_ITERATIONS = 5

TRACKING_INTENT_RE = re.compile(
    r"\b(track|status|where(?:'s| is)|deliver(?:y|ed)?|check (?:on|my) order|find my order)\b",
    re.IGNORECASE,
)


def _looks_like_tracking_request(query: str) -> bool:
    """Only queries that read as tracking an existing order need an identifier."""

    return bool(TRACKING_INTENT_RE.search(query))


def _run_tool_loop(history: list[BaseMessage], lookup_hint: str | None) -> str:
    llm = get_llm().bind_tools(ORDER_TOOLS)
    messages = [SystemMessage(content=ORDER_AGENT_PROMPT), *history]
    if lookup_hint:
        messages.append(
            SystemMessage(
                content=f"Customer-provided identifier for lookup: {lookup_hint}"
            )
        )

    for _ in range(MAX_TOOL_ITERATIONS):
        ai_message = llm.invoke(messages)
        messages.append(ai_message)

        tool_calls = getattr(ai_message, "tool_calls", None) or []
        if not tool_calls:
            return str(ai_message.content)

        for tool_call in tool_calls:
            tool = {tool.name: tool for tool in ORDER_TOOLS}[tool_call["name"]]
            result = tool.invoke(tool_call["args"])
            messages.append(
                ToolMessage(content=str(result), tool_call_id=tool_call["id"])
            )

    return (
        "I could not complete the order lookup cleanly. Please share your order ID, "
        "tracking ID, or email address again."
    )


def order_agent_node(state: StackState) -> Command:
    """Answer order-related questions, pausing for a missing identifier.

    The identifier prompt only applies to tracking an existing order — placing
    a new order has no identifier yet, so it goes straight to the tool loop,
    which asks for any missing customer details in its reply instead.
    """

    query = state["user_query"]
    identifier = extract_order_identifier(query)
    tracking_intent = _looks_like_tracking_request(query)

    if not identifier and tracking_intent:
        identifier = interrupt(
            "Please provide your order ID, tracking ID, or email address."
        )

    # Only surface the extracted value as a "lookup" hint when the message
    # actually reads as tracking. Otherwise an email/order-ID-shaped string
    # (e.g. a customer's email given for a NEW order) would bias the model
    # toward get_order_status instead of place_order.
    lookup_hint = identifier if (identifier and tracking_intent) else None

    response = _run_tool_loop(recent_messages(state), lookup_hint)
    return Command(update={"order_response": response}, goto="synthesizer")
