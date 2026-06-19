import sys
import os
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from unittest.mock import AsyncMock, MagicMock
from src.adapters.enles_wiki.agents.team.wiki_doc_leader import WikiDocLeader


def _make_leader(graph_storage=None):
    gnar = MagicMock()
    gnar.execute = AsyncMock(return_value=MagicMock(output={}, status="success"))
    zed = MagicMock()
    zed.execute = AsyncMock(
        return_value=MagicMock(output={"snippets": []}, status="success")
    )
    doc_writer = MagicMock()
    doc_writer.execute = AsyncMock(
        return_value=MagicMock(
            output={"content_markdown": "# Section\n\nContent."},
            status="success",
        )
    )
    generator = MagicMock()
    return WikiDocLeader(
        gnar=gnar,
        zed=zed,
        doc_writer=doc_writer,
        generator=generator,
        graph_storage=graph_storage,
    )


class TestFetchMetadataFromGraph:
    def setup_method(self):
        self.graph_storage = MagicMock()
        self.graph_storage.query = AsyncMock()
        self.leader = _make_leader(graph_storage=self.graph_storage)

    @pytest.mark.anyio
    async def test_returns_empty_when_no_graph_storage(self):
        leader = _make_leader(graph_storage=None)
        result = await leader._fetch_metadata_from_graph("repo-1")
        assert result["readme"] == ""
        assert result["configs"] == {}
        assert result["docker"] == ""
        assert result["cicd"] == ""

    @pytest.mark.anyio
    async def test_returns_empty_when_neo4j_query_fails(self):
        self.graph_storage.query.side_effect = Exception("connection failed")
        result = await self.leader._fetch_metadata_from_graph("repo-1")
        assert result["readme"] == ""
        assert result["configs"] == {}

    @pytest.mark.anyio
    async def test_fetches_readme_from_graph(self):
        self.graph_storage.query.return_value = [
            {
                "filename": "README",
                "content": "# My Project\n\nHello world",
                "category": "readme",
            },
        ]
        result = await self.leader._fetch_metadata_from_graph("repo-1")
        assert result["readme"] == "# My Project\n\nHello world"

    @pytest.mark.anyio
    async def test_fetches_config_files_from_graph(self):
        self.graph_storage.query.return_value = [
            {
                "filename": "package.json",
                "content": '{"name": "test"}',
                "category": "config",
            },
            {
                "filename": "pyproject.toml",
                "content": "[project]\nname = 'test'",
                "category": "config",
            },
        ]
        result = await self.leader._fetch_metadata_from_graph("repo-1")
        assert "package.json" in result["configs"]
        assert "pyproject.toml" in result["configs"]

    @pytest.mark.anyio
    async def test_fetches_docker_files_from_graph(self):
        self.graph_storage.query.return_value = [
            {
                "filename": "Dockerfile",
                "content": "FROM python:3.11",
                "category": "docker",
            },
        ]
        result = await self.leader._fetch_metadata_from_graph("repo-1")
        assert "### Dockerfile" in result["docker"]
        assert "FROM python:3.11" in result["docker"]

    @pytest.mark.anyio
    async def test_fetches_cicd_files_from_graph(self):
        self.graph_storage.query.return_value = [
            {
                "filename": ".github/workflows/ci.yml",
                "content": "name: CI",
                "category": "cicd",
            },
        ]
        result = await self.leader._fetch_metadata_from_graph("repo-1")
        assert "### .github/workflows/ci.yml" in result["cicd"]
        assert "name: CI" in result["cicd"]

    @pytest.mark.anyio
    async def test_handles_mixed_categories(self):
        self.graph_storage.query.return_value = [
            {"filename": "README", "content": "# Hello", "category": "readme"},
            {
                "filename": "package.json",
                "content": '{"name":"x"}',
                "category": "config",
            },
            {"filename": "Dockerfile", "content": "FROM node", "category": "docker"},
            {
                "filename": ".github/workflows/test.yml",
                "content": "name: Test",
                "category": "cicd",
            },
        ]
        result = await self.leader._fetch_metadata_from_graph("repo-1")
        assert result["readme"] == "# Hello"
        assert "package.json" in result["configs"]
        assert "### Dockerfile" in result["docker"]
        assert "### .github/workflows/test.yml" in result["cicd"]

    @pytest.mark.anyio
    async def test_handles_empty_neo4j_result(self):
        self.graph_storage.query.return_value = []
        result = await self.leader._fetch_metadata_from_graph("repo-1")
        assert result["readme"] == ""
        assert result["configs"] == {}

    @pytest.mark.anyio
    async def test_uses_correct_cypher_query(self):
        self.graph_storage.query.return_value = []
        await self.leader._fetch_metadata_from_graph("repo-42")
        self.graph_storage.query.assert_called_once()
        call_args = self.graph_storage.query.call_args
        assert "MetadataFile" in call_args[0][0]
        assert call_args[0][1] == {"pid": "repo-42"}


