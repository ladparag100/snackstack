"""LangGraph assembly for Foodie."""

from __future__ import annotations

import sqlite3

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import START, StateGraph

from foodie.agents import (
    menu_agent_node,
    order_agent_node,
    orchestrator_node,
    synthesizer_node,
)
from foodie.config import CHECKPOINT_DB_PATH
from foodie.state import StackState


def build_graph():
    """Build and compile the Foodie StateGraph.

    Conversation state is checkpointed to a SQLite file so a conversation
    thread survives a process restart, not just an in-memory session.
    """

    workflow = StateGraph(StackState)
    workflow.add_node("orchestrator", orchestrator_node)
    workflow.add_node("menu_agent", menu_agent_node)
    workflow.add_node("order_agent", order_agent_node)
    workflow.add_node("synthesizer", synthesizer_node)

    workflow.add_edge(START, "orchestrator")

    conn = sqlite3.connect(str(CHECKPOINT_DB_PATH), check_same_thread=False)
    checkpointer = SqliteSaver(conn)
    return workflow.compile(checkpointer=checkpointer)
