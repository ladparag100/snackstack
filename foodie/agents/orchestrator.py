"""Orchestrator node for query routing."""

from __future__ import annotations

import re
from typing import Literal

from langchain_core.messages import AIMessage, BaseMessage, SystemMessage
from langgraph.types import Command
from pydantic import BaseModel, Field, field_validator

from foodie.agents.prompts import ORCHESTRATOR_PROMPT
from foodie.config import get_llm
from foodie.state import AgentName, StackState, recent_messages
from foodie.tools.order_tools import EMAIL_RE

# "email" only ever appears in this app's own text in order tracking/placement
# contexts (get_order_status and place_order prompts). If Foodie's last reply
# mentioned it and the user's next message contains an email address, that is
# reliably a continuation of the order flow - route there directly instead of
# leaving it to the LLM router's judgment call, which has proven unreliable
# for this specific "answering the question we just asked" pattern.
ASKED_FOR_EMAIL_RE = re.compile(r"\bemail\b", re.IGNORECASE)


def _last_ai_message(history: list[BaseMessage]) -> str:
    for message in reversed(history):
        if isinstance(message, AIMessage):
            return str(message.content)
    return ""


def _is_continuing_order_flow(state: StackState) -> bool:
    history = recent_messages(state)
    last_ai_text = _last_ai_message(history[:-1])
    return bool(
        ASKED_FOR_EMAIL_RE.search(last_ai_text)
        and EMAIL_RE.search(state["user_query"])
    )


class RouteDecision(BaseModel):
    """Structured routing decision returned by the LLM."""

    agents: list[Literal["menu_agent", "order_agent"]] = Field(
        description="One or both specialist agents that should handle the query."
    )
    reasoning: str = Field(description="Brief reason for the routing decision.")

    @field_validator("agents", mode="before")
    @classmethod
    def normalize_agents(cls, agents) -> list[str]:
        if isinstance(agents, str):
            agents = [agents]
        valid = [agent for agent in agents if agent in {"menu_agent", "order_agent"}]
        return valid or ["menu_agent"]


def orchestrator_node(state: StackState) -> Command:
    """Route the user query to one or more specialist agents.

    Uses recent conversation history, not just the latest message, so a
    short follow-up reply is classified in context (e.g. a name-and-email
    reply to "who is this order for?" is still an order-placement
    continuation, not a bare order lookup).
    """

    if _is_continuing_order_flow(state):
        route: list[AgentName] = ["order_agent"]
        reasoning = "Foodie's last reply asked for an email; this message supplies one."
    else:
        router = get_llm().with_structured_output(RouteDecision)
        decision = router.invoke(
            [SystemMessage(content=ORCHESTRATOR_PROMPT), *recent_messages(state)]
        )
        route = list(dict.fromkeys(decision.agents))
        reasoning = decision.reasoning

    first_agent = "order_agent" if route == ["order_agent"] else "menu_agent"

    return Command(
        update={
            "route": route,
            "route_reasoning": reasoning,
            "menu_response": "",
            "order_response": "",
            "final_answer": "",
        },
        goto=first_agent,
    )
