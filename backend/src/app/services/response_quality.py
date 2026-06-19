from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class ResponseQuality(str, Enum):
    FULL = "full"
    DEGRADED = "degraded"
    MINIMAL = "minimal"


class DegradationInfo(BaseModel):
    component: str
    reason: str
    fallback_used: str


class QualityMetadata(BaseModel):
    quality: ResponseQuality = ResponseQuality.FULL
    degradations: list[DegradationInfo] = Field(default_factory=list)

    vector_search_success: bool = True
    graph_search_success: bool = True
    llm_success: bool = True

    latency_ms: Optional[float] = None
    cache_hit: bool = False
    context_truncated: bool = False

    def add_degradation(self, component: str, reason: str, fallback: str):
        self.degradations.append(
            DegradationInfo(component=component, reason=reason, fallback_used=fallback)
        )
        self._recalculate_quality()

    def mark_vector_failure(self, reason: str):
        self.vector_search_success = False
        self.add_degradation("vector_search", reason, "cached_embeddings")

    def mark_graph_failure(self, reason: str):
        self.graph_search_success = False
        self.add_degradation("graph_search", reason, "vector_only_results")

    def mark_llm_failure(self, reason: str):
        self.llm_success = False
        self.add_degradation("llm_generator", reason, "template_response")

    def _recalculate_quality(self):
        if not self.llm_success:
            self.quality = ResponseQuality.MINIMAL
        elif not self.vector_search_success or not self.graph_search_success:
            self.quality = ResponseQuality.DEGRADED
        else:
            self.quality = ResponseQuality.FULL

    def to_user_message(self) -> Optional[str]:
        if self.quality == ResponseQuality.FULL:
            return None

        if self.quality == ResponseQuality.MINIMAL:
            return "⚠️ Một số dịch vụ tạm thời không khả dụng. Câu trả lời có thể không đầy đủ."

        if self.quality == ResponseQuality.DEGRADED:
            issues = []
            if not self.graph_search_success:
                issues.append("graph context")
            if self.context_truncated:
                issues.append("full context")
            return f"ℹ️ Kết quả có thể thiếu: {', '.join(issues)}"

        return None
