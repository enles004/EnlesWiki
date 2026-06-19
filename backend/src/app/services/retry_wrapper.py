from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Callable, TypeVar, Awaitable

from libs.result import Result, Error
from src.app.services.error_classifier import ErrorSource


T = TypeVar("T")


@dataclass
class RetryConfig:
    max_retries: int = 3
    base_delay_ms: int = 100
    max_delay_ms: int = 5000
    exponential_base: float = 2.0
    jitter: bool = True


@dataclass
class RetryResult:
    success: bool
    attempts: int
    final_result: Result
    errors: list[Error] = None

    def __post_init__(self):
        if self.errors is None:
            self.errors = []


class RetryWrapper(ABC):
    @abstractmethod
    async def execute_with_retry(
        self,
        operation: Callable[[], Awaitable[Result[T, Error]]],
        source: ErrorSource,
        operation_name: str = "operation",
    ) -> RetryResult:
        pass
