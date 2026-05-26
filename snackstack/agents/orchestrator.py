"""Orchestrator node for query routing."""

from __future__ import annotations

from typing import Literal

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.types import Command
from pydantic import BaseModel, Field, field_validator

from snackstack.agents.prompts import ORCHESTRATOR_PROMPT
from snackstack.config import get_llm
from snackstack.state import AgentName, StackState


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
    """Route the user query to one or more specialist agents."""

    query = state["user_query"]
    router = get_llm().with_structured_output(RouteDecision)
    decision = router.invoke(
        [SystemMessage(content=ORCHESTRATOR_PROMPT), HumanMessage(content=query)]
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