class TestGenerateFallback:
    def setup_method(self):
        self.graph_storage = MagicMock()
        self.graph_storage.query = AsyncMock(
            return_value=[
                {
                    "filename": "README",
                    "content": "# Graph README",
                    "category": "readme",
                },
                {
                    "filename": "package.json",
                    "content": '{"name":"proj","dependencies":{"react":"18"}}',
                    "category": "config",
                },
                {
                    "filename": "Dockerfile",
                    "content": "FROM node:18",
                    "category": "docker",
                },
            ]
        )
        self.leader = _make_leader(graph_storage=self.graph_storage)
        self.leader._shen = None
        self.leader._analyzer = None

    @pytest.mark.anyio
    async def test_generate_uses_graph_fallback_when_no_local_files(self, tmp_path):
        empty_dir = str(tmp_path / "nonexistent")
        doc = await self.leader.generate(
            repo_id="repo-1",
            local_path=empty_dir,
            repo_name="test-repo",
            sections_plan=[{"slug": "overview", "title": "Overview"}],
        )
        assert doc is not None
        assert "overview" in doc.sections

    @pytest.mark.anyio
    async def test_generate_section_uses_graph_fallback(self, tmp_path):
        empty_dir = str(tmp_path / "nonexistent")
        slug, content = await self.leader.generate_section(
            repo_id="repo-1",
            local_path=empty_dir,
            repo_name="test-repo",
            section_plan={"slug": "overview", "title": "Overview"},
        )
        assert slug == "overview"
        assert content.content_markdown == "# Section\n\nContent."


