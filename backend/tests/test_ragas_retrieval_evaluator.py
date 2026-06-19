import sys
import os
from unittest.mock import AsyncMock, MagicMock

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.app.enles_wiki.services.ragas_evaluator import (
    ContextEvaluation,
    AnswerEvaluation,
    RetrievalQualityEvaluation,
)
from libs.result import Return


@pytest.mark.anyio
async def test_evaluate_retrieval_quality_returns_evaluation():
    mock_ragas_eval = MagicMock()
    mock_ragas_eval.faithfulness = 0.85
    mock_ragas_eval.answer_relevancy = 0.72
    mock_ragas_eval.context_precision = 0.90
    mock_ragas_eval.context_recall = 0.60

    mock_retrieval_evaluator = MagicMock()
    mock_retrieval_evaluator.evaluate_ragas = AsyncMock(
        return_value=Return.ok(mock_ragas_eval)
    )

    from src.adapters.enles_wiki.services.ragas_evaluator.ragas_retrieval_evaluator import (
        RAGASRetrievalEvaluator,
    )

    evaluator = RAGASRetrievalEvaluator(mock_retrieval_evaluator)
    result = await evaluator.evaluate_retrieval_quality(
        question="how does auth work?",
        answer="Auth uses OAuth2.",
        contexts=["def authenticate(user): ..."],
    )
    assert result.is_ok()
    val: RetrievalQualityEvaluation = result.ok_value
    assert val.faithfulness == 0.85
    assert val.answer_relevancy == 0.72
    assert val.context_precision == 0.90
    assert val.context_recall == 0.60


@pytest.mark.anyio
async def test_evaluate_retrieval_quality_returns_err_when_ragas_unavailable():
    from src.adapters.enles_wiki.retrieval.retrieval_evaluator import (
        RetrievalEvaluator,
        RAGAS_AVAILABLE,
    )

    mock_retrieval_evaluator = RetrievalEvaluator()

    from src.adapters.enles_wiki.services.ragas_evaluator.ragas_retrieval_evaluator import (
        RAGASRetrievalEvaluator,
    )

    evaluator = RAGASRetrievalEvaluator(mock_retrieval_evaluator)
    result = await evaluator.evaluate_retrieval_quality(
        question="test",
        answer="test answer",
        contexts=["some context"],
    )
    if not RAGAS_AVAILABLE:
        assert result.is_err()
        assert result.err_value.code == "ragas_not_available"


@pytest.mark.anyio
async def test_evaluate_context_delegates_to_ragas():
    mock_ragas_eval = MagicMock()
    mock_ragas_eval.faithfulness = 0.8
    mock_ragas_eval.answer_relevancy = 0.0
    mock_ragas_eval.context_precision = 0.75
    mock_ragas_eval.context_recall = 0.65

    mock_retrieval_evaluator = MagicMock()
    mock_retrieval_evaluator.evaluate_ragas = AsyncMock(
        return_value=Return.ok(mock_ragas_eval)
    )

    from src.adapters.enles_wiki.services.ragas_evaluator.ragas_retrieval_evaluator import (
        RAGASRetrievalEvaluator,
    )

    evaluator = RAGASRetrievalEvaluator(mock_retrieval_evaluator)
    result = await evaluator.evaluate_context(
        "how does auth work?", [{"content": "auth module"}]
    )
    assert result.is_ok()
    val: ContextEvaluation = result.ok_value
    assert val.context_precision == 0.75
    assert val.context_recall == 0.65


@pytest.mark.anyio
async def test_evaluate_answer_delegates_to_ragas():
    mock_ragas_eval = MagicMock()
    mock_ragas_eval.faithfulness = 0.9
    mock_ragas_eval.answer_relevancy = 0.78
    mock_ragas_eval.context_precision = 0.0
    mock_ragas_eval.context_recall = 0.0

    mock_retrieval_evaluator = MagicMock()
    mock_retrieval_evaluator.evaluate_ragas = AsyncMock(
        return_value=Return.ok(mock_ragas_eval)
    )

    from src.adapters.enles_wiki.services.ragas_evaluator.ragas_retrieval_evaluator import (
        RAGASRetrievalEvaluator,
    )

    evaluator = RAGASRetrievalEvaluator(mock_retrieval_evaluator)
    result = await evaluator.evaluate_answer(
        "what is auth?", "Auth is handled via OAuth2.", [{"content": "auth module"}]
    )
    assert result.is_ok()
    val: AnswerEvaluation = result.ok_value
    assert val.faithfulness == 0.9
    assert val.answer_relevancy == 0.78
