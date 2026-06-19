from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class LLMEvalResult(BaseModel):
    faithfulness: float = 0.0
    relevance: float = 0.0
    completeness: float = 0.0
    composite_score: float = 0.0
    issues: list[str] = Field(default_factory=list)


class UserFeedbackData(BaseModel):
    vote: Optional[str] = None
    text: Optional[str] = None
    correction: Optional[str] = None


class FeedbackRecord(BaseModel):
    id: str
    message_id: str = ""
    session_id: str = ""
    repo_id: str = ""
    user_id: str = ""
    query: str = ""
    answer: str = ""
    context_used: list[Any] = Field(default_factory=list)

    llm_eval: Optional[LLMEvalResult] = None
    user_feedback: Optional[UserFeedbackData] = None

    needs_correction: bool = False
    correction_status: str = "pending"

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class CorrectionRecord(BaseModel):
    id: str
    feedback_id: str = ""
    repo_id: str = ""

    query_embedding: list[float] = Field(default_factory=list)
    original_query: str = ""
    failed_answer: str = ""
    error_analysis: str = ""
    correct_answer: str = ""

    failure_type: str = ""
    retrieval_gaps: list[str] = Field(default_factory=list)

    source: str = ""
    confidence: float = 0.0
    verified: bool = False
    usage_count: int = 0
    last_used_at: Optional[datetime] = None

    created_at: datetime = Field(default_factory=datetime.utcnow)
