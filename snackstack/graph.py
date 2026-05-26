"""LangGraph assembly for SnackStack."""

from __future__ import annotations

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import START, StateGraph

from snackstack.agents import (
    menu_agent_node,
    order_agent_node,
    orchestrator_node,
    synthesizer_node,
)
from snackstack.state import StackState


def build_graph():
    """Build and compile the SnackStack StateGraph."""

    workflow = StateGraph(StackState)
    workflow.add_node("orchestrator", orchestrator_node)
    workflow.add_node("menu_agent", menu_agent_node)
    workflow.add_node("order_agent", order_agent_node)
    workflow.add_node("synthesizer", synthesizer_node)

    workflow.add_edge(START, "orchestrator")

    memory = MemorySaver()
    return workflow.compile(checkpointer=memory)
