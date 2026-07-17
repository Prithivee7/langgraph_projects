import ast
from pathlib import Path
from typing import Any

import nbformat

from app.agents.common import BaseAgent
from app.models import CodeRepair, GraphState, Stage
from app.notebooks import validate_and_repair, write_notebooks


class FinalizationAgent(BaseAgent):
    """Repair, validate, and persist assembled notebooks as one atomic final phase."""

    max_repair_attempts = 3

    async def _repair_until_valid(self, source: str, initial_error: SyntaxError) -> str | None:
        """Ask Gemini to repair a cell, feeding each failed parse into the next attempt."""
        candidate = source
        error: SyntaxError = initial_error
        for _ in range(self.max_repair_attempts):
            repaired = await self.llm.generate_structured(
                self.prompt("code_repair", code=candidate, error=str(error)), CodeRepair
            )
            candidate = repaired.code
            try:
                ast.parse(candidate)
            except SyntaxError as exc:
                error = exc
                continue
            return candidate
        return None

    async def validate(self, state: GraphState) -> dict[str, Any]:
        notebooks = [nbformat.from_dict(notebook) for notebook in state["assembled_notebooks"]]
        for notebook in notebooks:
            for index, cell in enumerate(notebook.cells):
                if cell.cell_type != "code":
                    continue
                try:
                    ast.parse(cell.source)
                except SyntaxError as exc:
                    repaired = await self._repair_until_valid(cell.source, exc)
                    if repaired is not None:
                        cell.source = repaired
                        continue
                    notebook.cells[index] = nbformat.v4.new_markdown_cell(
                        "### Code example omitted\n\n"
                        "This generated example could not be made syntactically valid after "
                        f"{self.max_repair_attempts} repair attempts, so it was removed to keep "
                        "the notebook valid and executable."
                    )
        validated = validate_and_repair(notebooks)
        return {
            "stage": Stage.VALIDATING_NOTEBOOKS,
            "assembled_notebooks": [dict(notebook) for notebook in validated],
        }

    async def write(self, state: GraphState) -> dict[str, Any]:
        locations = write_notebooks(
            state["assembled_notebooks"],
            state["notebook_plan"],
            Path(state["output_directory"]),
        )
        return {
            "stage": Stage.COMPLETED,
            "notebook_locations": locations,
        }
