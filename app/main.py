"""FastAPI application and streaming session API."""
from __future__ import annotations

import json
import logging
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, AsyncIterator

import structlog
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from langgraph.types import Command

from app.agents import Agents
from app.config import get_settings
from app.graph import build_graph, initial_state
from app.llm import ContentGenerationService
from app.models import ChatRequest

settings = get_settings()
logging.basicConfig(level=settings.log_level.upper(), format="%(message)s")
structlog.configure(processors=[structlog.processors.TimeStamper(fmt="iso"), structlog.processors.JSONRenderer()])
log = structlog.get_logger()


@dataclass
class Session:
    graph: Any
    waiting: bool = False


sessions: dict[str, Session] = {}
app = FastAPI(title="Forge to Notebook", version="1.0.0")
static_dir = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=static_dir), name="static")


def sse(event: str, payload: Any) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, default=str)}\n\n"


@app.get("/", include_in_schema=False)
async def index() -> FileResponse:
    return FileResponse(static_dir / "index.html")


@app.post("/sessions", status_code=201)
async def create_session() -> dict[str, str]:
    session_id = str(uuid.uuid4())
    llm = ContentGenerationService(settings)
    sessions[session_id] = Session(build_graph(Agents(llm), settings))
    return {"session_id": session_id}


@app.delete("/sessions/{session_id}", status_code=204)
async def delete_session(session_id: str) -> None:
    if sessions.pop(session_id, None) is None:
        raise HTTPException(status_code=404, detail="Session not found")


@app.post("/chat")
async def chat(request: ChatRequest) -> StreamingResponse:
    session = sessions.get(request.session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Create a session first")
    config = {"configurable": {"thread_id": request.session_id}, "max_concurrency": settings.max_parallel_generations}
    graph_input: Any
    if session.waiting:
        graph_input = Command(resume=request.message)
        session.waiting = False
    else:
        snapshot = await session.graph.aget_state(config)
        if snapshot.values:
            raise HTTPException(status_code=409, detail="This session is complete; start a new session")
        output = settings.notebook_output_dir / request.session_id
        graph_input = initial_state(request.message, output)

    async def events() -> AsyncIterator[str]:
        try:
            yield sse("status", {"node": "workflow", "status": "started"})
            async for chunk in session.graph.astream(graph_input, config=config, stream_mode="updates"):
                for node, update in chunk.items():
                    if node == "__interrupt__":
                        session.waiting = True
                        values = [getattr(item, "value", item) for item in update]
                        yield sse("interrupt", values[0] if len(values) == 1 else values)
                    else:
                        payload: dict[str, Any] = {"node": node, "status": "completed"}
                        if isinstance(update, dict) and update.get("assistant_response"):
                            payload["assistant_response"] = update["assistant_response"]
                        if node == "generate_content" and isinstance(update, dict):
                            sections = update.get("generated_sections", [])
                            if sections:
                                payload["subtopic"] = sections[0].get("subtopic")
                        if node == "finalization_write" and isinstance(update, dict):
                            payload["notebook_locations"] = update.get("notebook_locations", [])
                        yield sse("status", payload)
            if not session.waiting:
                yield sse("complete", {"status": "completed"})
        except Exception as exc:
            log.exception("workflow_failed", session_id=request.session_id, error=str(exc))
            yield sse("error", {"message": str(exc)})

    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
