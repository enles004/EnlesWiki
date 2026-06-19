from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class QueryMode(str, Enum):
    FAST = "fast"
    THINKING = "thinking"


class PlanQueries(BaseModel):
    keyword: list[str] = Field(default_factory=list)
    semantic: list[str] = Field(default_factory=list)


class RetrievalConfig(BaseModel):
    initial_top_k: int = 5
    final_top_k: int = 5
    iterations: int = 1


class RankingConfig(BaseModel):
    method: str = "hybrid"
    rerank: bool = False


class FilterConfig(BaseModel):
    deduplicate: bool = True
    aggressive_pruning: bool = False
    diversity: bool = False
    min_score: float = 0.0


class ContextConfig(BaseModel):
    max_chunks: int = 5
    max_tokens: int = 4000
    strategy: str = "flat"


class RetrievalPlan(BaseModel):
    mode: QueryMode
    query_type: str
    queries: PlanQueries = Field(default_factory=PlanQueries)
    retrieval: RetrievalConfig = Field(default_factory=RetrievalConfig)
    ranking: RankingConfig = Field(default_factory=RankingConfig)
    filters: FilterConfig = Field(default_factory=FilterConfig)
    context: ContextConfig = Field(default_factory=ContextConfig)
    decomposition: list[str | Any] = Field(default_factory=list)
