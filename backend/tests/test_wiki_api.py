import json

import pytest
from unittest.mock import AsyncMock, MagicMock

from src.app.use_cases.wiki.type_mapping import normalize_type
from src.app.use_cases.wiki.get_tree import GetTreeUseCase, GetTreeCommand
from src.app.use_cases.wiki.search_entities import (
    SearchEntitiesUseCase,
    SearchEntitiesCommand,
)
from src.app.use_cases.wiki.get_entity import GetEntityUseCase, GetEntityCommand
from src.app.use_cases.wiki.get_file_entities import (
    GetFileEntitiesUseCase,
    GetFileEntitiesCommand,
)
from src.api.schemas.wiki import (
    EntitySummary,
    EntityDetail,
    FileTreeNode,
    FileTreeResponse,
    FileEntitiesResponse,
    SearchResponse,
)


def test_normalize_known_types():
    assert normalize_type("class_definition") == "Class"
    assert normalize_type("function_definition") == "Function"
    assert normalize_type("method_definition") == "Method"
    assert normalize_type("arrow_function") == "Function"
    assert normalize_type("class_declaration") == "Class"
    assert normalize_type("function_declaration") == "Function"


def test_normalize_fallback_chunk_type():
    assert normalize_type("unknown_type", "class") == "Class"
    assert normalize_type("unknown_type", "function") == "Function"
    assert normalize_type("unknown_type", "method") == "Method"


def test_normalize_fallback_raw():
    assert normalize_type("custom_type") == "custom_type"
    assert normalize_type("custom_type", "") == "custom_type"


def test_schema_imports():
    e = EntitySummary(
        id="a", name="test", type="Function", file_path="f.py", start_line=1
    )
    assert e.type == "Function"


@pytest.fixture
def mock_graph():
    graph = AsyncMock()
    graph.query = AsyncMock(return_value=[])
    return graph


@pytest.fixture
def mock_uow():
    uow = MagicMock()
    mock_ug_repo = AsyncMock()
    mock_ug_repo.find_by_user_id = AsyncMock(
        return_value=MagicMock(is_err=lambda: False, ok_value=MagicMock(id="ug1"))
    )
    mock_repo = MagicMock()
    mock_repo.name = "test-repo"
    mock_repo_repo = AsyncMock()
    mock_repo_repo.get_by_id = AsyncMock(return_value=mock_repo)
    uow.__aenter__ = AsyncMock(
        return_value=MagicMock(
            user_github_repository=mock_ug_repo,
            repo_repository=mock_repo_repo,
        )
    )
    uow.__aexit__ = AsyncMock(return_value=False)
    return uow


@pytest.mark.asyncio
async def test_get_tree_builds_nested_tree(mock_graph, mock_uow):
    mock_graph.query.return_value = [
        {
            "file_path": "src/foo.py",
            "entities": [
                {
                    "id": "1",
                    "name": "Foo",
                    "type": "class",
                    "ts_type": "class_definition",
                    "start_line": 5,
                }
            ],
        },
        {
            "file_path": "src/bar/baz.py",
            "entities": [
                {
                    "id": "2",
                    "name": "baz",
                    "type": "function",
                    "ts_type": "function_definition",
                    "start_line": 10,
                }
            ],
        },
    ]

    use_case = GetTreeUseCase(graph=mock_graph, unit_of_work=mock_uow)
    result = await use_case.execute(GetTreeCommand(user_id="u1", repo_id="r1"))

    assert result.is_ok()
    r = result.ok_value
    assert r.repo_id == "r1"
    assert r.repo_name == "test-repo"

    src_dir = r.tree[0]
    assert src_dir["path"] == "src"
    assert src_dir["type"] == "directory"
    assert src_dir["children"] is not None
    assert len(src_dir["children"]) == 2

    foo_node = src_dir["children"][0]
    assert foo_node["path"] == "src/foo.py"
    assert foo_node["type"] == "file"
    assert len(foo_node["entities"]) == 1
    assert foo_node["entities"][0]["type"] == "Class"

    bar_dir = src_dir["children"][1]
    assert bar_dir["path"] == "src/bar"
    assert bar_dir["type"] == "directory"

    baz_node = bar_dir["children"][0]
    assert baz_node["path"] == "src/bar/baz.py"
    assert baz_node["entities"][0]["type"] == "Function"


@pytest.mark.asyncio
async def test_search_entities_with_type_filter(mock_graph):
    mock_graph.query.return_value = [
        {
            "id": "1",
            "name": "MyClass",
            "ts_type": "class_definition",
            "chunk_type": "class",
            "file_path": "a.py",
            "start_line": 1,
        },
    ]

    use_case = SearchEntitiesUseCase(graph=mock_graph)
    result = await use_case.execute(
        SearchEntitiesCommand(repo_id="r1", query="My", entity_type="class")
    )

    assert result.is_ok()
    assert len(result.ok_value.results) == 1
    assert result.ok_value.results[0]["name"] == "MyClass"
    assert result.ok_value.results[0]["type"] == "Class"

    call_args = mock_graph.query.call_args
    assert "entity_type" in call_args[0][1]


