"""CLI entry point for SnackStack."""

from __future__ import annotations

import argparse
import uuid
from dataclasses import dataclass, field
from typing import Any

from langchain_core.messages import HumanMessage
from langgraph.types import Command

from snackstack.config import has_openai_api_key
from snackstack.graph import build_graph
from snackstack.local_demo import LocalDemoAssistant
from snackstack.logger import setup_logger


def _extract_interrupt_prompt(result: dict[str, Any]) -> str | None:
    interrupts = result.get("__interrupt__") if isinstance(result, dict) else None
    if not interrupts:
        return None

    first = interrupts[0]
    value = getattr(first, "value", first)
    return str(value)


@dataclass
class SnackStackAssistant:
    """Thin wrapper around the compiled LangGraph app."""

    verbose: bool = False
    graph: Any = field(default_factory=build_graph)
    thread_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    @property
    def config(self) -> dict:
        return {"configurable": {"thread_id": self.thread_id}}

    def reset(self) -> None:
        self.thread_id = str(uuid.uuid4())

    def ask(self, query: str) -> str:
        """Invoke the graph and handle any human-in-the-loop interruptions."""

        result = self.graph.invoke(
            {"user_query": query, "messages": [HumanMessage(content=query)]},
            config=self.config,
        )

        while True:
            prompt = _extract_interrupt_prompt(result)
            if not prompt:
                break

            answer = input(f"{prompt}\n> ").strip()
            result = self.graph.invoke(Command(resume=answer), config=self.config)

        return result.get("final_answer", "I could not produce a final answer.")


def run_text_loop(verbose: bool = False, local_demo: bool = False) -> None:
    """Run the interactive SnackStack REPL."""

    logger = setup_logger(verbose=verbose)
    use_local_demo = local_demo or not has_openai_api_key()
    assistant = LocalDemoAssistant() if use_local_demo else SnackStackAssistant(verbose=verbose)

    if use_local_demo:
        print("SnackStack is ready in local demo mode. Add OPENAI_API_KEY for LLM/RAG mode.")
    else:
        print("SnackStack is ready. Ask about food or orders. Type 'quit' to exit.")
    while True:
        try:
            query = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            return

        if not query:
            continue
        if query.lower() in {"quit", "exit"}:
            print("Goodbye!")
            return
        if query.lower() == "reset":
            assistant.reset()
            print("Conversation reset.")
            continue

        try:
            answer = assistant.ask(query)
        except Exception as exc:
            logger.exception("SnackStack failed")
            answer = f"Sorry, I hit an error: {exc}"

        print(f"\nSnackStack: {answer}")


def main() -> None:
    parser = argparse.ArgumentParser(description="SnackStack food delivery assistant")
    parser.add_argument("--verbose", action="store_true", help="Enable debug logging")
    parser.add_argument(
        "--voice",
        action="store_true",
        help="Run full voice mode. Requires optional voice dependencies.",
    )
    parser.add_argument(
        "--voice-out",
        action="store_true",
        help="Read text input but speak responses. Requires optional voice dependencies.",
    )
    parser.add_argument(
        "--local-demo",
        action="store_true",
        help="Run a deterministic no-network demo without OpenAI.",
    )
    args = parser.parse_args()

    if args.voice:
        if not has_openai_api_key():
            raise RuntimeError("Voice mode requires OPENAI_API_KEY in .env or the environment.")
        from snackstack.voice.recorder import transcribe_microphone
        from snackstack.voice.speaker import speak_text

        assistant = SnackStackAssistant(verbose=args.verbose)
        print("SnackStack voice mode is ready. Press Ctrl+C to exit.")
        while True:
            query = transcribe_microphone()
            print(f"\nYou: {query}")
            answer = assistant.ask(query)
            print(f"SnackStack: {answer}")
            speak_text(answer)
    elif args.voice_out:
        if not has_openai_api_key():
            raise RuntimeError("Voice output requires OPENAI_API_KEY in .env or the environment.")
        from snackstack.voice.speaker import speak_text

        assistant = SnackStackAssistant(verbose=args.verbose)
        print("SnackStack is ready. Type 'quit' to exit.")
        while True:
            query = input("\nYou: ").strip()
            if query.lower() in {"quit", "exit"}:
                break
            if query.lower() == "reset":
                assistant.reset()
                print("Conversation reset.")
                continue
            answer = assistant.ask(query)
            print(f"\nSnackStack: {answer}")
            speak_text(answer)
    else:
        run_text_loop(verbose=args.verbose, local_demo=args.local_demo)


if __name__ == "__main__":
    main()
