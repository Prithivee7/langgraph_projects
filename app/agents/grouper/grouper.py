import json

from langgraph.types import Command

from app.agents.common import BaseAgent
from app.models import GraphState, NotebookPlan, Stage


class GrouperAgent(BaseAgent):
    async def run(self, state: GraphState) -> Command[str]:
        plan = await self.llm.generate_structured(self.prompt(curriculum=json.dumps(state["curriculum"], indent=2)), NotebookPlan)
        return Command(update={"notebook_plan": plan.model_dump(), "stage": Stage.WAITING_FOR_APPROVAL}, goto="approval")
