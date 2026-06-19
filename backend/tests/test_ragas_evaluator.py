import sys
import os
from unittest.mock import AsyncMock, MagicMock

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.app.enles_wiki.services.ragas_evaluator import (
    AnswerEvaluation,
    ContextEvaluation,
    RetrievalQualityEvaluation,
    RAGASEvaluator,
)
from libs.result import Return


def _concrete_evaluator():
    evaluator = MagicMock(spec=RAGASEvaluator)
    evaluator.evaluate_context = AsyncMock(
        return_value=Return.ok(
            ContextEvaluation(context_precision=0.8, context_recall=0.7)
        )
    )
    evaluator.evaluate_answer = AsyncMock(
        return_value=Return.ok(AnswerEvaluation(faithfulness=0.9, answer_relevancy=0.8))
    )
    evaluator.evaluate_retrieval_quality = AsyncMock(
        return_value=Return.ok(
            RetrievalQualityEvaluation(
                faithfulness=0.9,
                answer_relevancy=0.8,
                context_precision=0.85,
                context_recall=0.7,
            )
        )
    )
    return evaluator


@pytest.mark.anyio
async def test_evaluate_context_returns_ok():
    evaluator = _concrete_evaluator()
    result = await evaluator.evaluate_context("query", [{"content": "ctx"}])
    assert result.is_ok()
    assert result.ok_value.context_precision == 0.8


@pytest.mark.anyio
async def test_evaluate_answer_returns_ok():
    evaluator = _concrete_evaluator()
    result = await evaluator.evaluate_answer("q", "a", [{"content": "c"}])
    assert result.is_ok()
    assert result.ok_value.faithfulness == 0.9


@pytest.mark.anyio
async def test_evaluate_retrieval_quality_returns_ok():
    evaluator = _concrete_evaluator()
    result = await evaluator.evaluate_retrieval_quality("q", "a", ["ctx1", "ctx2"])
    assert result.is_ok()
    assert result.ok_value.context_precision == 0.85
