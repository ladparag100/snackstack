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
from foodie.voice.recorder import transcribe_audio
from foodie.voice.speaker import synthesize_speech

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
    st.session_state.last_audio_bytes = None


def handle_query(user_text: str) -> None:
    """Send a query (typed or transcribed) through the graph and render the reply."""

    st.session_state.messages.append({"role": "user", "content": user_text})
    with st.chat_message("user"):
        st.markdown(user_text)

    graph = get_graph()
    config = {"configurable": {"thread_id": st.session_state.thread_id}}

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                if st.session_state.pending_interrupt:
                    result = graph.invoke(Command(resume=user_text), config=config)
                else:
                    result = graph.invoke(
                        {
                            "user_query": user_text,
                            "messages": [HumanMessage(content=user_text)],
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

        if st.session_state.speak_replies:
            with st.spinner("Generating audio..."):
                try:
                    audio_bytes = synthesize_speech(answer)
                    st.audio(audio_bytes, format="audio/wav", autoplay=True)
                except Exception as exc:
                    st.caption(f"(Could not generate audio: {exc})")

    st.session_state.messages.append({"role": "assistant", "content": answer})


if not has_openai_api_key():
    st.error(
        "OPENAI_API_KEY is not set. Copy .env.example to .env, add your key, "
        "and restart the app."
    )
    st.stop()

st.session_state.setdefault("thread_id", str(uuid.uuid4()))
st.session_state.setdefault("messages", [])
st.session_state.setdefault("pending_interrupt", None)
st.session_state.setdefault("last_audio_bytes", None)
st.session_state.setdefault("speak_replies", False)

with st.sidebar:
    st.title("🍽️ Foodie")
    st.caption("Browse the menu, place an order, or track one you already placed.")
    if st.button("New conversation", use_container_width=True):
        _reset_conversation()
        st.rerun()
    st.session_state.speak_replies = st.checkbox(
        "🔊 Speak responses", value=st.session_state.speak_replies
    )

st.title("Foodie")

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

placeholder = (
    "Please provide the requested details..."
    if st.session_state.pending_interrupt
    else "Ask about the menu, place an order, or track one..."
)

audio_value = st.audio_input("Or ask by voice")
user_input = st.chat_input(placeholder)

if audio_value is not None:
    audio_bytes = audio_value.getvalue()
    if audio_bytes != st.session_state.last_audio_bytes:
        st.session_state.last_audio_bytes = audio_bytes
        with st.spinner("Transcribing..."):
            try:
                transcribed = transcribe_audio(audio_bytes)
            except Exception as exc:
                transcribed = ""
                st.error(f"Could not transcribe audio: {exc}")
        if transcribed.strip():
            handle_query(transcribed.strip())

if user_input:
    handle_query(user_input)
