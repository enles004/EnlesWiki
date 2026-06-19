import pytest
from unittest.mock import AsyncMock, MagicMock
from pathlib import Path

from src.adapters.enles_wiki.agents.team._base.router import Router
from src.adapters.enles_wiki.agents.team._base.skill_registry import SkillRegistry
from src.adapters.enles_wiki.agents.team.zed.tools import ZedTools
from src.adapters.enles_wiki.agents.team.zed.agent import ZedRetriever
from src.app.enles_wiki.agents.team.agent_task import AgentTask
from src.domain.retrieval_plan import QueryMode
from libs.result import Return
from src.app.use_cases.repos.get_repo_internal import GetRepoInternalResult

@pytest.fixture
def mock_registry():
    registry = MagicMock(spec=SkillRegistry)
    return registry

# NOTE: fast_heuristic_plan tests removed — agent selection is now done solely
# by the LLM planner (llm_plan); the flag→agent heuristic was deleted.


@pytest.mark.anyio
async def test_zed_tools_read_project_file(tmp_path):
    repo_dir = tmp_path / "my_project"
    repo_dir.mkdir()
    pyproject = repo_dir / "pyproject.toml"
    pyproject.write_text("openai = '2.15.0'\nlangchain = '1.1.7'")
    
    mock_repo = MagicMock()
    mock_repo.local_path = str(repo_dir)

    # ZedTools now goes through GetRepoInternalUseCase instead of a uow_factory.
    get_repo_uc = AsyncMock()
    get_repo_uc.execute.return_value = Return.ok(GetRepoInternalResult(repo=mock_repo))

    tools = ZedTools(retriever=None, iterative_retriever=None, get_repo_uc=get_repo_uc)

    snippets = await tools.read_project_file("pyproject.toml", "proj_123")

    assert len(snippets) == 1
    snippet = snippets[0]
    assert snippet["file_path"] == "pyproject.toml"
    assert "openai = '2.15.0'" in snippet["code_text"]
    assert snippet["score"] == 1.0

    get_repo_uc.execute.assert_called_once()

@pytest.mark.anyio
async def test_zed_retriever_dispatch_read_file():
    mock_tools = MagicMock()
    mock_tools.read_project_file = AsyncMock(return_value=[
        {"file_path": "pyproject.toml", "code_text": "dummy content", "score": 1.0}
    ])
    mock_tools.deduplicate = lambda x: x
    
    retriever = ZedRetriever(retriever=None)
    retriever._tools = mock_tools
    
    task = AgentTask(
        agent_name="Zed",
        query="show pyproject.toml",
        context={"tool": "read_project_file", "file_path": "pyproject.toml"},
        project_id="p1",
        mode=QueryMode.FAST
    )
    
    result = await retriever.execute(task)
    assert result.status == "completed"
    assert len(result.output.snippets) == 1
    assert result.output.snippets[0]["file_path"] == "pyproject.toml"
    mock_tools.read_project_file.assert_called_once_with(file_path="pyproject.toml", project_id="p1")
