import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from unittest.mock import AsyncMock, MagicMock

from src.adapters.enles_wiki.services.feedback_evaluator.llm_feedback_evaluator import (
    LLMFeedbackEvaluator,
)
from libs.result import Return


def _make_generator(return_value):
    gen = MagicMock()
    gen.generate = AsyncMock(return_value=Return.ok(return_value))
    return gen


import pytest


@pytest.mark.anyio
async def test_evaluate_fast_returns_feedback_record():
    json_response = '{"faithfulness": 0.8, "relevance": 0.9, "issues": []}'
    generator = _make_generator(json_response)
    evaluator = LLMFeedbackEvaluator(generator)
    result = await evaluator.evaluate(
        "How does auth work?", "Auth uses JWT", [{"content": "JWT code"}], mode="fast"
    )
    assert result.is_ok()
    record = result.ok_value
    assert record.llm_eval is not None
    assert record.llm_eval.faithfulness == 0.8
    assert record.llm_eval.relevance == 0.9
    assert record.llm_eval.completeness == 0.5
    assert record.llm_eval.composite_score > 0.6
    assert record.needs_correction is False


@pytest.mark.anyio
async def test_evaluate_flags_low_quality():
    json_response = (
        '{"faithfulness": 0.2, "relevance": 0.3, "issues": ["hallucinated import"]}'
    )
    generator = _make_generator(json_response)
    evaluator = LLMFeedbackEvaluator(generator)
    result = await evaluator.evaluate(
        "How does caching work?", "No caching", [{"content": "Redis code"}], mode="fast"
    )
    assert result.is_ok()
    record = result.ok_value
    assert record.llm_eval.composite_score < 0.6
    assert record.needs_correction is True
    assert record.correction_status == "pending"


@pytest.mark.anyio
async def test_evaluate_thinking_includes_completeness():
    responses = [
        '{"faithfulness": 0.7, "relevance": 0.8, "issues": []}',
        '{"completeness": 0.9, "issues": ["missing error handling detail"]}',
    ]
    call_count = 0

    async def side_effect(*args, **kwargs):
        nonlocal call_count
        resp = responses[call_count]
        call_count += 1
        return Return.ok(resp)

    generator = MagicMock()
    generator.generate = AsyncMock(side_effect=side_effect)
    evaluator = LLMFeedbackEvaluator(generator)
    result = await evaluator.evaluate(
        "How does auth work?",
        "Auth uses JWT",
        [{"content": "JWT code"}],
        mode="thinking",
    )
    assert result.is_ok()
    record = result.ok_value
    assert record.llm_eval.completeness == 0.9
    assert len(record.llm_eval.issues) == 1


@pytest.mark.anyio
async def test_generate_correction_returns_dict():
    json_response = '{"correct_answer": "Auth uses JWT + refresh tokens", "error_analysis": "Missed refresh token flow", "failure_type": "incomplete", "retrieval_gaps": ["refresh token handler"]}'
    generator = _make_generator(json_response)
    evaluator = LLMFeedbackEvaluator(generator)
    from src.domain.feedback_models import FeedbackRecord, LLMEvalResult

    record = FeedbackRecord(
        id="fb-1",
        query="How does auth work?",
        answer="Auth uses JWT only",
        llm_eval=LLMEvalResult(faithfulness=0.3, issues=["incomplete"]),
        needs_correction=True,
    )
    correction = await evaluator.generate_correction(record, [{"content": "JWT code"}])
    assert correction is not None
    assert correction["failure_type"] == "incomplete"
    assert correction["correct_answer"] == "Auth uses JWT + refresh tokens"


# --- RAGASFeedbackEvaluator fallback behaviour ---

from src.adapters.enles_wiki.services.feedback_evaluator.ragas_feedback_evaluator import (
    RAGASFeedbackEvaluator,
)
from libs.result import Error, Err


@pytest.mark.anyio
async def test_ragas_eval_failure_does_not_flag_correction():
    """When RAGAS cannot run (e.g. provider rejects n>1), fallback scores are
    guesses — flagging needs_correction on them spawns garbage corrections
    that poison the correction bank. Failed eval must mean no correction."""
    ragas = MagicMock()
    ragas.evaluate_retrieval_quality = AsyncMock(
        return_value=Err(Error(code="ragas_evaluation_failed", message="400 n>1"))
    )
    evaluator = RAGASFeedbackEvaluator(ragas)

    result = await evaluator.evaluate("q", "a", [{"content": "ctx"}])

    assert result.is_ok()
    record = result.ok_value
    assert record.needs_correction is False
    assert record.correction_status == "none"


@pytest.mark.anyio
async def test_ragas_eval_exception_does_not_flag_correction():
    ragas = MagicMock()
    ragas.evaluate_retrieval_quality = AsyncMock(side_effect=RuntimeError("boom"))
    evaluator = RAGASFeedbackEvaluator(ragas)

    result = await evaluator.evaluate("q", "a", [])

    assert result.is_ok()
    assert result.ok_value.needs_correction is False


@pytest.mark.anyio
async def test_ragas_low_scores_still_flag_correction():
    quality = MagicMock()
    quality.faithfulness = 0.2
    quality.answer_relevancy = 0.3
    ragas = MagicMock()
    ragas.evaluate_retrieval_quality = AsyncMock(return_value=Return.ok(quality))
    evaluator = RAGASFeedbackEvaluator(ragas)

    result = await evaluator.evaluate("q", "a", [])

    assert result.is_ok()
    assert result.ok_value.needs_correction is True


def test_ragas_llm_bypasses_multi_completion():
    """DeepSeek only supports n=1; the ragas LLM must be wrapped with
    bypass_n so AnswerRelevancy(strictness=3) makes 3 calls instead of
    one n=3 request (which 400s)."""
    from src.dependencies import _get_ragas_llm

    llm = _get_ragas_llm()
    assert getattr(llm, "bypass_n", False) is True


def test_ragas_answer_relevancy_uses_single_completion():
    """Each AnswerRelevancy completion is a separate DeepSeek round-trip
    (bypass_n); strictness must stay at 1 to keep background eval cheap."""
    import asyncio
    from src.adapters.enles_wiki.retrieval import retrieval_evaluator as re_mod

    captured = {}

    def fake_evaluate(dataset, metrics, llm, embeddings, show_progress):
        captured["metrics"] = metrics
        result = MagicMock()
        result.scores = [{"faithfulness": 0.9, "answer_relevancy": 0.8}]
        return result

    with __import__("unittest.mock", fromlist=["patch"]).patch.object(
        re_mod, "evaluate", fake_evaluate
    ):
        evaluator = re_mod.RetrievalEvaluator()
        res = asyncio.run(
            evaluator.evaluate_ragas(
                "q", "a", ["ctx"], llm=MagicMock(), embeddings=MagicMock()
            )
        )

    assert not res.is_err()
    relevancy = [
        m for m in captured["metrics"] if type(m).__name__ == "AnswerRelevancy"
    ]
    assert relevancy and relevancy[0].strictness == 1
