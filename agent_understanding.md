# Agent responsibilities

The system uses seven agents. Some agents expose more than one graph node so logically separate workflow phases remain observable without requiring another agent.

## 1. Intake Agent

Owns initial request understanding and clarification.

- Detects broad or ambiguous requests.
- Produces structured clarification choices.
- Pauses for the user's answer when clarification is needed.
- Preserves choice mappings, answers, conversation history, and binding preferences.
- Routes a complete request to curriculum design.

Graph nodes: `intake`, `clarification`.

## 2. Curriculum Agent

Creates and quality-checks the curriculum in two deliberately separated phases.

- Produces objectives, prerequisites, ordered subtopics, and a roadmap.
- Incorporates clarification, user preferences, revision requests, and prior review feedback.
- Checks ordering, duplicates, progression, and prerequisites.
- Rejects curricula that omit requested topics or reintroduce excluded topics.
- Revises until its structured review passes.

Graph nodes: `curriculum`, `curriculum_review`.

## 3. Grouper Agent

Turns the reviewed curriculum into at most five progressive notebook groups.

- Groups related subtopics.
- Assigns difficulty levels.
- Preserves every curriculum subtopic exactly once.
- Does not generate lesson content.

Graph node: `grouper`.

## 4. Approval Agent

Owns the human approval boundary.

- Presents the proposed notebook plan.
- Pauses for a natural-language response.
- Uses structured Gemini classification rather than hardcoded phrases.
- Routes approval to generation.
- Extracts requested changes and routes them back to the Curriculum Agent.

Graph node: `approval`.

## 5. Content Agent

Generates one structured educational section per subtopic. LangGraph runs these branches in parallel.

- Produces explanations, executable examples, exercises, summaries, best practices, common mistakes, and further reading.
- Receives the full preference context.
- Avoids explicitly excluded material.
- Uses the graph-dispatched subtopic name as the authoritative identifier.

Graph node: `generate_content`.

## 6. Assembly Agent

Combines generated sections into in-memory Jupyter notebooks.

- Matches sections to notebook groups.
- Creates titles, tables of contents, headings, code cells, exercises, summaries, and references.
- Reports missing generated sections clearly.
- Does not write files.

Graph node: `assembly`.

## 7. Finalization Agent

Owns the safe terminal notebook lifecycle.

- Parses every Python code cell.
- Repairs malformed cells through a dedicated structured prompt.
- Validates repaired code again.
- Removes exact duplicate imports.
- Validates notebook structure with `nbformat`.
- Writes only validated notebooks.
- Returns final paths and completes the workflow.

Graph nodes: `finalization_validation`, `finalization_write`.

## Workflow

```text
Intake
  └── Clarification when required
        ↓
Curriculum creation ↔ Curriculum review/revision
        ↓
Grouper
        ↓
Approval ── requested changes → Curriculum
        ↓ approved
Parallel Content Generation
        ↓
Assembly
        ↓
Finalization (repair → validate → write)
```
