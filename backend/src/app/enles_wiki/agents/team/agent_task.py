from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Optional, Union

from pydantic import BaseModel

from src.domain.retrieval_plan import QueryMode


@dataclass
class AgentTask:
    agent_name: str
    query: str
    context: dict = field(default_factory=dict)
    project_id: str = ""
    intent: str = "answer"
    mode: QueryMode = QueryMode.FAST
    progress_callback: Optional[Callable[[dict], Awaitable[None]]] = None


@dataclass
class AgentResult:
    agent_name: str
    status: str = "success"
    output: Union[BaseModel, dict] = field(default_factory=dict)
    followup_requests: list[Any] = field(default_factory=list)
    trace_step: dict = field(default_factory=dict)
