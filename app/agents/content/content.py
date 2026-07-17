import json
from typing import Any

from app.agents.common import BaseAgent
from app.models import GeneratedSection


class ContentAgent(BaseAgent):
    async def run(self, state: dict[str, Any]) -> dict[str, Any]:
        section = await self.llm.generate_structured(self.prompt("content", curriculum=json.dumps(state["curriculum"]), subtopic=state["subtopic"], user_preferences=json.dumps(state.get("user_preferences", [])), clarification_context=json.dumps(state.get("clarification_context", {}))), GeneratedSection)
        section.subtopic = state["subtopic"]
        return {"generated_sections": [section.model_dump()]}
