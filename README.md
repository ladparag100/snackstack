# SnackStack

SnackStack is a CLI-based multi-agent food delivery assistant built with LangGraph,
LangChain, ChromaDB, and OpenAI. It routes user queries to a menu specialist, an
order tracking specialist, or both, then returns one friendly answer.

## Features

- LLM-powered orchestrator with Pydantic structured output
- Menu Agent with ChromaDB RAG over 8 dishes
- Order Agent with order ID, tracking ID, and email lookup
- Human-in-the-loop order lookup using LangGraph `interrupt()` and `Command(resume=...)`
- Optional response synthesizer for combined menu and order queries
- Optional voice input/output using Whisper transcription and OpenAI TTS

## Setup

```bash
cd snackstack
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e .
cp .env.example .env
```

Add your OpenAI API key to `.env`:

```bash
OPENAI_API_KEY=sk-your-key-here
```

For voice mode, install the optional dependencies:

```bash
pip install -e ".[voice]"
```

## Run

```bash
snackstack
```

Or:

```bash
python -m snackstack.main
```

If `OPENAI_API_KEY` is missing, text mode automatically runs a deterministic
local demo so you can test the CLI flow. You can also force that mode:

```bash
snackstack --local-demo
```

Voice modes:

```bash
snackstack --voice-out
snackstack --voice
```

The default speech model is `tts-1` because it is widely available. To use a
newer speech model, set `OPENAI_TTS_MODEL` in `.env`.

## Example Prompts

- `hi`
- `Show me vegan dishes`
- `Indian food under 300`
- `Track order ORD-201`
- `Where is my order?`
- `Check order by email priya@example.com`
- `Pizza options + track ORD-203`
- `reset`

## Project Structure

```text
snackstack/
|-- snackstack/
|   |-- main.py
|   |-- config.py
|   |-- state.py
|   |-- graph.py
|   |-- logger.py
|   |-- agents/
|   |-- data/
|   |-- tools/
|   |-- voice/
|-- pyproject.toml
|-- .env.example
|-- README.md
```

## Notes

The menu vector store is rebuilt in memory on startup. The assignment's optional
parallel dispatch is implemented as sequential dispatch for combined queries:
the orchestrator routes to both agents, the Menu Agent runs first, the Order
Agent runs second, and the Synthesizer merges their responses.

Text mode uses the full LangGraph/OpenAI flow when `OPENAI_API_KEY` is present.
Without a key, it uses the local demo assistant. Voice modes always require an
OpenAI key.
# snackstack
