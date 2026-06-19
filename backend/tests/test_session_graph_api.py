import pytest
from unittest.mock import AsyncMock, patch


@pytest.mark.asyncio
async def test_get_session_graph_returns_empty():
    with patch(
        "src.api.routes.chat.session_graph.get_session_graph_repository"
    ) as mock_repo:
        mock_instance = AsyncMock()
        mock_instance.get_graph = AsyncMock(return_value={"nodes": [], "edges": []})
        mock_repo.return_value = mock_instance

        from src.api.routes.chat.session_graph import get_session_graph

        result = await get_session_graph(session_id="sess1", user_id="user1")

        assert result.data.nodes == []
        assert result.data.edges == []


@pytest.mark.asyncio
async def test_get_session_graph_returns_data():
    mock_nodes = [
        {
            "id": "n1",
            "label": "Foo",
            "type": "function",
            "file_path": "a.py",
            "start_line": 1,
        }
    ]
    mock_edges = [{"source": "n1", "target": "n2", "type": "CALLS"}]

    with patch(
        "src.api.routes.chat.session_graph.get_session_graph_repository"
    ) as mock_repo:
        mock_instance = AsyncMock()
        mock_instance.get_graph = AsyncMock(
            return_value={"nodes": mock_nodes, "edges": mock_edges}
        )
        mock_repo.return_value = mock_instance

        from src.api.routes.chat.session_graph import get_session_graph

        result = await get_session_graph(session_id="sess1", user_id="user1")

        assert len(result.data.nodes) == 1
        assert result.data.nodes[0].label == "Foo"
        assert len(result.data.edges) == 1
        assert result.data.edges[0].type == "CALLS"
