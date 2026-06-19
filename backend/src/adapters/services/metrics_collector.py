import logging
import time

from src.app.services.metrics_collector import (
    MetricsCollector,
    RequestMetrics,
)

logger = logging.getLogger(__name__)


class InMemoryMetricsCollector(MetricsCollector):
    def __init__(self, max_history: int = 1000):
        self._requests: list[RequestMetrics] = []
        self._max_history = max_history

    def start_request(self, request_id: str) -> RequestMetrics:
        metrics = RequestMetrics(request_id=request_id)
        self._requests.append(metrics)
        if len(self._requests) > self._max_history:
            self._requests.pop(0)
        return metrics

    def get_stats(self, last_n: int = 100) -> dict:
        recent = self._requests[-last_n:] if self._requests else []
        if not recent:
            return {"count": 0}

        total_latencies = [r.total_latency_ms for r in recent if r.end_time]
        cache_hits = sum(1 for r in recent if r.cache_hit)
        degraded = sum(1 for r in recent if r.degraded)

        return {
            "count": len(recent),
            "avg_latency_ms": (
                sum(total_latencies) / len(total_latencies) if total_latencies else 0
            ),
            "p95_latency_ms": self._percentile(total_latencies, 95),
            "p99_latency_ms": self._percentile(total_latencies, 99),
            "cache_hit_rate": cache_hits / len(recent) if recent else 0,
            "degraded_rate": degraded / len(recent) if recent else 0,
            "avg_items_retrieved": sum(r.items_retrieved for r in recent) / len(recent),
        }

    @staticmethod
    def _percentile(data: list[float], percentile: int) -> float:
        if not data:
            return 0
        sorted_data = sorted(data)
        index = int(len(sorted_data) * percentile / 100)
        return sorted_data[min(index, len(sorted_data) - 1)]

    def log_stats(self):
        stats = self.get_stats()
        logger.info(
            f"[Metrics] count={stats['count']} avg_latency={stats['avg_latency_ms']:.0f}ms "
            f"p95={stats['p95_latency_ms']:.0f}ms cache_hit={stats['cache_hit_rate']:.1%}"
        )


# Singleton instance for backward compatibility
_metrics_collector = InMemoryMetricsCollector()


def get_metrics_collector() -> InMemoryMetricsCollector:
    return _metrics_collector
