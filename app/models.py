"""API, LLM-output, and graph-state models."""
from __future__ import annotations

import operator
from enum import StrEnum
from typing import Annotated, Any, Literal, NotRequired, TypedDict

from pydantic import BaseModel, Field


class Stage(StrEnum):
    START = "START"
    NEEDS_CLARIFICATION = "NEEDS_CLARIFICATION"
    PLANNING = "PLANNING"
    PLAN_REVIEW = "PLAN_REVIEW"
    WAITING_FOR_APPROVAL = "WAITING_FOR_APPROVAL"
    PLAN_REVISION = "PLAN_REVISION"
    GENERATING_CONTENT = "GENERATING_CONTENT"
    ASSEMBLING_NOTEBOOKS = "ASSEMBLING_NOTEBOOKS"
    VALIDATING_NOTEBOOKS = "VALIDATING_NOTEBOOKS"
    WRITING_NOTEBOOKS = "WRITING_NOTEBOOKS"
    COMPLETED = "COMPLETED"
    ERROR = "ERROR"


class Curriculum(BaseModel):
    topic: str
    learning_objectives: list[str] = Field(min_length=1)
    prerequisites: list[str]
    subtopics: list[str] = Field(min_length=1)
    roadmap: list[str] = Field(min_length=1)


class Review(BaseModel):
    approved: bool
    feedback: list[str] = Field(default_factory=list)


class NotebookGroup(BaseModel):
    title: str
    difficulty: Literal["beginner", "intermediate", "advanced", "project", "production"]
    subtopics: list[str] = Field(min_length=1)


class NotebookPlan(BaseModel):
    notebooks: list[NotebookGroup] = Field(min_length=1, max_length=5)


class GeneratedSection(BaseModel):
    subtopic: str
    explanation: str
    python_examples: list[str]
    exercises: list[str]
    summary: list[str]
    best_practices: list[str]
    common_mistakes: list[str]
    further_reading: list[str]


class CodeRepair(BaseModel):
    """A repaired, executable Python cell."""

    code: str = Field(min_length=1)


class Clarification(BaseModel):
    in_scope: bool = True
    needed: bool
    question: str = ""
    options: list[str] = Field(default_factory=list)


class ApprovalDecision(BaseModel):
    """Semantic interpretation of a human plan-review response."""

    approved: bool
    revision_feedback: str = ""


class ChatRequest(BaseModel):
    session_id: str
    message: str = Field(min_length=1)


class GraphState(TypedDict):
    stage: Stage
    user_request: str
    clarification_answers: list[str]
    clarification_context: NotRequired[dict[str, Any]]
    user_preferences: list[str]
    revision_history: list[str]
    conversation_history: list[dict[str, str]]
    curriculum: NotRequired[dict[str, Any]]
    review_feedback: NotRequired[list[str]]
    notebook_plan: NotRequired[dict[str, Any]]
    generated_sections: Annotated[list[dict[str, Any]], operator.add]
    assembled_notebooks: NotRequired[list[dict[str, Any]]]
    notebook_locations: NotRequired[list[str]]
    output_directory: str
    assistant_response: NotRequired[str]
    error: NotRequired[str]
