import pytest
from unittest.mock import MagicMock

from src.domain.models import SearchResult
from src.domain.retrieval_plan import (
    QueryMode,
    RetrievalPlan,
    PlanQueries,
    RetrievalConfig,
    RankingConfig,
    ContextConfig,
    FilterConfig,
)
from libs.result import Ok

from src.adapters.enles_wiki.services.iterative_retriever.standard_iterative_retriever import (
    StandardIterativeRetriever,
)


class AsyncMock(MagicMock):
    async def __call__(self, *args, **kwargs):
        return super().__call__(*args, **kwargs)


def _make_result(node_id: str, score: float) -> SearchResult:
    return SearchResult(
        node_id=node_id,
        file_path=f"src/{node_id}.py",
        start_line=1,
        end_line=10,
        code_text=f"# code for {node_id}",
        score=score,
    )


def _fast_plan() -> RetrievalPlan:
    return RetrievalPlan(
        mode=QueryMode.FAST,
        query_type="keyword",
        queries=PlanQueries(keyword=["test query"]),
        retrieval=RetrievalConfig(iterations=1, initial_top_k=5, final_top_k=5),
        ranking=RankingConfig(rerank=False),
        filters=FilterConfig(),
        context=ContextConfig(),
    )


def _thinking_plan(iterations: int = 3) -> RetrievalPlan:
    return RetrievalPlan(
        mode=QueryMode.THINKING,
        query_type="semantic",
        queries=PlanQueries(semantic=["explain auth"]),
        retrieval=RetrievalConfig(
            iterations=iterations, initial_top_k=5, final_top_k=5
        ),
        ranking=RankingConfig(rerank=True),
        filters=FilterConfig(),
        context=ContextConfig(),
    )


def _build_retriever(
    retrieve_return=None,
    rerank_return=None,
) -> StandardIterativeRetriever:
    hybrid = MagicMock()
    hybrid.retrieve = AsyncMock(return_value=Ok(retrieve_return or []))

    reranker = MagicMock()
    reranker.rerank = AsyncMock(
        side_effect=lambda q, c, **kw: rerank_return if rerank_return is not None else c
    )

    ctx_mgr = MagicMock()
    ctx_mgr.fit_context.side_effect = lambda items, **kw: (items, True)

    generator = MagicMock()
    generator.generate = AsyncMock(return_value=Ok("[]"))
    generator.setting = "test"

    return StandardIterativeRetriever(
        hybrid_retriever=hybrid,
        reranker=reranker,
        context_manager=ctx_mgr,
        generator=generator,
    )


@pytest.mark.anyio
async def test_fast_mode_single_iteration():
    results = [_make_result("node1", 0.9), _make_result("node2", 0.8)]
    retriever = _build_retriever(retrieve_return=results)
    plan = _fast_plan()

    output = await retriever.retrieve(plan, "project-1")

    assert len(output) == 2
    assert output[0]["node_id"] == "node1"
    retriever._retriever.retrieve.assert_called_once_with("test query", 5, "project-1")
    retriever._reranker.rerank.assert_not_called()


@pytest.mark.anyio
async def test_thinking_mode_stops_when_sufficient():
    good_results = [
        _make_result("n1", 0.85),
        _make_result("n2", 0.80),
        _make_result("n3", 0.75),
    ]
    retriever = _build_retriever(retrieve_return=good_results)
    plan = _thinking_plan(iterations=3)

    output = await retriever.retrieve(plan, "project-1")

    assert len(output) == 3
    assert all(o["node_id"].startswith("n") for o in output)
    assert retriever._retriever.retrieve.call_count == 1
