import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.adapters.enles_wiki.services.context_filter import (
    ContextFilter,
    SectionType,
)


class TestContextFilterSelection:
    def setup_method(self):
        self.all_context = {
            "readme_content": "# My Project\nA great project",
            "graph_data": "## Key Nodes\n- **AuthService** (class) — auth.py",
            "code_snippets": "### auth.py\n```\ndef login(): pass\n```",
            "tech_stack": "Languages: Python\nFrameworks: FastAPI",
            "config_summary": "Languages: Python, Frameworks: FastAPI",
            "config_files_content": "### pyproject.toml\n```\n[project]\n```",
            "build_commands": "pip install -e .\npytest",
            "docker_info": "### Dockerfile\n```\nFROM python:3.10\n```",
            "ci_cd_info": "### ci.yml\n```\non: push\n```",
        }
        self.filter = ContextFilter()

    def test_overview_gets_readme_and_graph(self):
        result = self.filter.filter(SectionType.OVERVIEW, self.all_context)
        assert "readme_content" in result
        assert "graph_data" in result
        assert "docker_info" not in result or result.get("docker_info") == ""
        assert "ci_cd_info" not in result or result.get("ci_cd_info") == ""

    def test_getting_started_gets_config_and_build(self):
        result = self.filter.filter(SectionType.GETTING_STARTED, self.all_context)
        assert "config_files_content" in result
        assert "build_commands" in result
        assert "docker_info" in result

    def test_architecture_gets_graph_and_snippets(self):
        result = self.filter.filter(SectionType.ARCHITECTURE, self.all_context)
        assert "graph_data" in result
        assert "code_snippets" in result
        assert "docker_info" not in result or result.get("docker_info") == ""

    def test_api_reference_gets_snippets_and_graph(self):
        result = self.filter.filter(SectionType.API_REFERENCE, self.all_context)
        assert "code_snippets" in result
        assert "graph_data" in result
        assert "docker_info" not in result or result.get("docker_info") == ""

    def test_deployment_gets_docker_and_ci(self):
        result = self.filter.filter(SectionType.DEPLOYMENT, self.all_context)
        assert "docker_info" in result
        assert "ci_cd_info" in result
        assert "graph_data" not in result or result.get("graph_data") == ""

    def test_custom_gets_everything(self):
        result = self.filter.filter(SectionType.CUSTOM, self.all_context)
        assert len(result) == len(self.all_context)

    def test_missing_keys_use_defaults(self):
        partial = {"readme_content": "readme"}
        result = self.filter.filter(SectionType.OVERVIEW, partial)
        assert result["readme_content"] == "readme"
        assert result["graph_data"] == ""


class TestContextFilterTokenBudget:
    def setup_method(self):
        self.filter = ContextFilter(max_total_chars=1000)

    def test_truncates_long_context(self):
        context = {
            "readme_content": "x" * 5000,
            "graph_data": "y" * 5000,
            "code_snippets": "",
            "tech_stack": "",
            "config_summary": "",
            "config_files_content": "",
            "build_commands": "",
            "docker_info": "",
            "ci_cd_info": "",
        }
        result = self.filter.filter(SectionType.OVERVIEW, context)
        total = sum(len(v) for v in result.values())
        assert total <= 1200
