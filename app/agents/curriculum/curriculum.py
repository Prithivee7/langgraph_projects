import json

from langgraph.types import Command

from app.agents.common import BaseAgent
from app.models import Curriculum, GraphState, Review, Stage


class CurriculumAgent(BaseAgent):
    """Create, independently check, and revise a preference-compliant curriculum."""

    async def create_or_revise(self, state: GraphState) -> Command[str]:
        curriculum = await self.llm.generate_structured(
            self.prompt(
                "creation",
                request=state["user_request"],
                clarification_context=json.dumps(state.get("clarification_context", {}), indent=2),
                clarifications=json.dumps(state["clarification_answers"]),
                user_preferences=json.dumps(state["user_preferences"], indent=2),
                revision_feedback=json.dumps(state.get("revision_history", [])),
            ),
            Curriculum,
        )
        return Command(
            update={"curriculum": curriculum.model_dump(), "stage": Stage.PLAN_REVIEW},
            goto="curriculum_review",
        )

    async def review(self, state: GraphState) -> Command[str]:
        review = await self.llm.generate_structured(
            self.prompt(
                "review",
                curriculum=json.dumps(state["curriculum"], indent=2),
                clarification_context=json.dumps(state.get("clarification_context", {}), indent=2),
                user_preferences=json.dumps(state["user_preferences"], indent=2),
            ),
            Review,
        )
        if not review.approved:
            return Command(
                update={
                    "review_feedback": review.feedback,
                    "revision_history": state["revision_history"] + review.feedback,
                    "stage": Stage.PLAN_REVISION,
                },
                goto="curriculum",
            )
        return Command(update={"review_feedback": [], "stage": Stage.PLAN_REVIEW}, goto="grouper")
