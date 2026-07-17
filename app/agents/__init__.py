"""Agent registry used to construct the workflow graph."""
from app.agents.approval.approval import ApprovalAgent
from app.agents.assembly.assembly import AssemblyAgent
from app.agents.content.content import ContentAgent
from app.agents.curriculum.curriculum import CurriculumAgent
from app.agents.finalization.finalization import FinalizationAgent
from app.agents.grouper.grouper import GrouperAgent
from app.agents.intake.intake import IntakeAgent
from app.llm import ContentGenerationService


class Agents:
    """Create and expose one instance of every single-responsibility agent."""

    def __init__(self, llm: ContentGenerationService) -> None:
        self.intake = IntakeAgent(llm)
        self.curriculum = CurriculumAgent(llm)
        self.grouper = GrouperAgent(llm)
        self.approval = ApprovalAgent(llm)
        self.content = ContentAgent(llm)
        self.assembly = AssemblyAgent(llm)
        self.finalization = FinalizationAgent(llm)


__all__ = ["Agents"]
