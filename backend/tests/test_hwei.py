import pytest
from unittest.mock import AsyncMock, MagicMock
from libs.result import Return

from src.app.enles_wiki.agents.team.agent_task import AgentTask
from src.adapters.enles_wiki.agents.team.hwei import HweiDiagramIllustrator
from src.adapters.enles_wiki.agents.team.hwei.tools import HweiTools


def test_hwei_instantiation():
    hwei = HweiDiagramIllustrator(generator=MagicMock())
    assert hwei.name == "Hwei"
    assert hwei.role == "Diagram Illustrator"


@pytest.mark.anyio
async def test_hwei_execute_skips_when_no_context():
    generator = MagicMock()
    generator.generate = AsyncMock()

    hwei = HweiDiagramIllustrator(generator=generator)
    task = AgentTask(
        agent_name="Hwei",
        query="something vague",
        context={"snippets": [], "graph_context": {}, "intent": "ask"},
    )

    result = await hwei.execute(task)

    assert result.status == "success"
    assert len(result.output.diagrams) == 0
    generator.generate.assert_not_called()


@pytest.mark.anyio
async def test_hwei_execute_generates_diagram():
    generator = MagicMock()
    mock_mermaid = "sequenceDiagram\n  Alice->>Bob: Hello"
    generator.generate = AsyncMock(return_value=Return.ok(f"```mermaid\n{mock_mermaid}\n```"))

    hwei = HweiDiagramIllustrator(generator=generator)
    task = AgentTask(
        agent_name="Hwei",
        query="Show me the flow",
        context={
            "snippets": [
                {"file_path": "auth.py", "code_text": "def login(): pass"},
                {"file_path": "db.py", "code_text": "def save(): pass"}
            ],
            "graph_context": {},
        },
    )

    result = await hwei.execute(task)

    assert result.status == "success"
    assert len(result.output.diagrams) == 1
    d = result.output.diagrams[0]
    assert d.type == "sequence"
    assert d.mermaid_code == mock_mermaid
    assert d.diagram_type == "mermaid"
    assert "Generated sequence diagram" in result.trace_step["label"]


@pytest.mark.anyio
async def test_hwei_execute_fallback_selection():
    generator = MagicMock()
    mock_mermaid = "flowchart TD\n  A --> B"
    generator.generate = AsyncMock(return_value=Return.ok(mock_mermaid))

    hwei = HweiDiagramIllustrator(generator=generator)
    
    # 1. Fallback to sequence diagram when 2+ snippets and no graph
    task_seq = AgentTask(
        agent_name="Hwei",
        query="Show me the flow",
        context={
            "snippets": [
                {"file_path": "auth.py", "code_text": "def login(): pass"},
                {"file_path": "db.py", "code_text": "def save(): pass"}
            ],
            "graph_context": {},
        },
    )
    result_seq = await hwei.execute(task_seq)
    assert len(result_seq.output.diagrams) == 1
    assert result_seq.output.diagrams[0].type == "sequence"

    # 2. Fallback to architecture diagram when graph nodes/edges exist
    task_arch = AgentTask(
        agent_name="Hwei",
        query="Show me the structure",
        context={
            "snippets": [],
            "graph_context": {
                "nodes": [{"id": "user_service"}],
                "edges": [],
            },
        },
    )
    result_arch = await hwei.execute(task_arch)
    assert len(result_arch.output.diagrams) == 1
    assert result_arch.output.diagrams[0].type == "architecture"


@pytest.mark.anyio
async def test_hwei_execute_explicit_diagram_type():
    generator = MagicMock()
    mock_mermaid = "classDiagram\n  class Animal"
    generator.generate = AsyncMock(return_value=Return.ok(mock_mermaid))

    hwei = HweiDiagramIllustrator(generator=generator)
    task = AgentTask(
        agent_name="Hwei",
        query="Show class diagram",
        context={
            "snippets": [{"file_path": "models.py", "code_text": "class Animal: pass"}],
            "graph_context": {},
            "diagram_type": "class_diagram",
        },
    )

    result = await hwei.execute(task)

    assert result.status == "success"
    assert len(result.output.diagrams) == 1
    assert result.output.diagrams[0].type == "class_diagram"


