"""Tests for deterministic notebook processing."""
import nbformat
import pytest

from app.notebooks import assemble, slugify, validate_and_repair


def test_slugify() -> None:
    assert slugify("Python: First Steps!") == "python-first-steps"


def test_assemble_and_validate() -> None:
    plan = {"notebooks": [{"title": "Basics", "difficulty": "beginner", "subtopics": ["Variables"]}]}
    sections = [{
        "subtopic": "Variables", "explanation": "Names reference values.",
        "python_examples": ["x = 1\nprint(x)"], "exercises": ["Change x."],
        "summary": ["Names bind values."], "best_practices": ["Use clear names."],
        "common_mistakes": ["Shadowing built-ins."], "further_reading": ["Python tutorial"],
    }]
    notebooks = validate_and_repair(assemble(plan, sections))
    assert len(notebooks) == 1
    assert any(cell.cell_type == "code" for cell in notebooks[0].cells)
    nbformat.validate(notebooks[0])


def test_duplicate_import_repair() -> None:
    notebook = nbformat.v4.new_notebook(cells=[
        nbformat.v4.new_code_cell("import json\nprint(json.dumps({}))"),
        nbformat.v4.new_code_cell("import json\nprint('ok')"),
    ])
    repaired = validate_and_repair([notebook])[0]
    assert repaired.cells[1].source == "print('ok')"


def test_assembly_reports_missing_subtopic_clearly() -> None:
    plan = {"notebooks": [{"title": "State", "difficulty": "beginner", "subtopics": ["State Management."]}]}
    with pytest.raises(ValueError, match="State Management"):
        assemble(plan, [])
