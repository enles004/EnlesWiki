import time
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class PipelineStep:
    step: str
    label: str
    status: str
    meta: dict = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> dict:
        return {
            "step": self.step,
            "label": self.label,
            "status": self.status,
            "meta": self.meta,
            "timestamp": self.timestamp,
        }


@dataclass
class PipelineEvent:
    type: str
    data: Any


def make_step(
    step: str,
    label: str,
    status: str = "completed",
    meta: Optional[dict] = None,
) -> PipelineStep:
    return PipelineStep(
        step=step,
        label=label,
        status=status,
        meta=meta or {},
    )


def make_step_event(step: PipelineStep) -> PipelineEvent:
    return PipelineEvent(type="step", data=step.to_dict())


def make_state_event(state: Any) -> PipelineEvent:
    return PipelineEvent(type="state", data=state)
