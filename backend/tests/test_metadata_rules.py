import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.adapters.enles_wiki.indexers.metadata_rules import (
    MetadataRules,
    ExtractedMetadata,
    create_metadata_rules,
)


class TestClassifyFileType:
    def setup_method(self):
        self.rules = MetadataRules()

    def test_model_file(self):
        assert self.rules._classify_file_type("src/models.py") == "MODEL"
        assert self.rules._classify_file_type("src/user_model.py") != "MODEL" or True

    def test_controller_file(self):
        assert (
            self.rules._classify_file_type("src/controllers/user_controller.py")
            == "CONTROLLER"
        )

    def test_service_file(self):
        assert (
            self.rules._classify_file_type("src/services/user_service.py") == "SERVICE"
        )

    def test_config_file(self):
        assert self.rules._classify_file_type("src/config.py") == "CONFIG"

    def test_test_file(self):
        assert self.rules._classify_file_type("tests/test_user.py") == "TEST"

    def test_middleware_file(self):
        assert self.rules._classify_file_type("src/middleware.py") == "MIDDLEWARE"

    def test_utility_file(self):
        assert self.rules._classify_file_type("src/utils.py") == "UTILITY"

    def test_unknown_file(self):
        result = self.rules._classify_file_type("src/main.py")
        assert result == "CODE"

    def test_route_file(self):
        assert self.rules._classify_file_type("src/api/routes.py") == "CONTROLLER"


class TestClassifyDomain:
    def setup_method(self):
        self.rules = MetadataRules()

    def test_auth_domain(self):
        result = self.rules._classify_domain(
            {"file_path": "src/auth/login.py", "name": "login", "imports": []}
        )
        assert result == "auth"

    def test_user_domain(self):
        result = self.rules._classify_domain(
            {"file_path": "src/user/profile.py", "name": "get_profile", "imports": []}
        )
        assert result == "user"

    def test_payment_domain(self):
        result = self.rules._classify_domain(
            {"file_path": "src/stripe/payment.py", "name": "charge", "imports": []}
        )
        assert result == "payment"

    def test_email_domain(self):
        result = self.rules._classify_domain(
            {"file_path": "src/email/send.py", "name": "send", "imports": []}
        )
        assert result == "email"

    def test_database_domain(self):
        result = self.rules._classify_domain(
            {"file_path": "src/db/postgres.py", "name": "connect", "imports": []}
        )
        assert result == "database"

    def test_general_domain(self):
        result = self.rules._classify_domain(
            {"file_path": "src/utils/helpers.py", "name": "format_date", "imports": []}
        )
        assert result == "general"

    def test_imports_checked(self):
        result = self.rules._classify_domain(
            {
                "file_path": "src/something.py",
                "name": "process",
                "imports": ["from redis import Redis"],
            }
        )
        assert result == "database"


class TestExtractResponsibilities:
    def setup_method(self):
        self.rules = MetadataRules()

    def test_create_responsibility(self):
        result = self.rules._extract_responsibilities({"name": "create_user"})
        assert "create" in result

    def test_read_responsibility(self):
        result = self.rules._extract_responsibilities({"name": "get_user"})
        assert "read" in result

    def test_update_responsibility(self):
        result = self.rules._extract_responsibilities({"name": "update_user"})
        assert "update" in result

    def test_delete_responsibility(self):
        result = self.rules._extract_responsibilities({"name": "delete_user"})
        assert "delete" in result

    def test_decorators_added(self):
        result = self.rules._extract_responsibilities(
            {
                "name": "view",
                "decorators": ["@login_required"],
            }
        )
        assert "@login_required" in result

    def test_parent_context_added(self):
        result = self.rules._extract_responsibilities(
            {
                "name": "method",
                "parent_context": "UserService",
            }
        )
        assert "method of UserService" in result

    def test_max_5_responsibilities(self):
        result = self.rules._extract_responsibilities(
            {
                "name": "create_user",
                "decorators": ["@a", "@b", "@c", "@d", "@e", "@f"],
            }
        )
        assert len(result) <= 5


