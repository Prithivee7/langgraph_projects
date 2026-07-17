"""Shared dependencies for agent implementations."""
from pathlib import Path
from typing import Any

import yaml

from app.llm import ContentGenerationService


class BaseAgent:
    """Provide injected model access and external prompt loading."""

    def __init__(self, llm: ContentGenerationService) -> None:
        self.llm = llm
        module_name = self.__class__.__module__.split(".")[-1]
        prompt_path = Path(__file__).parent / module_name / f"{module_name}_prompt.yaml"
        with prompt_path.open(encoding="utf-8") as stream:
            loaded = yaml.safe_load(stream) or {}
        if not isinstance(loaded, dict):
            raise ValueError(f"Prompt file must contain a YAML mapping: {prompt_path}")
        self.prompts: dict[str, str] = loaded

    def prompt(self, name: str = "prompt", **values: Any) -> str:
        template = self.prompts.get(name)
        if not isinstance(template, str) or not template.strip():
            raise ValueError(f"Missing non-empty prompt '{name}' for {self.__class__.__name__}")
        return template.format(**values)
