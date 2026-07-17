"""Explicit LangGraph workflow construction."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from app.agents import Agents
from app.config import Settings
from app.models import GraphState, Stage


def build_graph(agents: Agents, settings: Settings) -> Any:
    """Build one isolated, checkpointed graph for a user session."""

    async def dispatch_content(state: GraphState) -> dict[str, Any]:
        return {"stage": Stage.GENERATING_CONTENT}

    async def out_of_scope(state: GraphState) -> dict[str, Any]:
        return {
            "stage": Stage.COMPLETED,
            "assistant_response": (
                "I’m a learning agent designed to help you understand Python, AI, data science, "
                "programming, and related technical concepts through interactive Python notebooks. "
                "Please ask me about a coding or technical topic you would like to learn."
            ),
        }

    def fan_out(state: GraphState) -> list[Send]:
        topics = [topic for group in state["notebook_plan"]["notebooks"] for topic in group["subtopics"]]
        return [Send("generate_content", {"subtopic": topic, "curriculum": state["curriculum"], "user_preferences": state["user_preferences"], "clarification_context": state.get("clarification_context", {})}) for topic in topics]

    builder = StateGraph(GraphState)
    builder.add_node("intake", agents.intake.analyze)
    builder.add_node("out_of_scope", out_of_scope)
    builder.add_node("clarification", agents.intake.clarify)
    builder.add_node("curriculum", agents.curriculum.create_or_revise)
    builder.add_node("curriculum_review", agents.curriculum.review)
    builder.add_node("grouper", agents.grouper.run)
    builder.add_node("approval", agents.approval.run)
    builder.add_node("dispatch_content", dispatch_content)
    builder.add_node("generate_content", agents.content.run)
    builder.add_node("assembly", agents.assembly.run)
    builder.add_node("finalization_validation", agents.finalization.validate)
    builder.add_node("finalization_write", agents.finalization.write)
    builder.add_edge(START, "intake")
    builder.add_edge("out_of_scope", END)
    builder.add_conditional_edges("dispatch_content", fan_out, ["generate_content"])
    builder.add_edge("generate_content", "assembly")
    builder.add_edge("assembly", "finalization_validation")
    builder.add_edge("finalization_validation", "finalization_write")
    builder.add_edge("finalization_write", END)
    return builder.compile(checkpointer=InMemorySaver())


def initial_state(message: str, output_directory: Path) -> GraphState:
    """Create complete initial graph state without mutable shared defaults."""
    return GraphState(
        stage=Stage.START,
        user_request=message,
        clarification_answers=[],
        user_preferences=[message],
        revision_history=[],
        conversation_history=[{"role": "user", "content": message}],
        generated_sections=[],
        output_directory=str(output_directory),
    )