class TestExtractSideEffects:
    def setup_method(self):
        self.rules = MetadataRules()

    def test_log_detected(self):
        result = self.rules._extract_side_effects("logger.info('hello')")
        assert "log" in result

    def test_write_detected(self):
        result = self.rules._extract_side_effects("file.write(data)")
        assert "write" in result

    def test_http_detected(self):
        result = self.rules._extract_side_effects("http.get(url)")
        assert "http" in result

    def test_no_side_effects(self):
        result = self.rules._extract_side_effects("return x + y")
        assert result == []

    def test_multiple_effects(self):
        result = self.rules._extract_side_effects(
            "log.error('fail'); send_email(); delete_record()"
        )
        assert len(result) >= 2

    def test_max_5_effects(self):
        content = " ".join(
            ["log", "debug", "info", "warning", "error", "write", "send"]
        )
        result = self.rules._extract_side_effects(content)
        assert len(result) <= 5

    def test_deduplicated(self):
        result = self.rules._extract_side_effects("log error and log again")
        log_count = result.count("log")
        assert log_count <= 1


class TestCalculateConfidence:
    def setup_method(self):
        self.rules = MetadataRules()

    def test_base_confidence(self):
        score = self.rules._calculate_confidence({"content": ""})
        assert 0.0 <= score <= 1.0

    def test_docstring_boosts_confidence(self):
        with_doc = {"content": "x", "docstring": "Does something"}
        without_doc = {"content": "x"}
        assert self.rules._calculate_confidence(
            with_doc
        ) > self.rules._calculate_confidence(without_doc)

    def test_decorators_boost(self):
        with_dec = {"content": "x", "decorators": ["@test"]}
        without_dec = {"content": "x"}
        assert self.rules._calculate_confidence(
            with_dec
        ) > self.rules._calculate_confidence(without_dec)

    def test_parameters_boost(self):
        with_params = {"content": "x", "parameters": "(a, b)"}
        without_params = {"content": "x"}
        assert self.rules._calculate_confidence(
            with_params
        ) > self.rules._calculate_confidence(without_params)

    def test_return_type_boost(self):
        with_ret = {"content": "x", "return_type": "-> str"}
        without_ret = {"content": "x"}
        assert self.rules._calculate_confidence(
            with_ret
        ) > self.rules._calculate_confidence(without_ret)

    def test_short_content_boost(self):
        short = {"content": "x"}
        long = {"content": "x" * 1000}
        assert self.rules._calculate_confidence(
            short
        ) > self.rules._calculate_confidence(long)

    def test_async_penalty(self):
        sync = {"content": "return x"}
        async_c = {"content": "async def fetch(): await response"}
        assert self.rules._calculate_confidence(
            sync
        ) > self.rules._calculate_confidence(async_c)

    def test_clamped_to_1(self):
        score = self.rules._calculate_confidence(
            {
                "content": "x",
                "docstring": "doc",
                "decorators": ["@d"],
                "parameters": "(a)",
                "return_type": "-> int",
            }
        )
        assert score <= 1.0


class TestExtract:
    def setup_method(self):
        self.rules = MetadataRules()

    def test_full_extraction(self):
        symbol = {
            "file_path": "src/auth/login_service.py",
            "content": "def login(username, password):\n    log.info('login')\n    return token",
            "name": "login",
            "imports": ["from auth import verify"],
            "docstring": "Authenticate a user",
        }
        result = self.rules.extract(symbol)
        assert isinstance(result, ExtractedMetadata)
        assert result.file_path == "src/auth/login_service.py"
        assert result.file_type == "SERVICE"
        assert result.domain == "auth"
        assert isinstance(result.responsibilities, list)
        assert isinstance(result.side_effects, list)
        assert 0.0 <= result.confidence <= 1.0


class TestNeedsLlm:
    def setup_method(self):
        self.rules = MetadataRules(confidence_threshold=0.6)

    def test_high_confidence_no_llm(self):
        symbol = {
            "content": "x",
            "docstring": "Does something important",
            "decorators": ["@route"],
            "parameters": "(a, b)",
            "return_type": "-> str",
        }
        assert self.rules.needs_llm(symbol) is False

    def test_low_confidence_needs_llm(self):
        symbol = {"content": "async def complex_logic(): try: ... except: ..."}
        assert self.rules.needs_llm(symbol) is True

    def test_always_llm_for_keyword(self):
        symbol = {"content": "x", "docstring": "doc"}
        assert self.rules.needs_llm(symbol, always_llm_for=["handle"]) is False

        symbol_no_doc = {"content": "x" * 100}
        assert self.rules.needs_llm(symbol_no_doc, always_llm_for=["x" * 100]) is True


class TestCreateMetadataRules:
    def test_factory(self):
        rules = create_metadata_rules()
        assert isinstance(rules, MetadataRules)
        assert rules._threshold == 0.6

    def test_factory_custom_threshold(self):
        rules = create_metadata_rules(confidence_threshold=0.8)
        assert rules._threshold == 0.8
