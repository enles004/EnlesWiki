from enum import Enum
from pydantic import BaseModel


class StepStatus(str, Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"
    skipped = "skipped"


class DispatchStep(BaseModel):
    step_id: int
    agent_id: str
    tool: str
    inputs: dict = {}
    group: int = 0
    success_criteria: str = ""
    status: StepStatus = StepStatus.pending
    attempt: int = 0


class DispatchPlan(BaseModel):
    steps: list[DispatchStep] = []
    reasoning: str = ""

    def validate_agent_ids(self, valid_ids: set[str]) -> list[str]:
        """Validate that all steps reference known agent IDs."""
        errors = []
        for step in self.steps:
            if step.agent_id not in valid_ids:
                errors.append(
                    f"Unknown agent_id: '{step.agent_id}'. Valid IDs: {sorted(valid_ids)}"
                )
        return errors
