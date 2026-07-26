"""Menu agent node."""

from __future__ import annotations

from langchain_core.messages import BaseMessage, SystemMessage, ToolMessage
from langgraph.types import Command

from foodie.agents.prompts import MENU_AGENT_PROMPT
from foodie.config import get_llm
from foodie.state import StackState, recent_messages
from foodie.tools.menu_tools import MENU_TOOLS

MAX_TOOL_ITERATIONS = 5


def _run_tool_loop(history: list[BaseMessage]) -> str:
    llm = get_llm().bind_tools(MENU_TOOLS)
    messages = [SystemMessage(content=MENU_AGENT_PROMPT), *history]

    for _ in range(MAX_TOOL_ITERATIONS):
        ai_message = llm.invoke(messages)
        messages.append(ai_message)

        tool_calls = getattr(ai_message, "tool_calls", None) or []
        if not tool_calls:
            return str(ai_message.content)

        for tool_call in tool_calls:
            tool = {tool.name: tool for tool in MENU_TOOLS}[tool_call["name"]]
            result = tool.invoke(tool_call["args"])
            messages.append(
                ToolMessage(content=str(result), tool_call_id=tool_call["id"])
            )

    return (
        "I found several menu options, but I need to narrow that down. Could you "
        "tell me a cuisine, dietary preference, or budget?"
    )


def menu_agent_node(state: StackState) -> Command:
    """Answer menu-related questions."""

    response = _run_tool_loop(recent_messages(state))
    route = state.get("route", [])
    goto = "order_agent" if "order_agent" in route and not state.get("order_response") else "synthesizer"
    return Command(update={"menu_response": response}, goto=goto)
