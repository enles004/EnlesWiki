from enum import Enum
from typing import Any, Optional

from pydantic import Field

from src.app.enles_wiki.agents import AgentState
from src.domain.retrieval_plan import QueryMode


class IntentType(str, Enum):
    ASK = "ask"
    OVERVIEW = "overview"
    ARCHITECTURE = "architecture"
    CALLERS = "callers"
    SIMILAR = "similar"
    COMPARE = "compare"
    FLOW = "flow"
    IMPACT = "impact"
    HELP = "help"
    CHAT = "chat"
    SEARCH = "search"


class OrchestratorState(AgentState):
    user_id: str = ""
    project_id: str = ""
    query: str = ""

    intent: IntentType = IntentType.ASK
    entities: dict = Field(default_factory=dict)
    confidence: float = 0.0

    tool_result: Any = None
    final_response: str = ""
    context: list[dict] = Field(default_factory=list)
    memory_context: dict = Field(default_factory=dict)

    mode: QueryMode = QueryMode.FAST
    is_blocked: bool = False
    block_reason: str = ""

    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    session_id: Optional[str] = None
    session_title: Optional[str] = None
    project_fingerprint: Optional[dict] = None
    repo_name: Optional[str] = None
    repo_status: Optional[str] = None