@pytest.mark.asyncio
async def test_search_entities_without_type_filter(mock_graph):
    mock_graph.query.return_value = [
        {
            "id": "2",
            "name": "helper",
            "ts_type": "function_definition",
            "chunk_type": "function",
            "file_path": "b.py",
            "start_line": 5,
        },
    ]

    use_case = SearchEntitiesUseCase(graph=mock_graph)
    result = await use_case.execute(SearchEntitiesCommand(repo_id="r1", query="help"))

    assert result.is_ok()
    assert len(result.ok_value.results) == 1
    assert result.ok_value.results[0]["type"] == "Function"


@pytest.mark.asyncio
async def test_get_entity_not_found(mock_graph):
    mock_graph.query.return_value = []

    use_case = GetEntityUseCase(graph=mock_graph)
    result = await use_case.execute(GetEntityCommand(repo_id="r1", node_id="x"))

    assert result.is_err()
    assert result.err_value.code == "entity_not_found"


@pytest.mark.asyncio
async def test_get_entity_with_callers_and_parent(mock_graph):
    node_props = {
        "id": "n1",
        "name": "my_method",
        "type": "method_definition",
        "chunk_type": "method",
        "file_path": "svc.py",
        "start_line": 10,
        "end_line": 20,
        "content": "def my_method(): pass",
        "docstring": "Does stuff",
        "parameters": "()",
        "return_type": "None",
        "decorators": '["@route"]',
        "semantic_metadata": '{"purpose": "test"}',
        "parent_context": "MyClass",
    }

    call_count = 0

    async def mock_query(cypher, params=None):
        nonlocal call_count
        call_count += 1
        if "RETURN n" in cypher and "caller" not in cypher and "callee" not in cypher:
            return [{"n": node_props}]
        if "CALLS]->(n" in cypher:
            return [
                {
                    "id": "c1",
                    "name": "caller_fn",
                    "ts_type": "function_definition",
                    "chunk_type": "function",
                    "file_path": "a.py",
                    "start_line": 5,
                }
            ]
        if "CALLS]->(callee" in cypher:
            return [
                {
                    "id": "c2",
                    "name": "callee_fn",
                    "ts_type": "function_definition",
                    "chunk_type": "function",
                    "file_path": "b.py",
                    "start_line": 8,
                }
            ]
        if "chunk_type: 'class'" in cypher:
            return [
                {
                    "id": "p1",
                    "name": "MyClass",
                    "ts_type": "class_definition",
                    "chunk_type": "class",
                    "file_path": "svc.py",
                    "start_line": 1,
                }
            ]
        return []

    mock_graph.query.side_effect = mock_query

    use_case = GetEntityUseCase(graph=mock_graph)
    result = await use_case.execute(GetEntityCommand(repo_id="r1", node_id="n1"))

    assert result.is_ok()
    e = result.ok_value.entity
    assert e["name"] == "my_method"
    assert e["type"] == "Method"
    assert e["source_code"] == "def my_method(): pass"
    assert e["decorators"] == ["@route"]
    assert e["semantic_metadata"] == {"purpose": "test"}
    assert len(e["callers"]) == 1
    assert e["callers"][0]["name"] == "caller_fn"
    assert len(e["callees"]) == 1
    assert e["callees"][0]["name"] == "callee_fn"
    assert e["parent"]["name"] == "MyClass"


@pytest.mark.asyncio
async def test_get_file_entities(mock_graph):
    mock_graph.query.return_value = [
        {
            "id": "1",
            "name": "Foo",
            "ts_type": "class_definition",
            "chunk_type": "class",
            "start_line": 1,
            "end_line": 10,
            "description": "A class",
        },
        {
            "id": "2",
            "name": "bar",
            "ts_type": "function_definition",
            "chunk_type": "function",
            "start_line": 12,
            "end_line": 15,
            "description": None,
        },
    ]

    use_case = GetFileEntitiesUseCase(graph=mock_graph)
    result = await use_case.execute(
        GetFileEntitiesCommand(repo_id="r1", file_path="src/main.py")
    )

    assert result.is_ok()
    r = result.ok_value
    assert r.file_path == "src/main.py"
    assert len(r.entities) == 2
    assert r.entities[0]["type"] == "Class"
    assert r.entities[0]["description"] == "A class"
    assert r.entities[1]["type"] == "Function"
    assert r.entities[1]["end_line"] == 15
