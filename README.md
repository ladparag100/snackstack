# Foodie

Foodie is a **multi-agent, multi-modal** food ordering assistant. You can
browse a menu across 10 cuisines, ask for recommendations, place a new
order, and track an existing one — all through natural conversation, in a
CLI or a Streamlit web UI, with both **text and voice** as first-class
input/output. Under the hood it's a LangGraph graph of cooperating LLM
agents backed by a real SQLite database, not a script with a hardcoded
response table.

"Multi-agent" means specialized LLM agents (menu, order, routing, and
response-merging) cooperate on one request instead of a single monolithic
prompt. "Multi-modal" here means multiple input/output modalities — typed
text and spoken audio both drive the same underlying agents; audio is
transcribed to text before routing and, optionally, the final text reply is
synthesized back to speech.

## What it does

- **Browse the menu** — ask about dishes, cuisines, prices, ratings, or
  dietary preferences ("Show me vegan dishes", "Indian food under 300",
  "What cuisines do you have?"). Results come back as a formatted table when
  there's more than one dish.
- **Place an order** — name a dish (even informally, e.g. "cheeseburger"
  resolves to "Classic Cheeseburger") plus your name and email, and Foodie
  creates a real order with a generated order ID and tracking ID.
- **Track an order** — by order ID, tracking ID, or email. If you don't
  provide one, Foodie pauses the conversation and asks for it before
  continuing (a genuine LangGraph human-in-the-loop interrupt, not a
  scripted prompt).
- **Follow-up naturally** — Foodie remembers recent conversation turns, so
  if it asks "what's your name and email?", replying with just those two
  things completes the order you were already talking about.
- **Talk to it by voice** — in the CLI (microphone in/speaker out) or in the
  Streamlit UI (record with the mic icon inside the chat box; optionally
  have replies read back to you).

## Architecture

