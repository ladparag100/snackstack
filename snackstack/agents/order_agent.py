"""Order agent node with human-in-the-loop support."""

from __future__ import annotations

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langgraph.types import Command, interrupt

from snackstack.agents.prompts import ORDER_AGENT_PROMPT
from snackstack.config import get_llm
from snackstack.state import StackState
from snackstack.tools.order_tools import ORDER_TOOLS, extract_order_identifier

MAX_TOOL_ITERATIONS = 5


def _run_tool_loop(query: str, identifier: str) -> str:
    llm = get_llm().bind_tools(ORDER_TOOLS)
    enriched_query = (
        f"{query}\n\nUse this customer-provided identifier for lookup: {identifier}"
    )
    messages = [SystemMessage(content=ORDER_AGENT_PROMPT), HumanMessage(content=enriched_query)]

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
    """Answer order-related questions, pausing for a missing identifier."""

    query = state["user_query"]
    identifier = extract_order_identifier(query)

    if not identifier:
        identifier = interrupt(
            "Please provide your order ID, tracking ID, or email address."
        )

    response = _run_tool_loop(query, str(identifier))
    return Command(update={"order_response": response}, goto="synthesizer")
