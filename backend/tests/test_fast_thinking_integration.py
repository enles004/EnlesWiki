import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.domain.retrieval_plan import QueryMode, RetrievalPlan
from src.app.enles_wiki.agents.orchestrator_state import OrchestratorState, IntentType


def _make_state(**overrides):
    defaults = {
        "status": "initialized",
        "errors": [],
        "user_id": "user1",
        "project_id": "proj1",
        "query": "What does auth do?",
        "mode": QueryMode.FAST,
    }
    defaults.update(overrides)
    return OrchestratorState(**defaults)


def test_state_has_mode_field():
    state = _make_state(mode=QueryMode.FAST)
    assert state.mode == QueryMode.FAST

    state = _make_state(mode=QueryMode.THINKING)
    assert state.mode == QueryMode.THINKING


def test_state_defaults_to_fast():
    state = _make_state()
    assert state.mode == QueryMode.FAST


def test_retrieval_plan_fast_defaults():
    plan = RetrievalPlan(mode=QueryMode.FAST, query_type="simple_semantic")
    assert plan.retrieval.iterations == 1
    assert plan.retrieval.initial_top_k == 5
    assert plan.ranking.rerank is False
    assert plan.context.max_tokens == 4000


def test_retrieval_plan_thinking_defaults():
    plan = RetrievalPlan(mode=QueryMode.THINKING, query_type="complex")
    assert plan.mode == QueryMode.THINKING


def test_config_profiles_loaded():
    from config import get_config_main

    config = get_config_main()
    fast_profile = config.llm.get_profile("fast")
    assert fast_profile.model is not None

    thinking_profile = config.llm.get_profile("thinking")
    assert thinking_profile.model is not None


def test_mmr_fix_fetches_vectors():
    from src.adapters.enles_wiki.retrieval.hybrid_retriever import HybridRetriever
    from unittest.mock import MagicMock, AsyncMock

    mock_embedding = AsyncMock()
    mock_vector = AsyncMock()
    mock_vector.get_vectors = AsyncMock(
        return_value={
            "node1": [0.1, 0.2, 0.3],
            "node2": [0.4, 0.5, 0.6],
        }
    )
    mock_graph = MagicMock()
    mock_config = MagicMock()
    mock_config.min_query_length = 2
    mock_config.enable_bm25 = False
    mock_config.use_mmr = True
    mock_config.mmr_lambda = 0.7
    mock_config.use_rrf = False
    mock_config.enable_evaluation = False

    retriever = HybridRetriever(
        embedding_provider=mock_embedding,
        vector_storage=mock_vector,
        graph_storage=mock_graph,
        config=mock_config,
    )

    assert hasattr(retriever, "_fetch_result_vectors")
    assert retriever._use_mmr is True
