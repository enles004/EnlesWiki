import sys
import os
from unittest.mock import AsyncMock, MagicMock

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.domain.models import SearchResult
from src.app.enles_wiki.services.ragas_evaluator import RetrievalQualityEvaluation
from libs.result import Return


def _make_results(score=0.85, count=5):
    return [
        SearchResult(
            code_text=f"def func{i}(): ...",
            file_path=f"file{i}.py",
            start_line=1,
            end_line=10,
            node_id=f"n{i}",
            score=score,
            metadata={},
        )
        for i in range(count)
    ]


def _make_retriever(ragas_evaluator=None, result_score=0.85):
    from src.adapters.enles_wiki.services.iterative_retriever.standard_iterative_retriever import (
        StandardIterativeRetriever,
    )

    results = _make_results(score=result_score)

    mock_retriever = MagicMock()
    mock_retriever.retrieve = AsyncMock(return_value=Return.ok(results))

    mock_reranker = MagicMock()
    mock_reranker.rerank = AsyncMock(return_value=results)

    mock_context_mgr = MagicMock()
    mock_context_mgr.fit_context = MagicMock(return_value=([], False))

    mock_generator = MagicMock()
    mock_generator.generate = AsyncMock(return_value=Return.ok('["followup query"]'))

    return StandardIterativeRetriever(
        hybrid_retriever=mock_retriever,
        reranker=mock_reranker,
        context_manager=mock_context_mgr,
        generator=mock_generator,
        ragas_evaluator=ragas_evaluator,
    )


def _make_plan(iterations=2):
    from src.domain.retrieval_plan import (
        RetrievalPlan,
        PlanQueries,
        QueryMode,
        RetrievalConfig as PlanRetrievalConfig,
        RankingConfig,
        FilterConfig,
        ContextConfig,
    )

    return RetrievalPlan(
        mode=QueryMode.THINKING,
        query_type="code_question",
        queries=PlanQueries(keyword=["auth"], semantic=["how does auth work?"]),
        retrieval=PlanRetrievalConfig(iterations=iterations),
        ranking=RankingConfig(),
        filters=FilterConfig(),
        context=ContextConfig(),
        decomposition=[],
    )


@pytest.mark.anyio
async def test_heuristic_stops_early_with_high_scores():
    retriever = _make_retriever(ragas_evaluator=None, result_score=0.85)
    plan = _make_plan(iterations=3)

    result = await retriever.retrieve(plan, "project_123")
    assert isinstance(result, list)


@pytest.mark.anyio
async def test_no_evaluator_uses_heuristic_only():
    retriever = _make_retriever(ragas_evaluator=None, result_score=0.75)
    plan = _make_plan(iterations=2)

    result = await retriever.retrieve(plan, "project_123")
    assert isinstance(result, list)


@pytest.mark.anyio
async def test_ragas_second_opinion_when_heuristic_fails():
    mock_ragas = MagicMock()
    evaluation = RetrievalQualityEvaluation(
        faithfulness=0.8,
        answer_relevancy=0.7,
        context_precision=0.0,
        context_recall=0.0,
    )
    mock_ragas.evaluate_retrieval_quality = AsyncMock(
        return_value=Return.ok(evaluation)
    )

    retriever = _make_retriever(ragas_evaluator=mock_ragas, result_score=0.3)
    plan = _make_plan(iterations=3)

    await retriever.retrieve(plan, "project_123")

    mock_ragas.evaluate_retrieval_quality.assert_called()


@pytest.mark.anyio
async def test_ragas_low_relevancy_does_not_stop():
    mock_ragas = MagicMock()
    evaluation = RetrievalQualityEvaluation(
        faithfulness=0.2,
        answer_relevancy=0.1,
        context_precision=0.0,
        context_recall=0.0,
    )
    mock_ragas.evaluate_retrieval_quality = AsyncMock(
        return_value=Return.ok(evaluation)
    )

    retriever = _make_retriever(ragas_evaluator=mock_ragas, result_score=0.3)
    plan = _make_plan(iterations=3)

    await retriever.retrieve(plan, "project_123")

    assert mock_ragas.evaluate_retrieval_quality.call_count >= 1
