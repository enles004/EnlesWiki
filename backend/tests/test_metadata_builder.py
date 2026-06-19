import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.adapters.enles_wiki.indexers.metadata_builder import build_semantic_metadata
from src.domain.semantic_metadata import SemanticMetadata


class TestBuildSemanticMetadata:
    def test_llm_metadata_used_when_confident(self):
        symbol = {"docstring": "", "name": "foo"}
        llm_meta = SemanticMetadata(
            summary="LLM summary",
            purpose="LLM purpose",
            domain="auth",
            confidence=0.8,
        )
        result = build_semantic_metadata(symbol, llm_metadata=llm_meta)
        assert result.summary == "LLM summary"
        assert result.confidence == 0.8

    def test_rule_fallback_when_llm_low_confidence(self):
        symbol = {
            "docstring": "Authenticate user",
            "name": "login",
            "imports": ["from auth import verify"],
        }
        llm_meta = SemanticMetadata(confidence=0.2)
        rule_metadata = {
            "file_type": "SERVICE",
            "domain": "auth",
            "responsibilities": ["create"],
            "side_effects": ["log"],
            "confidence": 0.7,
        }
        result = build_semantic_metadata(
            symbol, rule_metadata=rule_metadata, llm_metadata=llm_meta
        )
        assert result.domain == "auth"
        assert result.confidence == 0.7
        assert result.summary == "Authenticate user"

    def test_rule_fallback_when_no_llm(self):
        symbol = {
            "docstring": "Process payment",
            "name": "handle_payment",
            "imports": ["import stripe"],
        }
        rule_metadata = {
            "file_type": "CONTROLLER",
            "domain": "payment",
            "responsibilities": ["update"],
            "side_effects": ["http"],
            "confidence": 0.6,
        }
        result = build_semantic_metadata(symbol, rule_metadata=rule_metadata)
        assert result.domain == "payment"
        assert result.purpose == "CONTROLLER"
        assert result.confidence == 0.6

    def test_empty_default_when_nothing_provided(self):
        symbol = {"name": "x"}
        result = build_semantic_metadata(symbol)
        assert result.confidence == 0.1
        assert result.summary == "X"
        assert result.domain == "unknown"

    def test_summary_from_docstring_first_line(self):
        symbol = {
            "docstring": "First line of docstring\nSecond line",
            "name": "foo",
        }
        rule_metadata = {
            "file_type": "CODE",
            "domain": "general",
            "responsibilities": [],
            "side_effects": [],
            "confidence": 0.5,
        }
        result = build_semantic_metadata(symbol, rule_metadata=rule_metadata)
        assert result.summary == "First line of docstring"

    def test_summary_from_name_when_no_docstring(self):
        symbol = {"docstring": "", "name": "handle_user_login"}
        rule_metadata = {
            "file_type": "CODE",
            "domain": "general",
            "responsibilities": [],
            "side_effects": [],
            "confidence": 0.5,
        }
        result = build_semantic_metadata(symbol, rule_metadata=rule_metadata)
        assert "handle" in result.summary.lower() or "login" in result.summary.lower()

    def test_summary_truncated_to_200_chars(self):
        symbol = {"docstring": "x" * 300, "name": "foo"}
        rule_metadata = {
            "file_type": "CODE",
            "domain": "general",
            "responsibilities": [],
            "side_effects": [],
            "confidence": 0.5,
        }
        result = build_semantic_metadata(symbol, rule_metadata=rule_metadata)
        assert len(result.summary) <= 200

    def test_layer_inferred_from_file_path(self):
        symbol = {
            "docstring": "",
            "name": "UserModel",
            "file_path": "src/models/user.py",
        }
        rule_metadata = {
            "file_type": "MODEL",
            "domain": "user",
            "responsibilities": [],
            "side_effects": [],
            "confidence": 0.5,
        }
        result = build_semantic_metadata(symbol, rule_metadata=rule_metadata)
        assert result.layer == "model"

    def test_dependencies_from_imports(self):
        symbol = {
            "docstring": "",
            "name": "foo",
            "imports": ["a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k"],
        }
        rule_metadata = {
            "file_type": "CODE",
            "domain": "general",
            "responsibilities": [],
            "side_effects": [],
            "confidence": 0.5,
        }
        result = build_semantic_metadata(symbol, rule_metadata=rule_metadata)
        assert len(result.dependencies) <= 10


class TestInferLayer:
    def test_models_path(self):
        from src.adapters.enles_wiki.indexers.metadata_builder import _infer_layer

        assert _infer_layer({"file_path": "src/models/user.py"}) == "model"

    def test_routes_path(self):
        from src.adapters.enles_wiki.indexers.metadata_builder import _infer_layer

        assert _infer_layer({"file_path": "src/api/routes.py"}) == "controller"

    def test_services_path(self):
        from src.adapters.enles_wiki.indexers.metadata_builder import _infer_layer

        assert _infer_layer({"file_path": "src/services/auth.py"}) == "service"

    def test_adapters_path(self):
        from src.adapters.enles_wiki.indexers.metadata_builder import _infer_layer

        assert (
            _infer_layer({"file_path": "src/adapters/storage/neo4j.py"})
            == "infrastructure"
        )

    def test_tests_path(self):
        from src.adapters.enles_wiki.indexers.metadata_builder import _infer_layer

        assert _infer_layer({"file_path": "tests/test_user.py"}) == "test"

    def test_unknown_path(self):
        from src.adapters.enles_wiki.indexers.metadata_builder import _infer_layer

        assert _infer_layer({"file_path": "src/main.py"}) == "unknown"
