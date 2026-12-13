
from typing import Literal
from pydantic import BaseModel, Field


class PlanRequest(BaseModel):
    message: str = Field(min_length=5, max_length=2000)


class PlanStep(BaseModel):
    step_id: str
    tool_name: Literal[
        "image_generate",
        "video_generate",
        "campaign_copy"
    ]
    description: str
    depends_on: list[str] = []


class AgentPlan(BaseModel):
    goal: str
    steps: list[PlanStep]
    execution_mode: Literal["mock"] = "mock"
