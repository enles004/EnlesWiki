import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class TimingMetric:
    name: str
    duration_ms: float
    timestamp: float = field(default_factory=time.time)


@dataclass
class RequestMetrics:
    request_id: str
    start_time: float = field(default_factory=time.time)
    end_time: Optional[float] = None

    cache_hit: bool = False
    retrieval_latency_ms: float = 0
    rerank_latency_ms: float = 0
    llm_latency_ms: float = 0
    total_latency_ms: float = 0

    items_retrieved: int = 0
    items_after_rerank: int = 0
    items_after_fit: int = 0

    error_count: int = 0
    degraded: bool = False

    def complete(self):
        self.end_time = time.time()
        self.total_latency_ms = (self.end_time - self.start_time) * 1000


class MetricsCollector(ABC):
    @abstractmethod
    def start_request(self, request_id: str) -> RequestMetrics:
        pass

    @abstractmethod
    def get_stats(self, last_n: int = 100) -> dict:
        pass

    @abstractmethod
    def log_stats(self):
        pass
