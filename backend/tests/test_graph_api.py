from unittest.mock import AsyncMock

import pytest

from src.api.schemas.graph import (
    GraphNode,
    GraphEdge,
    GraphStats,
    GraphResponse,
    PathResponse,
    ImpactNode,
    ImpactResponse,
    CircularDependency,
    CircularResponse,
)
from src.app.use_cases.graph.get_graph import GetGraphUseCase, GetGraphCommand
from src.app.use_cases.graph.get_stats import GetGraphStatsUseCase, GetGraphStatsCommand
from src.app.use_cases.graph.get_paths import GetPathsUseCase, GetPathsCommand
from src.app.use_cases.graph.get_impact import GetImpactUseCase, GetImpactCommand
from src.app.use_cases.graph.get_circular import GetCircularUseCase, GetCircularCommand


def test_graph_node_schema():
    node = GraphNode(
        id="proj_main_py_main_1",
        label="main",
        type="function",
        file_path="main.py",
        start_line=1,
    )
    assert node.label == "main"
    assert node.end_line is None


def test_graph_edge_schema():
    edge = GraphEdge(source="a", target="b", type="CALLS")
    assert edge.source == "a"


def test_graph_stats_schema():
    stats = GraphStats(
        total_nodes=100,
        total_edges=200,
        by_type={"class": 20, "function": 80},
        by_file={"main.py": 10},
    )
    assert stats.total_nodes == 100


def test_graph_response_schema():
    resp = GraphResponse(
        nodes=[
            GraphNode(
                id="a", label="A", type="function", file_path="a.py", start_line=1
            )
        ],
        edges=[GraphEdge(source="a", target="b", type="CALLS")],
        stats=GraphStats(total_nodes=1, total_edges=1),
    )
    assert len(resp.nodes) == 1


def test_impact_node_schema():
    node = ImpactNode(
        id="a", label="A", type="function", file_path="a.py", start_line=1, distance=2
    )
    assert node.distance == 2


def test_circular_response_schema():
    resp = CircularResponse(
        cycles=[CircularDependency(cycle=["a", "b", "a"], files=["a.py", "b.py"])]
    )
    assert len(resp.cycles) == 1


@pytest.fixture
def mock_graph():
    graph = AsyncMock()
    graph.query = AsyncMock(return_value=[])
    return graph


@pytest.mark.asyncio
async def test_get_graph_empty(mock_graph):
    use_case = GetGraphUseCase(graph=mock_graph)
    result = await use_case.execute(GetGraphCommand(project_id="test"))
    assert result.is_ok
    data = result.value
    assert data.stats.total_nodes == 0
    assert data.stats.total_edges == 0


@pytest.mark.asyncio
async def test_get_graph_with_nodes(mock_graph):
    mock_graph.query = AsyncMock(
        side_effect=[
            [
                {
                    "n_id": "a",
                    "n_name": "main",
                    "n_chunk_type": "function",
                    "n_file_path": "main.py",
                    "n_start_line": 1,
                    "n_end_line": 10,
                },
                {
                    "n_id": "b",
                    "n_name": "App",
                    "n_chunk_type": "class",
                    "n_file_path": "app.py",
                    "n_start_line": 5,
                    "n_end_line": 50,
                },
            ],
            [
                {"a_id": "a", "b_id": "b", "rel_type": "CALLS"},
            ],
        ]
    )
    use_case = GetGraphUseCase(graph=mock_graph)
    result = await use_case.execute(GetGraphCommand(project_id="test"))
    assert result.is_ok
    data = result.value
    assert data.stats.total_nodes == 2
    assert data.stats.total_edges == 1
    assert data.stats.by_type == {"function": 1, "class": 1}
    assert len(data.nodes) == 2
    assert len(data.edges) == 1


@pytest.mark.asyncio
async def test_get_graph_query_error(mock_graph):
    mock_graph.query = AsyncMock(side_effect=Exception("db error"))
    use_case = GetGraphUseCase(graph=mock_graph)
    result = await use_case.execute(GetGraphCommand(project_id="test"))
    assert result.is_err


@pytest.mark.asyncio
async def test_get_stats_empty(mock_graph):
    use_case = GetGraphStatsUseCase(graph=mock_graph)
    result = await use_case.execute(GetGraphStatsCommand(project_id="test"))
    assert result.is_ok
    assert result.value.total_nodes == 0
    assert result.value.total_edges == 0


