import sys
import os
from unittest.mock import AsyncMock, MagicMock

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.domain.feedback_models import FeedbackRecord
from libs.result import Return


def _make_ragas_evaluator(faithfulness=0.8, answer_relevancy=0.7):
    from src.app.enles_wiki.services.ragas_evaluator import RetrievalQualityEvaluation

    evaluation = RetrievalQualityEvaluation(
        faithfulness=faithfulness,
        answer_relevancy=answer_relevancy,
        context_precision=0.0,
        context_recall=0.0,
    )
    mock = MagicMock()
    mock.evaluate_retrieval_quality = AsyncMock(return_value=Return.ok(evaluation))
    return mock


@pytest.mark.anyio
async def test_evaluate_returns_feedback_record():
    ragas_mock = _make_ragas_evaluator(faithfulness=0.9, answer_relevancy=0.8)

    from src.adapters.enles_wiki.services.feedback_evaluator.ragas_feedback_evaluator import (
        RAGASFeedbackEvaluator,
    )

    evaluator = RAGASFeedbackEvaluator(ragas_evaluator=ragas_mock)
    result = await evaluator.evaluate(
        query="how does auth work?",
        answer="Auth uses JWT tokens.",
        context=[{"content": "def authenticate(user): ..."}],
        mode="fast",
    )
    assert result.is_ok()
    record: FeedbackRecord = result.ok_value
    assert record.query == "how does auth work?"
    assert record.answer == "Auth uses JWT tokens."
    assert record.llm_eval is not None
    assert record.llm_eval.faithfulness == 0.9
    assert record.llm_eval.relevance == 0.8


@pytest.mark.anyio
async def test_evaluate_flags_needs_correction():
    ragas_mock = _make_ragas_evaluator(faithfulness=0.2, answer_relevancy=0.1)

    from src.adapters.enles_wiki.services.feedback_evaluator.ragas_feedback_evaluator import (
        RAGASFeedbackEvaluator,
    )

    evaluator = RAGASFeedbackEvaluator(ragas_evaluator=ragas_mock)
    result = await evaluator.evaluate(
        query="what is auth?",
        answer="I don't know.",
        context=[{"content": "auth module"}],
    )
    assert result.is_ok()
    assert result.ok_value.needs_correction is True
    assert "low faithfulness" in " ".join(result.ok_value.llm_eval.issues)


@pytest.mark.anyio
async def test_evaluate_passes_quality():
    ragas_mock = _make_ragas_evaluator(faithfulness=0.85, answer_relevancy=0.9)

    from src.adapters.enles_wiki.services.feedback_evaluator.ragas_feedback_evaluator import (
        RAGASFeedbackEvaluator,
    )

    evaluator = RAGASFeedbackEvaluator(ragas_evaluator=ragas_mock)
    result = await evaluator.evaluate(
        query="what is auth?",
        answer="Authentication verifies user identity.",
        context=[{"content": "auth module"}],
    )
    assert result.is_ok()
    assert result.ok_value.needs_correction is False


@pytest.mark.anyio
async def test_evaluate_ragas_error_falls_back():
    from libs.result import Err, Error

    ragas_mock = MagicMock()
    ragas_mock.evaluate_retrieval_quality = AsyncMock(
        return_value=Err(
            Error(code="ragas_not_available", message="ragas not installed")
        )
    )

    from src.adapters.enles_wiki.services.feedback_evaluator.ragas_feedback_evaluator import (
        RAGASFeedbackEvaluator,
    )

    evaluator = RAGASFeedbackEvaluator(ragas_evaluator=ragas_mock)
    result = await evaluator.evaluate(
        query="test",
        answer="test answer",
        context=[{"content": "test ctx"}],
    )
    assert result.is_ok()
    record = result.ok_value
    assert record.llm_eval is not None
    assert record.llm_eval.faithfulness == 0.5
    assert record.llm_eval.relevance == 0.5
