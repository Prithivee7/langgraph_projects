"""Tests for state and plan constraints."""
import pytest
from pydantic import ValidationError

from app.models import ApprovalDecision, Clarification, NotebookPlan, Stage


def test_stage_values_are_explicit() -> None:
    assert Stage.WAITING_FOR_APPROVAL.value == "WAITING_FOR_APPROVAL"
    assert Stage.COMPLETED.value == "COMPLETED"


def test_plan_rejects_more_than_five_notebooks() -> None:
    item = {"title": "Part", "difficulty": "beginner", "subtopics": ["Topic"]}
    with pytest.raises(ValidationError):
        NotebookPlan.model_validate({"notebooks": [item] * 6})


def test_approval_decision_is_structured() -> None:
    decision = ApprovalDecision(approved=False, revision_feedback="Add deployment coverage")
    assert not decision.approved
    assert decision.revision_feedback == "Add deployment coverage"


def test_clarification_options_are_structured_as_a_list() -> None:
    result = Clarification(needed=True, question="What do you want to build?", options=["Chatbots", "RAG"])
    assert result.question == "What do you want to build?"
    assert result.options == ["Chatbots", "RAG"]


def test_intake_can_classify_an_out_of_scope_request() -> None:
    result = Clarification(in_scope=False, needed=False)
    assert not result.in_scope
    assert not result.needed
