"""Response synthesizer node."""

from __future__ import annotations

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.types import Command

from snackstack.agents.prompts import SYNTHESIZER_PROMPT
from snackstack.config import get_llm
from snackstack.state import StackState


def synthesizer_node(state: StackState) -> Command:
    """Merge specialist responses into the final assistant answer."""

    menu_response = state.get("menu_response", "")
    order_response = state.get("order_response", "")

    if menu_response and not order_response:
        combined = menu_response
    elif order_response and not menu_response:
        combined = order_response
    else:
        prompt = (
            "Menu Agent response:\n"
            f"{menu_response}\n\n"
            "Order Agent response:\n"
            f"{order_response}\n\n"
            "Return one final SnackStack response."
        )
        ai_message = get_llm().invoke(
            [SystemMessage(content=SYNTHESIZER_PROMPT), HumanMessage(content=prompt)]
        )
        combined = str(ai_message.content)

    return Command(update={"final_answer": combined}, goto="__end__")
