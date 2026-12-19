
from typing import Literal

from pydantic import BaseModel, Field


class PlanRequest(BaseModel):
    message: str = Field(min_length=5, max_length=2000)
    conversation_id: str | None = None


class PlanStep(BaseModel):
    step_id: str
    tool_name: Literal["image_generate", "image_edit"]
    description: str
    depends_on: list[str] = Field(default_factory=list)


class AgentPlan(BaseModel):
    goal: str
    steps: list[PlanStep] = Field(default_factory=list)
    execution_mode: Literal["mock"] = "mock"

    requires_clarification: bool = False
    clarification_question: str | None = None