Foodie is a [LangGraph](https://github.com/langchain-ai/langgraph)
`StateGraph` of four LLM nodes, framed by an optional voice layer on the way
in and out. Every graph node reasons with the same chat model — OpenAI
**`gpt-4o`** by default (`OPENAI_MODEL` in `.env`) — while voice uses two
separate, purpose-built OpenAI models (Whisper for speech-to-text, TTS for
text-to-speech), not `gpt-4o` itself:

```text
 🎤 spoken input                                          🔊 spoken reply
 Whisper "whisper-1"                                      OpenAI TTS "tts-1"
 (speech → text)                                           (text → speech)
        │                                                        ▲
        ▼                                                        │
   user's text ──────────────────────────────────────────────────┘
        │                                                         │
        ▼                                                         │
        ┌───────────────┐                                        │
        │ orchestrator  │  gpt-4o + Pydantic structured output;  │
        └──────┬────────┘  routes to one or both agents below.   │
               │                                                  │
      ┌────────┴─────────┐                                       │
      ▼                  ▼                                       │
┌───────────┐      ┌─────────────┐                                │
│ menu_agent│      │ order_agent │  Each is a gpt-4o tool-calling  │
└─────┬─────┘      └──────┬──────┘  ReAct-style loop (LLM + bound  │
      │                   │         tools, up to 5 iterations).   │
      └─────────┬─────────┘                                       │
                ▼                                                 │
        ┌───────────────┐                                        │
        │  synthesizer  │  gpt-4o merges both replies into one    │
        └──────┬────────┘  response when both agents ran; passes  │
               │            a single agent's reply through as-is  │
               │            otherwise. Appends the final reply    │
               │            back into conversation history.       │
               └───────────────────── final text reply ───────────┘
```

Text-only conversations (CLI without `--voice`, or typing in the Streamlit
box) skip the Whisper/TTS steps entirely and enter/exit the graph as plain
text.

- **Orchestrator** (`foodie/agents/orchestrator.py`) — decides `menu_agent`,
  `order_agent`, or both, using a structured-output call (Pydantic
  `RouteDecision`) plus the recent conversation, not just the latest
  message. A deterministic override short-circuits the LLM for one specific,
  high-stakes pattern: if Foodie's last reply asked for an email and this
  message contains one, it always routes to `order_agent` — continuing the
  order flow — rather than relying on the LLM to infer that every time.
- **Menu Agent** (`foodie/agents/menu_agent.py`) — binds two tools:
  `search_menu_catalog` (Chroma vector search over the menu, with a
  deterministic keyword-search fallback if retrieval fails) and
  `list_available_cuisines` (distinct cuisines straight from the database).
- **Order Agent** (`foodie/agents/order_agent.py`) — binds `get_order_status`
  (lookup by order ID / tracking ID / email) and `place_order` (creates a
  new order, fuzzy-matching whatever dish name the user gave against the
  real menu). Only pauses the graph with `interrupt()` for a missing
  identifier when the request actually reads as tracking an existing order
  — placing a new order never needs one.
- **Synthesizer** (`foodie/agents/synthesizer.py`) — combines both
  specialists' replies with an LLM call when both ran, or passes a single
  agent's reply through otherwise.

State (`foodie/state.py`) flows through LangGraph's typed `StackState`,
checkpointed after every step so a conversation thread can be resumed
exactly where it paused (used for both the tracking interrupt and normal
multi-turn continuity).

## Voice / audio input & output

Audio is a second modality on top of the same text-based graph above — it
never reaches the LLM agents as audio; it's converted to text first and
converted back to speech last.

**Input (speech → text):**
- Model: OpenAI **Whisper (`whisper-1`)**, called via
  `foodie/voice/recorder.py:transcribe_audio()`.
- Language is pinned rather than auto-detected — `OPENAI_TRANSCRIBE_LANGUAGE`
  (default `en`) is passed as the `language` parameter on every
  transcription call. Auto-detection was tried first and turned out to
  drift across languages on short/noisy microphone clips; set it to `""` to
  restore auto-detect.
- **CLI**: `foodie --voice` records a fixed-length clip from the local
  microphone via `sounddevice`/`soundfile` (`transcribe_microphone()`),
  writes it to a temp WAV file, then calls `transcribe_audio()`.
- **Streamlit**: the mic icon is built into the chat box itself —
  `st.chat_input(accept_audio=True)` (Streamlit 1.60+) — no separate
  recorder widget. The returned `ChatInputValue.audio` (an in-memory WAV
  upload) is passed straight to `transcribe_audio()`; no local audio
  library is involved, since the browser does the actual recording.

**Output (text → speech):**
- Model: OpenAI **TTS** (`tts-1` by default, overridable with
  `OPENAI_TTS_MODEL`), called via
  `foodie/voice/speaker.py:synthesize_speech()`, which returns raw WAV
  bytes.
- **CLI**: `foodie --voice` / `--voice-out` play those bytes through the
  local speakers with `sounddevice`/`soundfile` (`speak_text()`).
- **Streamlit**: the sidebar "🔊 Speak responses" toggle passes the same WAV
  bytes to `st.audio(..., autoplay=True)`, which plays in the browser — again
  with no local audio library needed.

This split — `sounddevice`/`soundfile` only for the CLI's *local* mic/speaker
access, versus plain OpenAI API calls for transcription/synthesis
everywhere — is why the Streamlit deployment (`requirements.txt`) doesn't
need the `voice` dependency group or a system-level PortAudio install at
all: `foodie/voice/recorder.py` and `speaker.py` only import
`sounddevice`/`soundfile` lazily, inside the CLI-only functions.

## Tech stack

| Layer | Technology | Notes |
|---|---|---|
| Agent orchestration | [LangGraph](https://github.com/langchain-ai/langgraph) | `StateGraph` with `Command`-based routing and `interrupt()`/`Command(resume=...)` for human-in-the-loop |
| LLM framework | [LangChain](https://github.com/langchain-ai/langchain) (`langchain-core`, `langchain-openai`, `langchain-community`) | Tool binding, structured output, prompt/message plumbing |
| LLM | OpenAI `gpt-4o` (default, via `ChatOpenAI`) | Overridable with `OPENAI_MODEL` |
| Embeddings | OpenAI `text-embedding-3-small` (default) | Overridable with `OPENAI_EMBEDDING_MODEL` |
| Vector store | [ChromaDB](https://www.trychroma.com/) via `langchain-chroma` | Persisted to `var/chroma`; rebuilt only when the catalog size changes |
| Relational database | SQLite via [SQLAlchemy](https://www.sqlalchemy.org/) 2.0 ORM | `var/foodie.db` — menu catalog and orders |
| Conversation checkpoints | `langgraph-checkpoint-sqlite` (`SqliteSaver`) | `var/checkpoints.db` — LangGraph thread state |
| Structured output validation | [Pydantic](https://docs.pydantic.dev/) v2 | Orchestrator's `RouteDecision` schema |
| Web UI | [Streamlit](https://streamlit.io/) 1.60+ | `app.py`; native `st.chat_input(accept_audio=True)` mic + `st.audio` autoplay for TTS |
| CLI | Python `argparse` + REPL | `foodie/main.py` |
| Voice (CLI) | OpenAI Whisper (`whisper-1`) transcription, OpenAI TTS (`tts-1` default) | Optional `voice` dependency group: `sounddevice`, `soundfile`, `numpy` |
| Voice (Streamlit) | Same OpenAI Whisper/TTS calls, no local audio libraries | Browser mic via `st.chat_input`, playback via `st.audio` — no PortAudio dependency |
| Testing | [pytest](https://pytest.org/) | `tests/`, isolated in-memory SQLite per test |
| Packaging | Hatchling (PEP 517 build backend) | `pyproject.toml`; console script `foodie` |
| Deployment | Streamlit Community Cloud | `requirements.txt` + `runtime.txt` (pinned to Python 3.11) |

**Why these choices:**
- **LangGraph over a plain LangChain chain** — the app needs branching
  (menu vs. order vs. both), a pause-and-resume step (asking for a missing
  order identifier mid-conversation), and per-node state — all first-class
  LangGraph concepts.
- **SQLite over an in-memory dict** — menu items and orders need to survive
  a process restart and be shared correctly across Streamlit's rerun model;
  SQLite is the simplest real database that satisfies that without standing
  up separate infrastructure. (See "Known limitations" for when to graduate
  to Postgres.)
- **Chroma over a plain keyword filter** — menu search should understand
  natural language ("something light and vegan") — a fallback keyword
  search still exists for resilience if retrieval fails.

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

Optional `.env` overrides (see `.env.example`):

| Variable | Default | Purpose |
|---|---|---|
| `OPENAI_MODEL` | `gpt-4o` | Chat model used by every agent node |
| `OPENAI_EMBEDDING_MODEL` | `text-embedding-3-small` | Embedding model for the menu vector store |
| `OPENAI_TTS_MODEL` | `tts-1` | Text-to-speech model for voice output |
| `OPENAI_TRANSCRIBE_LANGUAGE` | `en` | Pins Whisper to a language instead of auto-detecting (set to `""` to auto-detect) |

For voice mode in the CLI, install the optional dependencies:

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
foodie --voice-out   # type, hear replies spoken back
foodie --voice       # speak and hear replies spoken back
```

The Streamlit UI has its own voice controls built in: a mic icon inside the
chat input box, and a "🔊 Speak responses" toggle in the sidebar.

## Example prompts

- `Show me vegan dishes`
- `What cuisines do you have?`
- `Indian food under 300`
- `Order 2 Paneer Tikka for John Doe, john@example.com`
- `Track order ORD-201`
- `Where is my order?`
- `Check order by email priya@example.com`
- `Pizza options + track ORD-203`
- `reset` (CLI only — starts a new conversation thread)

## Data & persistence

- `foodie/db/` holds the SQLAlchemy models (`MenuItem`, `Order`) and session
  management. On first run, `var/foodie.db` is created and seeded from
  `foodie/db/seed_data.py` (24 dishes across 10 cuisines, 5 sample orders).
- Menu-item seeding is **additive**: adding new dishes to `seed_data.py` and
  redeploying inserts just the new rows into an existing database — it
  never wipes or duplicates data. Orders are only seeded when that table is
  completely empty, since real placed orders must never be touched.
- The menu's Chroma vector index is persisted under `var/chroma` and is only
  rebuilt when the catalog size changes, not on every startup.
- LangGraph conversation checkpoints are persisted to `var/checkpoints.db`,
  so a conversation thread survives a process restart as long as you keep
  using the same `thread_id`.
- The `var/` directory is gitignored; delete it to reset all local data back
  to the seed catalog and orders.

## Project structure

```text
foodie/
|-- app.py                   # Streamlit UI
|-- foodie/
|   |-- main.py               # CLI entry point
|   |-- config.py             # Env/config, model + path constants
|   |-- state.py              # LangGraph state schema + recent_messages()
|   |-- graph.py              # StateGraph assembly + SQLite checkpointer
|   |-- logger.py
|   |-- agents/                # orchestrator, menu_agent, order_agent, synthesizer, prompts
|   |-- data/                  # DB-backed data access functions (menu, orders)
|   |-- db/                    # SQLAlchemy models, session management, seed data
|   |-- tools/                 # LangChain @tool functions + Chroma RAG setup
|   |-- voice/                 # Whisper transcription, OpenAI TTS synthesis
|-- tests/
|-- pyproject.toml
|-- requirements.txt           # For Streamlit Community Cloud deployment
|-- runtime.txt                # Pins deployment to Python 3.11
|-- .env.example
|-- README.md
```

## Testing

```bash
pip install -e ".[dev]"
pytest
```

Tests use an isolated in-memory SQLite database per test (see
`tests/conftest.py`) and cover the deterministic parts of the system:
identifier extraction, order lookup/creation, menu search, and cuisine
listing. They do not call the OpenAI API.

## Known limitations

- Agents use the last 12 messages of conversation history
  (`state.recent_messages`) as context, so short follow-up replies (e.g.
  answering "what's your name and email?" with just a name and email) are
  understood in context. Very long conversations still fall outside that
  window, so if a request drops off after many turns, restate the details.
- SQLite is fine for a single-instance deployment; a multi-instance/production
  deployment would want Postgres instead.

## Notes

The orchestrator routes a query to one or both specialist agents. When both
run, the Menu Agent runs first, the Order Agent runs second, and the
Synthesizer merges their responses into one reply.
