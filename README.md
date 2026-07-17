# Forge to Notebook

Forge to Notebook is a session-based, multi-agent application that turns a learning request into up to five progressive Jupyter notebooks. A LangGraph supervisor controls clarification, curriculum planning and review, user approval, parallel section generation, notebook assembly, validation, and writing. All model calls go through one Google Gemini service; LangChain is not used.

## Where to run commands

Run every command in this README from the repository root:

```text
/home/abhishek/Desktop/Forge_To_Notebook
```

If the repository is moved, use the directory containing `requirements.txt` and the `app/` folder.

## Project layout

```text
Forge_To_Notebook/
├── app/
│   ├── static/           # Dependency-free chat frontend
│   ├── agents/           # One isolated folder per graph agent
│   │   ├── approval/     # approval.py + approval_prompt.yaml
│   │   ├── assembly/     # assembly.py + assembly_prompt.yaml
│   │   ├── content/      # content.py + content_prompt.yaml
│   │   ├── curriculum/   # curriculum.py + curriculum_prompt.yaml
│   │   ├── finalization/ # finalization.py + finalization_prompt.yaml
│   │   ├── grouper/      # grouper.py + grouper_prompt.yaml
│   │   └── intake/       # intake.py + intake_prompt.yaml
│   ├── config.py         # Central, validated environment configuration
│   ├── graph.py          # StateGraph construction and parallel fan-out
│   ├── llm.py            # Reusable Gemini abstraction
│   ├── main.py           # FastAPI, SSE streaming, and sessions
│   ├── models.py         # Typed state and structured response schemas
│   └── notebooks.py      # Assembly, repair, validation, and writing
├── tests/                # Deterministic unit tests
├── .env.example
├── requirements.txt
└── README.md
```

## Setup

Python 3.12 is recommended.

```bash
cd /home/abhishek/Desktop/Forge_To_Notebook
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and set `GEMINI_API_KEY`. The default model can be changed with `GEMINI_MODEL`. Generated files are written beneath `NOTEBOOK_OUTPUT_DIR/<session-id>/`, preventing sessions from overwriting one another.

## Run

From the repository root, with the virtual environment active:

```bash
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000`. Enter a focused topic, respond to clarification if requested, review the proposed notebook plan, and reply `yes` or `go ahead` to generate it. Any other approval response is treated as revision feedback. Press Enter to send or Shift+Enter for a new line. While the workflow is active, the composer is disabled and Send becomes Stop; stopping clears that session's memory. The interface streams completion status for every node and every generated subtopic.

Interactive API documentation is at `http://127.0.0.1:8000/docs`; health status is at `GET /health`.

## API flow

Create a session:

```bash
curl -X POST http://127.0.0.1:8000/sessions
```

Use the returned ID in a streamed chat request:

```bash
curl -N -X POST http://127.0.0.1:8000/chat \
  -H 'Content-Type: application/json' \
  -d '{"session_id":"YOUR_ID","message":"Teach me LangGraph"}'
```

Send clarification answers, approval, or revision feedback to the same endpoint with the same session ID. Start over and remove all stored in-memory state by deleting the session:

```bash
curl -X DELETE http://127.0.0.1:8000/sessions/YOUR_ID
```

The browser's **New session** button performs that deletion and creates an isolated replacement. Session state is intentionally process-local: restarting the server clears it. For multi-process or restart-persistent deployment, replace the per-session `InMemorySaver` in `app/graph.py` with a database-backed LangGraph checkpointer and add authenticated ownership and retention policies.

## Architecture and state machine

```mermaid
flowchart TD
  U[Chat client] -->|POST /chat| API[FastAPI + SSE]
  API --> O[Intake agent]
  O -->|ambiguous| C[Clarification interrupt]
  C --> P[Curriculum creation]
  O -->|focused| P
  P --> R[Curriculum review]
  R -->|needs work| P
  R --> G[Difficulty grouper]
  G --> A[Approval interrupt]
  A -->|revision| P
  A -->|approved| F[LangGraph parallel fan-out]
  F --> CG[Content generator per subtopic]
  CG --> AS[Notebook assembly]
  AS --> V[Finalization: repair + validate + write]
  V --> D[Generated notebooks]
```

The `Stage` enum makes transitions observable: `START`, `NEEDS_CLARIFICATION`, `PLANNING`, `PLAN_REVIEW`, `WAITING_FOR_APPROVAL`, `PLAN_REVISION`, `GENERATING_CONTENT`, `ASSEMBLING_NOTEBOOKS`, `VALIDATING_NOTEBOOKS`, `WRITING_NOTEBOOKS`, `COMPLETED`, and `ERROR`. Routing is owned by the orchestrator-style graph nodes through explicit `Command` destinations. Content branches communicate only through the reducer-backed shared state.

Agent responsibilities are deliberately narrow:

- Intake detects ambiguity and owns clarification.
- Curriculum creates, independently reviews, and revises the learning plan.
- Grouper creates no more than five notebook groups.
- Approval blocks all content generation until explicit consent.
- Content generator produces one structured section per parallel branch.
- Assembly creates notebook structure; Finalization repairs, validates, and writes it.

## Validation and tests

```bash
pytest -q
```

The validator parses every Python code cell with `ast`, removes exact duplicate imports while preserving order, and validates the final object with `nbformat`. A syntax-invalid model response stops writing and is reported as an SSE error rather than producing a corrupt notebook.

## Configuration

All settings are centralized in `app/config.py` and populated from `.env`: API key, model, temperature, token limit, timeout, output directory, maximum generation concurrency, and log level. Do not commit `.env`; it is ignored by Git.

## Production notes

Run behind an HTTPS reverse proxy, restrict CORS to the frontend origin, authenticate users, apply request and session limits, and use a durable checkpointer/object store before a multi-instance deployment. Structured JSON logs include LLM calls and workflow failures. Gemini calls have a timeout and retry transient connection failures; malformed structured output is rejected by Pydantic.

The implementation follows the official [LangGraph interrupt and thread model](https://docs.langchain.com/oss/python/langgraph/interrupts), [LangGraph parallel graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api), and [Gemini structured-output API](https://ai.google.dev/gemini-api/docs/structured-output).
