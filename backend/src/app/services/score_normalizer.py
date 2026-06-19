from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


REL_WEIGHTS = {
    "CALLS": 0.9,
    "IMPORTS": 0.7,
    "DEFINES": 0.8,
    "CONTAINS": 0.6,
    "INHERITS": 0.85,
    "IMPLEMENTS": 0.85,
    "USES": 0.5,
    "REFERENCES": 0.4,
}


@dataclass
class NormalizedScore:
    raw_score: float
    normalized: float
    source: str


class ScoreNormalizer(ABC):
    @abstractmethod
    def normalize_vector_score(self, score: float) -> float:
        """Normalize a vector similarity score to [0, 1] range."""
        pass

    @abstractmethod
    def normalize_graph_score(
        self,
        hop_distance: int,
        rel_type: Optional[str] = None,
        connection_count: int = 1,
    ) -> float:
        """Normalize a graph score based on distance and relationship type."""
        pass

    @abstractmethod
    def fuse_scores(
        self,
        vector_score: float,
        graph_score: Optional[float] = None,
    ) -> float:
        """Combine vector and graph scores into a single score."""
        pass
