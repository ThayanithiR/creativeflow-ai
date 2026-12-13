
from enum import Enum


class AgentStatus(str, Enum):
    PENDING = "pending"
    PLANNING = "planning"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class AgentState:

    def __init__(self, goal: str):

        self.goal = goal
        self.status = AgentStatus.PENDING
        self.results = {}
        self.error = None

    def update_status(self, new_status: AgentStatus):

        allowed_transitions = {
            AgentStatus.PENDING: [AgentStatus.PLANNING],
            AgentStatus.PLANNING: [
                AgentStatus.RUNNING,
                AgentStatus.FAILED
            ],
            AgentStatus.RUNNING: [
                AgentStatus.COMPLETED,
                AgentStatus.FAILED
            ],
            AgentStatus.COMPLETED: [],
            AgentStatus.FAILED: []
        }

        if new_status not in allowed_transitions[self.status]:
            raise ValueError(
                f"Invalid transition: {self.status} -> {new_status}"
            )

        self.status = new_status

    def add_result(self, task_id: str, result: dict):

        self.results[task_id] = result

    def fail(self, error: str):

        self.error = error
        self.update_status(AgentStatus.FAILED)

    def to_dict(self):

        return {
            "goal": self.goal,
            "status": self.status.value,
            "results": self.results,
            "error": self.error
        }
