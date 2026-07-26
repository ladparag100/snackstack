"""CLI entry point for Foodie."""

from __future__ import annotations

import argparse
import uuid
from dataclasses import dataclass, field
from typing import Any

from langchain_core.messages import HumanMessage
from langgraph.types import Command

from foodie.config import has_openai_api_key
from foodie.graph import build_graph
from foodie.logger import setup_logger

SETUP_MESSAGE = (
    "OPENAI_API_KEY is not set. Copy .env.example to .env, add your key, and "
    "try again."
)


def _extract_interrupt_prompt(result: dict[str, Any]) -> str | None:
    interrupts = result.get("__interrupt__") if isinstance(result, dict) else None
    if not interrupts:
        return None

    first = interrupts[0]
    value = getattr(first, "value", first)
    return str(value)


@dataclass
class FoodieAssistant:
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


def run_text_loop(verbose: bool = False) -> None:
    """Run the interactive Foodie REPL."""

    logger = setup_logger(verbose=verbose)
    assistant = FoodieAssistant(verbose=verbose)

    print("Foodie is ready. Ask about food or orders. Type 'quit' to exit.")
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
            logger.exception("Foodie failed")
            answer = f"Sorry, I hit an error: {exc}"

        print(f"\nFoodie: {answer}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Foodie food delivery assistant")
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
    args = parser.parse_args()

    if not has_openai_api_key():
        raise SystemExit(SETUP_MESSAGE)

    if args.voice:
        from foodie.voice.recorder import transcribe_microphone
        from foodie.voice.speaker import speak_text

        assistant = FoodieAssistant(verbose=args.verbose)
        print("Foodie voice mode is ready. Press Ctrl+C to exit.")
        while True:
            query = transcribe_microphone()
            print(f"\nYou: {query}")
            answer = assistant.ask(query)
            print(f"Foodie: {answer}")
            speak_text(answer)
    elif args.voice_out:
        from foodie.voice.speaker import speak_text

        assistant = FoodieAssistant(verbose=args.verbose)
        print("Foodie is ready. Type 'quit' to exit.")
        while True:
            query = input("\nYou: ").strip()
            if query.lower() in {"quit", "exit"}:
                break
            if query.lower() == "reset":
                assistant.reset()
                print("Conversation reset.")
                continue
            answer = assistant.ask(query)
            print(f"\nFoodie: {answer}")
            speak_text(answer)
    else:
        run_text_loop(verbose=args.verbose)


if __name__ == "__main__":
    main()
