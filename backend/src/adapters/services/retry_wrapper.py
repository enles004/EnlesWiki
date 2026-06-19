import asyncio
import logging
from typing import Callable, TypeVar, Awaitable

from libs.result import Result, Return, Error

from src.app.services.retry_wrapper import RetryWrapper, RetryConfig, RetryResult, T
from src.app.services.error_classifier import ErrorSource
from src.adapters.services.error_classifier import RuleBasedErrorClassifier

logger = logging.getLogger(__name__)


class ExponentialBackoffRetryWrapper(RetryWrapper):
    def __init__(self, config: RetryConfig = None):
        self.config = config or RetryConfig()

    async def execute_with_retry(
        self,
        operation: Callable[[], Awaitable[Result[T, Error]]],
        source: ErrorSource,
        operation_name: str = "operation",
    ) -> RetryResult:
        errors = []
        last_result = None

        for attempt in range(self.config.max_retries + 1):
            try:
                result = await operation()
                last_result = result

                if result.is_ok():
                    return RetryResult(
                        success=True,
                        attempts=attempt + 1,
                        final_result=result,
                        errors=errors,
                    )

                classified = RuleBasedErrorClassifier.classify(result.err_value, source)
                errors.append(result.err_value)

                if not RuleBasedErrorClassifier.should_retry(classified):
                    logger.warning(
                        f"[RetryWrapper] {operation_name} failed with non-retryable error: {classified.severity}"
                    )
                    return RetryResult(
                        success=False,
                        attempts=attempt + 1,
                        final_result=result,
                        errors=errors,
                    )

                if attempt < self.config.max_retries:
                    delay = self._calculate_delay(attempt)
                    logger.info(
                        f"[RetryWrapper] {operation_name} attempt {attempt + 1} failed, "
                        f"retrying in {delay}ms..."
                    )
                    await asyncio.sleep(delay / 1000)

            except Exception as e:
                error = Error(code="exception", message=str(e))
                errors.append(error)
                logger.error(f"[RetryWrapper] {operation_name} raised exception: {e}")

                if attempt < self.config.max_retries:
                    delay = self._calculate_delay(attempt)
                    await asyncio.sleep(delay / 1000)

        return RetryResult(
            success=False,
            attempts=self.config.max_retries + 1,
            final_result=last_result
            or Return.err(Error(code="max_retries", message="Max retries exceeded")),
            errors=errors,
        )

    def _calculate_delay(self, attempt: int) -> float:
        delay = self.config.base_delay_ms * (self.config.exponential_base**attempt)
        delay = min(delay, self.config.max_delay_ms)

        if self.config.jitter:
            import random

            jitter = random.uniform(0.8, 1.2)
            delay *= jitter

        return delay


async def with_retry(
    operation: Callable[[], Awaitable[Result[T, Error]]],
    source: ErrorSource,
    config: RetryConfig = None,
    operation_name: str = "operation",
) -> RetryResult:
    wrapper = ExponentialBackoffRetryWrapper(config)
    return await wrapper.execute_with_retry(operation, source, operation_name)
