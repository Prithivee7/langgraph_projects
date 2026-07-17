This is exactly the kind of project where a well-written prompt makes a huge difference. Since you're asking another LLM (GPT-5.x) to generate an entire production-quality codebase, the prompt should read more like a **Software Requirements Specification (SRS)** than a normal prompt.

I would explicitly tell the model **what to build, how to structure it, what libraries to use, how the state machine works, the expected folder structure, coding standards, and what not to do**.

---

# Prompt

---

You are a Senior AI Architect and Principal Python Engineer with expertise in LangGraph, Gemini, state machines, multi-agent systems, FastAPI, and production-grade software architecture.

Your task is to build a **complete production-quality multi-agent system** using **LangGraph** and **Google Gemini**.

This is NOT a proof of concept.

Generate clean, modular, scalable, well-documented code.

The code should be written as if it will be maintained by a software engineering team.

The output should include the entire project.

No placeholders.

No pseudo code.

No TODO comments.

No omitted implementations.

Every file should be fully implemented.

---

# Project Goal

The objective of this system is to generate educational Jupyter notebooks based on a topic provided by the user.

Example:

User:

> Teach me LangGraph

The system should analyze the topic, create a structured learning curriculum, ask for user approval, revise the curriculum if requested, and finally generate one or more Jupyter notebooks.

The notebooks should progressively teach the topic from beginner to advanced.

The notebooks should contain:

* explanations
* markdown
* Python examples
* exercises
* summaries
* best practices
* references

---

# Tech Stack

Use

* Python 3.12
* LangGraph
* Google Gemini
* Pydantic
* FastAPI
* nbformat
* asyncio
* TypedDict
* dataclasses where appropriate

Follow the latest LangGraph architecture.

---

# LLM

Use Gemini for every LLM interaction.

Create a reusable Gemini wrapper.

No duplicated LLM initialization.

---

# Architecture

The system must follow a supervisor/orchestrator architecture.

There should NOT be peer-to-peer communication between agents.

Only the orchestrator decides what happens next.

Every agent performs exactly one responsibility.

The orchestrator manages the workflow.

---

# Workflow

The workflow should look like

START

↓

Orchestrator

↓

Clarification (if required)

↓

Curriculum Planner

↓

Curriculum Reviewer

↓

Difficulty Grouper

↓

Learning Plan Preview

↓

User Approval

↓

If approved

↓

Parallel Code Generation

↓

Notebook Assembly

↓

Notebook Validation

↓

Notebook Writing

↓

END

If rejected

↓

Planner Revision

↓

Curriculum Reviewer

↓

Difficulty Grouper

↓

Learning Plan Preview

↓

Approval

↓

Continue until approved.

---

# State Machine

The orchestrator MUST behave as a state machine.

It should never simply route requests.

It should maintain the current workflow stage.

Suggested stages

START

NEEDS_CLARIFICATION

PLANNING

PLAN_REVIEW

WAITING_FOR_APPROVAL

PLAN_REVISION

GENERATING_CONTENT

ASSEMBLING_NOTEBOOKS

VALIDATING_NOTEBOOKS

WRITING_NOTEBOOKS

COMPLETED

ERROR

Every transition should be explicit.

Never rely on implicit transitions.

---

# Orchestrator Responsibilities

The orchestrator owns the conversation.

It decides

whether clarification is required

whether planning should begin

whether the curriculum should be revised

whether notebook generation may start

which agent should execute next

whether the workflow is complete

The orchestrator should not generate notebook content.

---

# Clarification Logic

If the topic is ambiguous

Example

"Teach me AI"

The orchestrator should ask clarification questions.

Examples

Do you mean

Machine Learning

Deep Learning

Generative AI

Reinforcement Learning

Computer Vision

Natural Language Processing

Only after clarification should planning begin.

---

# Curriculum Planner Agent

Input

Topic

Optional user preferences

Output

Learning objectives

Subtopics

Recommended order

Prerequisites

Learning roadmap

Do not generate notebook content.

---

# Curriculum Reviewer Agent

Review the curriculum.

Ensure

logical ordering

no duplicate topics

no missing prerequisites

no missing fundamental concepts

reasonable learning progression

If problems exist

return revision feedback.

---

# Difficulty Grouper Agent

Group subtopics into notebooks.

Requirements

Never create more than five notebooks.

Each notebook should contain related topics.

Group by learning complexity.

Example

Notebook 1

Introduction

Notebook 2

Intermediate

Notebook 3

Advanced

Notebook 4

Projects

Notebook 5

