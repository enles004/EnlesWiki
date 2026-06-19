from abc import ABC
from dataclasses import dataclass
from enum import Enum

from libs.result import Error


class ErrorSeverity(str, Enum):
    RECOVERABLE = "recoverable"
    DEGRADABLE = "degradable"
    FATAL = "fatal"


class ErrorSource(str, Enum):
    LLM = "llm"
    NEO4J = "neo4j"
    QDRANT = "qdrant"
    REDIS = "redis"
    INTERNAL = "internal"


@dataclass
class ClassifiedError:
    original_error: Error
    severity: ErrorSeverity
    source: ErrorSource
    is_retryable: bool
    suggested_action: str


class ErrorClassifier(ABC):
    @staticmethod
    def classify(error: Error, source: ErrorSource) -> ClassifiedError:
        """Classify an error into severity and determine if it's retryable."""
        pass

    @staticmethod
    def is_critical(classified: ClassifiedError) -> bool:
        """Check if the classified error is critical (FATAL)."""
        return classified.severity == ErrorSeverity.FATAL

    @staticmethod
    def should_retry(classified: ClassifiedError) -> bool:
        """Check if the operation should be retried based on the error classification."""
        return (
            classified.is_retryable and classified.severity == ErrorSeverity.RECOVERABLE
        )
