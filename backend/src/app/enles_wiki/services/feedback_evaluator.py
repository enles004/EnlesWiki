from abc import ABC, abstractmethod

from src.domain.feedback_models import FeedbackRecord
from libs.result import Error, Result


class FeedbackEvaluator(ABC):
    @abstractmethod
    async def evaluate(
        self,
        query: str,
        answer: str,
        context: list[dict],
        mode: str = "fast",
    ) -> Result[FeedbackRecord, Error]:
        pass


class CorrectionGenerator(ABC):
    """Capability to draft a corrected answer for a failed feedback record.

    Separate from FeedbackEvaluator: scoring-only evaluators (e.g. RAGAS)
    can evaluate answers but cannot generate corrections.
    """

    @abstractmethod
    async def generate_correction(
        self,
        feedback_record: FeedbackRecord,
        context: list[dict],
        user_feedback_text: str = "",
    ) -> dict | None:
        pass
