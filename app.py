"""Streamlit chat UI for Foodie.

Runs the same LangGraph app as the CLI, in-process. Launch with:

    streamlit run app.py
"""

from __future__ import annotations

import uuid
from typing import Any

import streamlit as st
from langchain_core.messages import HumanMessage
from langgraph.types import Command

from foodie.config import has_openai_api_key
from foodie.graph import build_graph

st.set_page_config(page_title="Foodie", page_icon="🍽️", layout="centered")


@st.cache_resource
def get_graph():
    """Build the compiled LangGraph app once per server process."""

    return build_graph()


def _extract_interrupt_prompt(result: dict[str, Any]) -> str | None:
    interrupts = result.get("__interrupt__") if isinstance(result, dict) else None
    if not interrupts:
        return None
    first = interrupts[0]
    return str(getattr(first, "value", first))


def _reset_conversation() -> None:
    st.session_state.thread_id = str(uuid.uuid4())
    st.session_state.messages = []
    st.session_state.pending_interrupt = None


if not has_openai_api_key():
    st.error(
        "OPENAI_API_KEY is not set. Copy .env.example to .env, add your key, "
        "and restart the app."
    )
    st.stop()

st.session_state.setdefault("thread_id", str(uuid.uuid4()))
st.session_state.setdefault("messages", [])
st.session_state.setdefault("pending_interrupt", None)

with st.sidebar:
    st.title("🍽️ Foodie")
    st.caption("Browse the menu, place an order, or track one you already placed.")
    if st.button("New conversation", use_container_width=True):
        _reset_conversation()
        st.rerun()

st.title("Foodie")

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

placeholder = (
    "Please provide the requested details..."
    if st.session_state.pending_interrupt
    else "Ask about the menu, place an order, or track one..."
)

user_input = st.chat_input(placeholder)

if user_input:
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    graph = get_graph()
    config = {"configurable": {"thread_id": st.session_state.thread_id}}

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                if st.session_state.pending_interrupt:
                    result = graph.invoke(Command(resume=user_input), config=config)
                else:
                    result = graph.invoke(
                        {
                            "user_query": user_input,
                            "messages": [HumanMessage(content=user_input)],
                        },
                        config=config,
                    )

                prompt = _extract_interrupt_prompt(result)
                if prompt:
                    st.session_state.pending_interrupt = prompt
                    answer = prompt
                else:
                    st.session_state.pending_interrupt = None
                    answer = result.get(
                        "final_answer", "I could not produce a final answer."
                    )
            except Exception as exc:
                answer = f"Sorry, I hit an error: {exc}"

        st.markdown(answer)

    st.session_state.messages.append({"role": "assistant", "content": answer})
