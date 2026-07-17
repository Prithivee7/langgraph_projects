import json

from langgraph.types import Command, interrupt

from app.agents.common import BaseAgent
from app.models import ApprovalDecision, GraphState, Stage


class ApprovalAgent(BaseAgent):
    async def run(self, state: GraphState) -> Command[str]:
        response = interrupt({"type": "approval", "question": "Do you want to proceed? Approve naturally, or describe the changes you want.", "plan": state["notebook_plan"]})
        decision = await self.llm.generate_structured(self.prompt(response=str(response), plan=json.dumps(state["notebook_plan"])), ApprovalDecision)
        if decision.approved:
            return Command(update={"stage": Stage.GENERATING_CONTENT}, goto="dispatch_content")
        feedback = decision.revision_feedback.strip() or str(response).strip()
        return Command(update={"revision_history": state["revision_history"] + [feedback], "user_preferences": state["user_preferences"] + [feedback], "conversation_history": state["conversation_history"] + [{"role": "user", "content": str(response)}], "stage": Stage.PLAN_REVISION}, goto="curriculum")