Production Best Practices

---

# User Approval Loop

After the notebook plan has been generated

Display it to the user.

Ask

Do you want to proceed?

If yes

continue.

If no

ask

"What changes would you like to make?"

Take the feedback.

Regenerate the curriculum.

Show the revised curriculum.

Repeat until approved.

Notebook generation must NEVER begin before approval.

---

# Code Generation Agent

Execute once for every subtopic.

These executions should happen in parallel using LangGraph.

Each execution produces

Markdown explanation

Python examples

Exercises

Summary

Best practices

Common mistakes

Further reading

Return structured notebook sections.

Do NOT generate .ipynb files.

---

# Notebook Assembly Agent

Receive

Notebook grouping

Generated notebook sections

Assemble complete notebooks.

Include

Title

Table of contents

Section headers

Transitions

Exercises

Summary

References

---

# Notebook Validation Agent

Validate

Syntax

Duplicate imports

Missing imports

Execution order

Markdown formatting

Notebook consistency

If issues are found

Automatically repair them.

---

# Notebook Writer

Use only nbformat.

Never manually generate notebook JSON.

Generate valid .ipynb files.

Save them to disk.

---

# Parallel Execution

The Code Generation Agent must execute in parallel.

Use LangGraph parallel execution.

After all branches finish

Merge their outputs.

---

# Shared State

Create a strongly typed shared state.

Use TypedDict or Pydantic.

The shared state should include

Current workflow stage

User request

Clarification answers

Learning objectives

Curriculum

Notebook grouping

Approval status

Revision history

Generated notebook sections

Generated notebooks

Output directory

Error information

Conversation history

The state should be immutable where possible.

---

# Prompt Engineering

Store prompts separately.

Do not hardcode prompts inside agent implementations.

Create a prompts directory.

Each prompt should have a dedicated file.

---

# FastAPI

Expose an endpoint

POST /generate

The endpoint should

accept user messages

run the graph

return the current workflow state

If the graph is waiting for clarification

return the clarification question.

If waiting for approval

return the notebook plan.

If completed

return notebook locations.

The graph should support multiple conversational turns.

Do not assume the entire workflow happens in one request.

---

# Configuration

Store all configuration inside .env

Examples

Gemini API Key

Model Name

Temperature

Maximum Tokens

Notebook Output Directory

Do not access os.environ directly throughout the project.

Centralize configuration.

---

# Logging

Use structured logging.

Log

state transitions

agent execution

execution time

LLM calls

errors

---

# Error Handling

Handle

Gemini failures

Timeouts

Notebook writing failures

Invalid user responses

Malformed LLM outputs

Retry transient failures.

Return meaningful error messages.

---

# Coding Standards

Use

type hints everywhere

docstrings

modular design

small functions

dependency injection where appropriate

avoid global variables

follow SOLID principles

follow clean architecture

---

# Testing

Create unit tests for

state transitions

planner

reviewer

difficulty grouper

notebook assembly

orchestrator logic

---

# Documentation

Generate

README

architecture diagram

agent responsibilities

state machine explanation

setup instructions

execution instructions

project flow

---

# Deliverables

Generate every source file.

Do not skip any implementation.

Generate the project incrementally.

For each file

1. Print its path.

2. Explain its purpose.

3. Provide the complete implementation.

Do not abbreviate code.

Do not replace implementations with comments.

The final result should be a complete runnable project that can be executed after installing dependencies and adding a Gemini API key.

---

## One recommendation

I would make one architectural addition before generating the code: instead of having the Code Generation Agent directly call Gemini, introduce a **`Content Generation Service`** (a thin abstraction around Gemini). Then every agent that needs LLM capabilities depends on that service rather than on Gemini directly. This keeps your agents independent of the underlying model, making it trivial to swap Gemini for OpenAI, Claude, or a local model in the future without changing agent logic. It's a small design decision that pays off significantly as the project grows.


In addition to this expose this system as a FastAPI. "/chat" POST request. it will accept the user query as input. On every agent completion, langgraph has to stream the response back to the frontend.
Have a frontend for this. It should be a chat application and the status of each node after completion has to be streamed to this frontend. During the code generation process, i want status after every sub topic completion. This should operate based on sessions. If the user clicks the new session button, all the previously stored memory should be removed. The user can continue on the same session, till the code generation task.
Do not use langchain here in the code. I just want to go with proper langgraph and python code.
I want requirements.txt to manage the dependencies. Do not create a complex folder structure, i want an easy to manitain one. 
In the readme.md tell me in what folder the code has to be run as well.