@pytest.mark.asyncio
async def test_get_stats_with_data(mock_graph):
    mock_graph.query = AsyncMock(
        side_effect=[
            [
                {"type": "function", "count": 50},
                {"type": "class", "count": 20},
            ],
            [{"total": 120}],
            [
                {"file_path": "main.py", "count": 30},
                {"file_path": "app.py", "count": 20},
            ],
        ]
    )
    use_case = GetGraphStatsUseCase(graph=mock_graph)
    result = await use_case.execute(GetGraphStatsCommand(project_id="test"))
    assert result.is_ok
    stats = result.value
    assert stats.total_nodes == 70
    assert stats.total_edges == 120
    assert stats.by_type == {"function": 50, "class": 20}


@pytest.mark.asyncio
async def test_get_paths_no_path():
    mock_traversal = AsyncMock()
    mock_traversal.find_path = AsyncMock(return_value=[])
    use_case = GetPathsUseCase(traversal=mock_traversal)
    result = await use_case.execute(
        GetPathsCommand(project_id="test", from_id="a", to_id="b")
    )
    assert result.is_ok
    assert len(result.value.path) == 0


@pytest.mark.asyncio
async def test_get_paths_found():
    path_data = [
        {
            "id": "a",
            "name": "main",
            "type": "function_definition",
            "file_path": "main.py",
            "start_line": 1,
        },
        {
            "id": "b",
            "name": "handler",
            "type": "function_definition",
            "file_path": "app.py",
            "start_line": 5,
        },
    ]
    mock_traversal = AsyncMock()
    mock_traversal.find_path = AsyncMock(return_value=path_data)
    use_case = GetPathsUseCase(traversal=mock_traversal)
    result = await use_case.execute(
        GetPathsCommand(project_id="test", from_id="a", to_id="b")
    )
    assert result.is_ok
    assert len(result.value.path) == 2


@pytest.mark.asyncio
async def test_get_impact_empty():
    mock_traversal = AsyncMock()
    mock_traversal.find_impact = AsyncMock(return_value=[])
    use_case = GetImpactUseCase(traversal=mock_traversal)
    result = await use_case.execute(
        GetImpactCommand(project_id="test", node_id="some_node")
    )
    assert result.is_ok
    assert len(result.value.nodes) == 0


@pytest.mark.asyncio
async def test_get_impact_with_data():
    impact_data = [
        {
            "id": "c1",
            "name": "caller1",
            "file_path": "a.py",
            "start_line": 1,
            "type": "function_definition",
            "distance": 1,
        },
        {
            "id": "c2",
            "name": "caller2",
            "file_path": "b.py",
            "start_line": 5,
            "type": "function_definition",
            "distance": 2,
        },
    ]
    mock_traversal = AsyncMock()
    mock_traversal.find_impact = AsyncMock(return_value=impact_data)
    use_case = GetImpactUseCase(traversal=mock_traversal)
    result = await use_case.execute(
        GetImpactCommand(project_id="test", node_id="some_node", depth=3)
    )
    assert result.is_ok
    assert len(result.value.nodes) == 2
    assert result.value.nodes[0].distance == 1


@pytest.mark.asyncio
async def test_get_circular_empty():
    mock_traversal = AsyncMock()
    mock_traversal.find_circular_dependencies = AsyncMock(return_value=[])
    use_case = GetCircularUseCase(traversal=mock_traversal)
    result = await use_case.execute(GetCircularCommand(project_id="test"))
    assert result.is_ok
    assert len(result.value.cycles) == 0


@pytest.mark.asyncio
async def test_get_circular_found():
    cycle_data = [
        {"cycle_names": ["a", "b", "a"], "cycle_files": ["a.py", "b.py"]},
    ]
    mock_traversal = AsyncMock()
    mock_traversal.find_circular_dependencies = AsyncMock(return_value=cycle_data)
    use_case = GetCircularUseCase(traversal=mock_traversal)
    result = await use_case.execute(GetCircularCommand(project_id="test"))
    assert result.is_ok
    assert len(result.value.cycles) == 1
    assert result.value.cycles[0].cycle == ["a", "b", "a"]
