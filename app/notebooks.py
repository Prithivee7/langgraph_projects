"""Notebook assembly, validation, repair, and writing."""
from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Any

import nbformat
from nbformat import NotebookNode


def slugify(value: str) -> str:
    """Create a safe, stable filename component."""
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-") or "notebook"


def assemble(plan: dict[str, Any], sections: list[dict[str, Any]]) -> list[NotebookNode]:
    """Assemble generated sections into ordered notebook objects."""
    by_topic = {section["subtopic"]: section for section in sections}
    expected_topics = [topic for group in plan["notebooks"] for topic in group["subtopics"]]
    missing_topics = [topic for topic in expected_topics if topic not in by_topic]
    if missing_topics:
        missing = ", ".join(repr(topic) for topic in missing_topics)
        raise ValueError(f"Content generation did not return sections for: {missing}")
    notebooks: list[NotebookNode] = []
    for group in plan["notebooks"]:
        nb = nbformat.v4.new_notebook()
        nb["metadata"]["language_info"] = {"name": "python", "version": "3.12"}
        nb.cells.append(nbformat.v4.new_markdown_cell(f"# {group['title']}\n\n**Level:** {group['difficulty'].title()}"))
        toc = "\n".join(f"- [{topic}](#{slugify(topic)})" for topic in group["subtopics"])
        nb.cells.append(nbformat.v4.new_markdown_cell(f"## Table of contents\n\n{toc}"))
        for topic in group["subtopics"]:
            section = by_topic[topic]
            nb.cells.append(nbformat.v4.new_markdown_cell(f"## {topic}\n\n{section['explanation']}"))
            nb.cells.extend(nbformat.v4.new_code_cell(code) for code in section["python_examples"])
            nb.cells.append(nbformat.v4.new_markdown_cell("### Exercises\n\n" + "\n".join(f"{i}. {x}" for i, x in enumerate(section["exercises"], 1))))
            nb.cells.append(nbformat.v4.new_markdown_cell("### Best practices and common mistakes\n\n**Best practices**\n" + "\n".join(f"- {x}" for x in section["best_practices"]) + "\n\n**Common mistakes**\n" + "\n".join(f"- {x}" for x in section["common_mistakes"])))
            nb.cells.append(nbformat.v4.new_markdown_cell("### Summary and further reading\n\n" + "\n".join(f"- {x}" for x in section["summary"]) + "\n\n" + "\n".join(f"- {x}" for x in section["further_reading"])))
        notebooks.append(nb)
    return notebooks


def validate_and_repair(notebooks: list[NotebookNode]) -> list[NotebookNode]:
    """Validate notebook format and Python syntax; normalize duplicate imports."""
    repaired_notebooks: list[NotebookNode] = []
    for raw_notebook in notebooks:
        notebook = raw_notebook if isinstance(raw_notebook, NotebookNode) else nbformat.from_dict(raw_notebook)
        seen_imports: set[str] = set()
        for cell in notebook.cells:
            if cell.cell_type != "code":
                continue
            ast.parse(cell.source)
            lines: list[str] = []
            for line in cell.source.splitlines():
                stripped = line.strip()
                if (stripped.startswith("import ") or stripped.startswith("from ")) and stripped in seen_imports:
                    continue
                if stripped.startswith("import ") or stripped.startswith("from "):
                    seen_imports.add(stripped)
                lines.append(line)
            cell.source = "\n".join(lines)
        nbformat.validate(notebook)
        repaired_notebooks.append(notebook)
    return repaired_notebooks


def write_notebooks(notebooks: list[NotebookNode], plan: dict[str, Any], directory: Path) -> list[str]:
    """Write notebooks exclusively through nbformat."""
    directory.mkdir(parents=True, exist_ok=True)
    locations: list[str] = []
    for index, (raw_notebook, group) in enumerate(zip(notebooks, plan["notebooks"], strict=True), 1):
        notebook = raw_notebook if isinstance(raw_notebook, NotebookNode) else nbformat.from_dict(raw_notebook)
        path = directory / f"{index:02d}-{slugify(group['title'])}.ipynb"
        nbformat.write(notebook, path)
        locations.append(str(path.resolve()))
    return locations