class TestStoreMetadataFiles:
    def setup_method(self):
        from src.app.enles_wiki.ingestion_pipeline import IngestionPipeline
        from config import ApplicationConfig
        from unittest.mock import patch

        self.config = MagicMock(spec=ApplicationConfig)
        self.config.embedding = MagicMock()
        self.config.neo4j = MagicMock()
        self.config.qdrant = MagicMock()
        self.config.llm = MagicMock()
        self.config.indexing = MagicMock()
        self.config.indexing.batch_size = 10

    @pytest.mark.anyio
    async def test_stores_readme_as_metadata_file(self, tmp_path):
        from src.app.enles_wiki.ingestion_pipeline import IngestionPipeline

        (tmp_path / "README.md").write_text("# Hello World")
        graph_storage = MagicMock()
        graph_storage.add_nodes_batch = AsyncMock()

        pipeline = MagicMock(spec=IngestionPipeline)
        pipeline._graph_storage = graph_storage

        await IngestionPipeline._store_metadata_files(pipeline, "repo-1", str(tmp_path))

        graph_storage.add_nodes_batch.assert_called_once()
        nodes = graph_storage.add_nodes_batch.call_args[0][0]
        readme_nodes = [n for n in nodes if n[2].get("category") == "readme"]
        assert len(readme_nodes) == 1
        assert readme_nodes[0][2]["content"] == "# Hello World"

    @pytest.mark.anyio
    async def test_stores_config_files(self, tmp_path):
        from src.app.enles_wiki.ingestion_pipeline import IngestionPipeline

        (tmp_path / "package.json").write_text('{"name": "test"}')
        (tmp_path / "pyproject.toml").write_text("[project]\nname='test'")
        graph_storage = MagicMock()
        graph_storage.add_nodes_batch = AsyncMock()

        pipeline = MagicMock(spec=IngestionPipeline)
        pipeline._graph_storage = graph_storage

        await IngestionPipeline._store_metadata_files(pipeline, "repo-1", str(tmp_path))

        nodes = graph_storage.add_nodes_batch.call_args[0][0]
        config_nodes = [n for n in nodes if n[2].get("category") == "config"]
        assert len(config_nodes) == 2
        filenames = {n[2]["filename"] for n in config_nodes}
        assert "package.json" in filenames
        assert "pyproject.toml" in filenames

    @pytest.mark.anyio
    async def test_stores_docker_files(self, tmp_path):
        from src.app.enles_wiki.ingestion_pipeline import IngestionPipeline

        (tmp_path / "Dockerfile").write_text("FROM python:3.11")
        (tmp_path / "docker-compose.yml").write_text("version: '3'")
        graph_storage = MagicMock()
        graph_storage.add_nodes_batch = AsyncMock()

        pipeline = MagicMock(spec=IngestionPipeline)
        pipeline._graph_storage = graph_storage

        await IngestionPipeline._store_metadata_files(pipeline, "repo-1", str(tmp_path))

        nodes = graph_storage.add_nodes_batch.call_args[0][0]
        docker_nodes = [n for n in nodes if n[2].get("category") == "docker"]
        assert len(docker_nodes) == 2

    @pytest.mark.anyio
    async def test_stores_cicd_files(self, tmp_path):
        from src.app.enles_wiki.ingestion_pipeline import IngestionPipeline

        workflows = tmp_path / ".github" / "workflows"
        workflows.mkdir(parents=True)
        (workflows / "ci.yml").write_text("name: CI\non: push")
        graph_storage = MagicMock()
        graph_storage.add_nodes_batch = AsyncMock()

        pipeline = MagicMock(spec=IngestionPipeline)
        pipeline._graph_storage = graph_storage

        await IngestionPipeline._store_metadata_files(pipeline, "repo-1", str(tmp_path))

        nodes = graph_storage.add_nodes_batch.call_args[0][0]
        cicd_nodes = [n for n in nodes if n[2].get("category") == "cicd"]
        assert len(cicd_nodes) == 1
        assert ".github/workflows/ci.yml" in cicd_nodes[0][2]["filename"]

    @pytest.mark.anyio
    async def test_handles_empty_directory(self, tmp_path):
        from src.app.enles_wiki.ingestion_pipeline import IngestionPipeline

        graph_storage = MagicMock()
        graph_storage.add_nodes_batch = AsyncMock()

        pipeline = MagicMock(spec=IngestionPipeline)
        pipeline._graph_storage = graph_storage

        await IngestionPipeline._store_metadata_files(pipeline, "repo-1", str(tmp_path))

        graph_storage.add_nodes_batch.assert_not_called()

    @pytest.mark.anyio
    async def test_handles_neo4j_failure_gracefully(self, tmp_path):
        from src.app.enles_wiki.ingestion_pipeline import IngestionPipeline

        (tmp_path / "README.md").write_text("# Test")
        graph_storage = MagicMock()
        graph_storage.add_nodes_batch = AsyncMock(side_effect=Exception("Neo4j down"))

        pipeline = MagicMock(spec=IngestionPipeline)
        pipeline._graph_storage = graph_storage

        await IngestionPipeline._store_metadata_files(pipeline, "repo-1", str(tmp_path))
