from langgraph.types import Command, interrupt

from app.agents.common import BaseAgent
from app.models import Clarification, GraphState, Stage


class IntakeAgent(BaseAgent):
    """Understand the initial request and collect clarification when needed."""

    async def analyze(self, state: GraphState) -> Command[str]:
        result = await self.llm.generate_structured(
            self.prompt("clarification", request=state["user_request"]), Clarification
        )
        if not result.in_scope:
            return Command(goto="out_of_scope")
        if not result.needed:
            return Command(update={"stage": Stage.PLANNING}, goto="curriculum")
        return Command(
            update={
                "stage": Stage.NEEDS_CLARIFICATION,
                "clarification_context": {"question": result.question, "options": result.options},
            },
            goto="clarification",
        )

    async def clarify(self, state: GraphState) -> Command[str]:
        context = state["clarification_context"]
        answer = interrupt(
            {"type": "clarification", "question": context["question"], "options": context["options"]}
        )
        text = str(answer)
        return Command(
            update={
                "clarification_answers": state["clarification_answers"] + [text],
                "user_preferences": state["user_preferences"] + [text],
                "conversation_history": state["conversation_history"]
                + [{"role": "user", "content": text}],
                "stage": Stage.PLANNING,
            },
            goto="curriculum",
        )
