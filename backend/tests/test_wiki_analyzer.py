import sys
import os
import json
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from unittest.mock import MagicMock
from src.adapters.enles_wiki.services.wiki_analyzer import WikiAnalyzer


class AsyncMock(MagicMock):
    async def __call__(self, *args, **kwargs):
        return super().__call__(*args, **kwargs)


def _mock_generator(json_output: dict):
    gen = MagicMock()
    result = MagicMock()
    result.is_ok.return_value = True
    result.is_err.return_value = False
    result.ok_value = json.dumps(json_output)
    gen.generate = AsyncMock(return_value=result)
    return gen


class TestWikiAnalyzerOverview:
    def setup_method(self):
        self.analysis_output = {
            "project_purpose": "A code intelligence platform",
            "problem_solved": "Helps developers understand codebases",
            "features": [
                {
                    "name": "Code Search",
                    "module": "retriever",
                    "file_path": "retriever.py",
                },
            ],
            "tech_stack": [
                {
                    "category": "Language",
                    "technology": "Python",
                    "version": "3.10",
                    "file_path": "pyproject.toml",
                },
            ],
            "architecture_pattern": {
                "name": "Clean Architecture",
                "evidence": "src/domain/ layer",
            },
            "directory_structure": [
                {
                    "path": "src/domain",
                    "purpose": "Domain models",
                    "key_files": ["models.py"],
                },
            ],
            "design_decisions": [],
        }
        self.gen = _mock_generator(self.analysis_output)
        self.analyzer = WikiAnalyzer(generator=self.gen)

    @pytest.mark.anyio
    async def test_analyze_overview_returns_json(self):
        context = {
            "readme_content": "# Test Project",
            "graph_data": "nodes and edges",
            "code_snippets": "some code",
            "tech_stack": "Python",
            "config_summary": "config info",
        }
        result = await self.analyzer.analyze("overview", "test-project", context)
        parsed = json.loads(result)
        assert "project_purpose" in parsed
        assert parsed["project_purpose"] == "A code intelligence platform"


class TestWikiAnalyzerFallback:
    def setup_method(self):
        self.gen = MagicMock()
        bad_result = MagicMock()
        bad_result.is_ok.return_value = False
        bad_result.is_err.return_value = True
        bad_result.err_value = MagicMock(message="LLM failed")
        self.gen.generate = AsyncMock(return_value=bad_result)
        self.analyzer = WikiAnalyzer(generator=self.gen)

    @pytest.mark.anyio
    async def test_returns_empty_on_failure(self):
        context = {"readme_content": "test"}
        result = await self.analyzer.analyze("overview", "test-project", context)
        assert result == ""