@pytest.mark.anyio
async def test_hwei_execute_handles_llm_failure():
    generator = MagicMock()
    generator.generate = AsyncMock(return_value=Return.err(Exception("LLM error")))

    hwei = HweiDiagramIllustrator(generator=generator)
    task = AgentTask(
        agent_name="Hwei",
        query="Show flow",
        context={
            "snippets": [
                {"file_path": "a.py", "code_text": "def a(): pass"},
                {"file_path": "b.py", "code_text": "def b(): pass"}
            ],
            "graph_context": {},
        },
    )

    result = await hwei.execute(task)

    assert result.status == "success"
    assert len(result.output.diagrams) == 0


@pytest.mark.anyio
async def test_hwei_execute_handles_exception():
    generator = MagicMock()
    generator.generate = AsyncMock(side_effect=RuntimeError("boom"))

    hwei = HweiDiagramIllustrator(generator=generator)
    task = AgentTask(
        agent_name="Hwei",
        query="Show flow",
        context={
            "snippets": [
                {"file_path": "a.py", "code_text": "def a(): pass"},
                {"file_path": "b.py", "code_text": "def b(): pass"}
            ],
            "graph_context": {},
        },
    )

    result = await hwei.execute(task)

    assert result.status == "success"
    assert len(result.output.diagrams) == 0


@pytest.mark.anyio
async def test_hwei_dispatch_tool():
    generator = MagicMock()
    mock_mermaid = "erDiagram\n  CUSTOMER ||--o{ ORDER : places"
    generator.generate = AsyncMock(return_value=Return.ok(mock_mermaid))

    hwei = HweiDiagramIllustrator(generator=generator)
    task = AgentTask(
        agent_name="Hwei",
        query="Show ERD",
        context={
            "tool": "generate_diagram",
            "diagram_type": "erd",
            "snippets": [{"file_path": "schema.py", "code_text": "create table users..."}],
            "graph_context": {},
        },
    )

    result = await hwei.execute(task)

    assert result.status == "success"
    assert len(result.output.diagrams) == 1
    assert result.output.diagrams[0].type == "erd"
    assert result.output.diagrams[0].mermaid_code == mock_mermaid


def test_hwei_extract_linked_nodes():
    hwei = HweiDiagramIllustrator(generator=MagicMock())
    graph_context = {
        "nodes": [
            {"id": "auth_service"},
            {"id": "db_service"},
            {"id": "ignored_service"},
        ]
    }
    mermaid_code = """
    flowchart TD
      auth_service --> db_service
    """
    linked = hwei._extract_linked_nodes(graph_context, mermaid_code)
    assert "auth_service" in linked
    assert "db_service" in linked
    assert "ignored_service" not in linked


def test_hwei_tools_parse_mermaid_code():
    tools = HweiTools(generator=MagicMock())
    
    # Wrapped in ```mermaid ... ```
    raw1 = "Here is the diagram:\n```mermaid\nflowchart TD\n  A --> B\n```\nHope it helps!"
    assert tools.parse_mermaid_code(raw1) == "flowchart TD\n  A --> B"
    
    # Wrapped in general code fence
    raw2 = "```\nsequenceDiagram\n  Alice->Bob: Hi\n```"
    assert tools.parse_mermaid_code(raw2) == "sequenceDiagram\n  Alice->Bob: Hi"

    # Raw mermaid starting with keyword
    raw3 = "classDiagram\n  class Animal"
    assert tools.parse_mermaid_code(raw3) == "classDiagram\n  class Animal"

    # Non-mermaid garbage
    assert tools.parse_mermaid_code("Not mermaid code") is None
