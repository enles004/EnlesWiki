import sys
import os
from unittest.mock import AsyncMock, MagicMock

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.adapters.enles_wiki.retrieval.hybrid_retriever import HybridRetriever
from config import RetrievalConfig


def _make_config() -> RetrievalConfig:
    return RetrievalConfig(
        enable_bm25=False,
        use_rrf=False,
        use_mmr=False,
        enable_evaluation=False,
    )


def _make_retriever(config: RetrievalConfig = None) -> HybridRetriever:
    config = config or _make_config()
    mock_embedding = MagicMock()
    mock_embedding.embed_query = AsyncMock(return_value=[0.1] * 768)
    mock_vector = MagicMock()
    mock_vector.search = AsyncMock(return_value=[])
    mock_vector.get_all = AsyncMock(return_value=[])
    mock_graph = MagicMock()
    mock_graph.query = AsyncMock(return_value=[])
    return HybridRetriever(
        embedding_provider=mock_embedding,
        vector_storage=mock_vector,
        graph_storage=mock_graph,
        config=config,
    )


@pytest.mark.anyio
async def test_neighbor_with_zero_relevance_is_filtered():
    retriever = _make_retriever()

    neighbor_content = (
        "function calculateArea(width, height) { return width * height; }"
    )
    query_tokens = {"authenticate", "user", "login"}

    result = retriever._filter_neighbor(
        neighbor_content=neighbor_content,
        query_tokens=query_tokens,
        neighbor_score=0.6,
        min_relevance=0.05,
    )
    assert result is False


@pytest.mark.anyio
async def test_neighbor_with_relevance_passes():
    retriever = _make_retriever()

    neighbor_content = "def authenticate_user(username, password): return check_credentials(username, password)"
    query_tokens = {"authenticate", "user", "login"}

    result = retriever._filter_neighbor(
        neighbor_content=neighbor_content,
        query_tokens=query_tokens,
        neighbor_score=0.6,
        min_relevance=0.05,
    )
    assert result is True
