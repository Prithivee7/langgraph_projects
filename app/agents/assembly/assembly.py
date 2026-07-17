from typing import Any

from app.agents.common import BaseAgent
from app.models import GraphState, Stage
from app.notebooks import assemble


class AssemblyAgent(BaseAgent):
    async def run(self, state: GraphState) -> dict[str, Any]:
        notebooks = assemble(state["notebook_plan"], state["generated_sections"])
        return {"stage": Stage.ASSEMBLING_NOTEBOOKS, "assembled_notebooks": [dict(nb) for nb in notebooks]}
