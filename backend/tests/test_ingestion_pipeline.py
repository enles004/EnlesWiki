import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.app.enles_wiki.ingestion_pipeline import IngestionPipeline


class TestCheckSupportedLanguages:
    def _make_pipeline(self):
        from unittest.mock import MagicMock

        original_init = IngestionPipeline.__init__

        def mock_init(self, config):
            self._config = config

        IngestionPipeline.__init__ = mock_init
        pipeline = IngestionPipeline(MagicMock())
        IngestionPipeline.__init__ = original_init
        return pipeline

    def test_python_files_supported(self):
        pipeline = self._make_pipeline()
        result = pipeline._check_supported_languages(["main.py", "utils.py"])
        assert result["has_supported"] is True
        assert ".py" in result["detected_extensions"]

    def test_java_files_supported(self):
        pipeline = self._make_pipeline()
        result = pipeline._check_supported_languages(["Main.java"])
        assert result["has_supported"] is True
        assert ".java" in result["detected_extensions"]

    def test_go_files_supported(self):
        pipeline = self._make_pipeline()
        result = pipeline._check_supported_languages(["main.go"])
        assert result["has_supported"] is True

    def test_csharp_files_supported(self):
        pipeline = self._make_pipeline()
        result = pipeline._check_supported_languages(["Program.cs"])
        assert result["has_supported"] is True

    def test_rust_files_supported(self):
        pipeline = self._make_pipeline()
        result = pipeline._check_supported_languages(["main.rs"])
        assert result["has_supported"] is True

    def test_js_ts_files_supported(self):
        pipeline = self._make_pipeline()
        result = pipeline._check_supported_languages(["app.js", "index.tsx"])
        assert result["has_supported"] is True
        assert ".js" in result["detected_extensions"]
        assert ".tsx" in result["detected_extensions"]

    def test_unsupported_files_only(self):
        pipeline = self._make_pipeline()
        result = pipeline._check_supported_languages(
            ["README.md", "style.css", "data.json"]
        )
        assert result["has_supported"] is False
        assert ".md" in result["detected_extensions"]
        assert ".css" in result["detected_extensions"]
        assert ".json" in result["detected_extensions"]

    def test_mixed_files(self):
        pipeline = self._make_pipeline()
        result = pipeline._check_supported_languages(
            ["main.py", "README.md", "config.yaml"]
        )
        assert result["has_supported"] is True
        assert ".py" in result["detected_extensions"]

    def test_empty_file_list(self):
        pipeline = self._make_pipeline()
        result = pipeline._check_supported_languages([])
        assert result["has_supported"] is False
        assert len(result["detected_extensions"]) == 0

    def test_supported_extensions_populated(self):
        pipeline = self._make_pipeline()
        result = pipeline._check_supported_languages(["main.py"])
        assert ".py" in result["supported_extensions"]
        assert ".java" in result["supported_extensions"]
        assert ".go" in result["supported_extensions"]
        assert ".cs" in result["supported_extensions"]
        assert ".rs" in result["supported_extensions"]

    def test_case_insensitive_extensions(self):
        pipeline = self._make_pipeline()
        result = pipeline._check_supported_languages(["Main.PY"])
        assert result["has_supported"] is True
