# Foodie

Foodie is a multi-agent food ordering assistant built with LangGraph,
LangChain, ChromaDB, and OpenAI. It routes user queries to a menu specialist,
an order specialist, or both, then returns one coherent answer. It ships with
both a CLI and a Streamlit chat UI, backed by a real SQLite database.

## Features

- LLM-powered orchestrator with Pydantic structured output, routing between
  a menu agent and an order agent
- Menu Agent with Chroma RAG over the menu catalog (persisted to disk)
- Order Agent that both looks up existing orders (by order ID, tracking ID,
  or email) and places new ones
- Human-in-the-loop order lookup using LangGraph `interrupt()` and
  `Command(resume=...)`
- Response synthesizer for queries that touch both menu and orders
- Menu catalog and orders are stored in SQLite (`var/foodie.db`), so data
  survives restarts; conversation checkpoints are also persisted to SQLite
- Streamlit chat UI (`app.py`), talking to the same LangGraph app in-process
- Optional voice input/output in the CLI, using Whisper transcription and
  OpenAI TTS

## Setup

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e ".[ui,dev]"
cp .env.example .env
```

Add your OpenAI API key to `.env`:

```bash
OPENAI_API_KEY=sk-your-key-here
```

Foodie requires a valid `OPENAI_API_KEY` to run — there is no offline demo
mode. Both the CLI and the Streamlit app fail fast with a setup message if
the key is missing.

For voice mode, install the optional dependencies:

```bash
pip install -e ".[voice]"
```

## Run

CLI:

```bash
foodie
```

Streamlit UI:

```bash
streamlit run app.py
```

Voice modes (CLI only):

```bash
foodie --voice-out
foodie --voice
```

The default speech model is `tts-1` because it is widely available. To use a
newer speech model, set `OPENAI_TTS_MODEL` in `.env`.

## Example Prompts

- `Show me vegan dishes`
- `Indian food under 300`
- `Order 2 Paneer Tikka for John Doe, john@example.com`
- `Track order ORD-201`
- `Where is my order?`
- `Check order by email priya@example.com`
- `Pizza options + track ORD-203`
- `reset` (CLI only — starts a new conversation thread)

## Data & persistence

- `foodie/db/` holds the SQLAlchemy models and session management. On first
  run, `var/foodie.db` is created and seeded from `foodie/db/seed_data.py`.
- The menu's Chroma vector index is persisted under `var/chroma` and is only
  rebuilt when the catalog size changes, not on every startup.
- LangGraph conversation checkpoints are persisted to `var/checkpoints.db`,
  so a conversation thread survives a process restart as long as you keep
  using the same `thread_id`.
- The `var/` directory is gitignored; delete it to reset all local data back
  to the seed catalog and orders.

## Project Structure

```text
foodie/
|-- app.py                  # Streamlit UI
|-- foodie/
|   |-- main.py              # CLI entry point
|   |-- config.py
|   |-- state.py
|   |-- graph.py
|   |-- logger.py
|   |-- agents/
|   |-- data/                # DB-backed data access functions
|   |-- db/                  # SQLAlchemy models, session, seed data
|   |-- tools/
|   |-- voice/
|-- tests/
|-- pyproject.toml
|-- .env.example
|-- README.md
```

## Testing

```bash
pip install -e ".[dev]"
pytest
```

## Known limitations

- Agents use the last 12 messages of conversation history (`state.recent_
  messages`) as context, so short follow-up replies (e.g. answering "what's
  your name and email?" with just a name and email) are understood in
  context. Very long conversations still fall outside that window, so if a
  request drops off after many turns, restate the details.
- SQLite is fine for a single-instance deployment; a multi-instance/production
  deployment would want Postgres instead.

## Notes

The orchestrator routes a query to one or both specialist agents. When both
run, the Menu Agent runs first, the Order Agent runs second, and the
Synthesizer merges their responses into one reply.
