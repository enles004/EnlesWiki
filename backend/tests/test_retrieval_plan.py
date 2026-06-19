import pytest
from src.domain.retrieval_plan import (
    QueryMode,
    RetrievalPlan,
    PlanQueries,
    RetrievalConfig,
    RankingConfig,
    FilterConfig,
    ContextConfig,
)


def test_query_mode_values():
    assert QueryMode.FAST == "fast"
    assert QueryMode.THINKING == "thinking"


def test_retrieval_plan_default_fast():
    plan = RetrievalPlan(
        mode=QueryMode.FAST,
        query_type="simple_semantic",
        queries=PlanQueries(semantic=["auth function"]),
    )
    assert plan.mode == QueryMode.FAST
    assert plan.retrieval.initial_top_k == 5
    assert plan.retrieval.iterations == 1
    assert plan.ranking.rerank is False
    assert plan.filters.aggressive_pruning is False
    assert plan.context.max_tokens == 4000
    assert plan.decomposition == []


def test_retrieval_plan_thinking_custom():
    plan = RetrievalPlan(
        mode=QueryMode.THINKING,
        query_type="complex",
        queries=PlanQueries(
            keyword=["auth", "middleware"],
            semantic=["how does authentication middleware work"],
        ),
        retrieval=RetrievalConfig(initial_top_k=30, final_top_k=10, iterations=2),
        ranking=RankingConfig(method="hybrid", rerank=True),
        filters=FilterConfig(deduplicate=True, diversity=True, min_score=0.2),
        context=ContextConfig(max_chunks=10, max_tokens=12000, strategy="grouped"),
        decomposition=["What auth strategies exist?", "How is middleware chained?"],
    )
    assert plan.mode == QueryMode.THINKING
    assert plan.retrieval.initial_top_k == 30
    assert plan.retrieval.final_top_k == 10
    assert plan.retrieval.iterations == 2
    assert plan.ranking.rerank is True
    assert plan.filters.diversity is True
    assert plan.context.strategy == "grouped"
    assert len(plan.decomposition) == 2


def test_retrieval_plan_json_roundtrip():
    plan = RetrievalPlan(
        mode=QueryMode.THINKING,
        query_type="multi_hop",
        queries=PlanQueries(semantic=["test query"]),
    )
    json_str = plan.model_dump_json()
    restored = RetrievalPlan.model_validate_json(json_str)
    assert restored.mode == plan.mode
    assert restored.query_type == plan.query_type
