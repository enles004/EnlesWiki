from libs.result import Error

from src.app.services.error_classifier import (
    ErrorClassifier,
    ErrorSource,
    ErrorSeverity,
    ClassifiedError,
)


ERROR_CLASSIFICATION_RULES = {
    "timeout": (ErrorSeverity.RECOVERABLE, True, "Retry with exponential backoff"),
    "rate_limit": (ErrorSeverity.RECOVERABLE, True, "Wait and retry"),
    "connection": (ErrorSeverity.RECOVERABLE, True, "Retry connection"),
    "invalid_response": (ErrorSeverity.DEGRADABLE, False, "Use fallback response"),
    "query_failed": (ErrorSeverity.DEGRADABLE, False, "Continue with partial results"),
    "empty_result": (ErrorSeverity.DEGRADABLE, False, "Expand query or use fallback"),
    "auth": (ErrorSeverity.FATAL, False, "Report to user"),
    "not_found": (ErrorSeverity.FATAL, False, "Report to user"),
}


class RuleBasedErrorClassifier:
    @staticmethod
    def classify(error: Error, source: ErrorSource) -> ClassifiedError:
        error_code = error.code.lower() if error.code else ""
        error_message = error.message.lower() if error.message else ""

        for pattern, (
            severity,
            retryable,
            action,
        ) in ERROR_CLASSIFICATION_RULES.items():
            if pattern in error_code or pattern in error_message:
                return ClassifiedError(
                    original_error=error,
                    severity=severity,
                    source=source,
                    is_retryable=retryable,
                    suggested_action=action,
                )

        if "timeout" in error_message or "timed out" in error_message:
            return ClassifiedError(
                original_error=error,
                severity=ErrorSeverity.RECOVERABLE,
                source=source,
                is_retryable=True,
                suggested_action="Retry with timeout increase",
            )

        if "connect" in error_message or "connection" in error_message:
            return ClassifiedError(
                original_error=error,
                severity=ErrorSeverity.RECOVERABLE,
                source=source,
                is_retryable=True,
                suggested_action="Retry connection",
            )

        return ClassifiedError(
            original_error=error,
            severity=ErrorSeverity.DEGRADABLE,
            source=source,
            is_retryable=False,
            suggested_action="Continue with degraded response",
        )

    @staticmethod
    def is_critical(classified: ClassifiedError) -> bool:
        return classified.severity == ErrorSeverity.FATAL

    @staticmethod
    def should_retry(classified: ClassifiedError) -> bool:
        return (
            classified.is_retryable and classified.severity == ErrorSeverity.RECOVERABLE
        )
