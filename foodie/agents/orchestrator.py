"""Orchestrator node for query routing."""

from __future__ import annotations

from typing import Literal

from langchain_core.messages import SystemMessage
from langgraph.types import Command
from pydantic import BaseModel, Field, field_validator

from foodie.agents.prompts import ORCHESTRATOR_PROMPT
from foodie.config import get_llm
from foodie.state import AgentName, StackState, recent_messages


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

    router = get_llm().with_structured_output(RouteDecision)
    decision = router.invoke(
        [SystemMessage(content=ORCHESTRATOR_PROMPT), *recent_messages(state)]
    )
    route: list[AgentName] = list(dict.fromkeys(decision.agents))
    first_agent = "order_agent" if route == ["order_agent"] else "menu_agent"

    return Command(
        update={
            "route": route,
            "route_reasoning": decision.reasoning,
            "menu_response": "",
            "order_response": "",
            "final_answer": "",
        },
        goto=first_agent,
    )
