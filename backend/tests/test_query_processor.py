import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.adapters.enles_wiki.retrieval.query_processor import (
    QueryProcessor,
    ProcessedQuery,
)
from src.adapters.enles_wiki.nlp.vietnamese import VietnameseNLP


class TestQueryProcessorInit:
    def test_default_init(self):
        qp = QueryProcessor(use_transformers=False)
        assert qp._min_length == 2
        assert qp._default_lang == "vi"
        assert qp._transformer_pipeline is None

    def test_custom_init(self):
        qp = QueryProcessor(min_length=3, default_lang="en", use_transformers=False)
        assert qp._min_length == 3
        assert qp._default_lang == "en"


class TestDetectLanguage:
    def setup_method(self):
        self.qp = QueryProcessor(use_transformers=False)

    def test_empty_query_returns_default(self):
        assert self.qp.detect_language("") == "vi"

    def test_english_detected(self):
        assert self.qp.detect_language("hello world") == "en"

    def test_vietnamese_detected(self):
        result = self.qp.detect_language("tìm kiếm người dùng")
        assert result == "vi"

    def test_mixed_vietnamese_english(self):
        result = self.qp.detect_language("search tìm kiếm")
        assert result in ("vi", "en")


class TestProcess:
    def setup_method(self):
        self.qp = QueryProcessor(use_transformers=False)

    def test_empty_query(self):
        result = self.qp.process("")
        assert result.tokens == []
        assert result.intent == "unknown"

    def test_short_query(self):
        result = self.qp.process("a")
        assert result.tokens == []
        assert result.intent == "unknown"

    def test_find_intent_english(self):
        result = self.qp.process("find user authentication")
        assert result.intent == "find"

    def test_explain_intent_english(self):
        result = self.qp.process("how does authentication work")
        assert result.intent == "explain"

    def test_debug_intent_english(self):
        result = self.qp.process("fix the error in login")
        assert result.intent == "debug"

    def test_general_intent(self):
        result = self.qp.process("user profile settings")
        assert result.intent == "general"

    def test_code_entities_extracted(self):
        result = self.qp.process("find getUserById function")
        assert len(result.code_entities) > 0

    def test_tokens_are_unique(self):
        result = self.qp.process("find find find user user")
        assert len(result.tokens) == len(set(result.tokens))

    def test_synonym_expansion(self):
        result = self.qp.process("show me the login page")
        assert any(t == "get" for t in result.tokens)

    def test_context_keywords_added(self):
        result = self.qp.process(
            "search function", context={"keywords": ["database", "query"]}
        )
        assert "database" in result.tokens
        assert "query" in result.tokens

    def test_original_preserved(self):
        query = "Find all users"
        result = self.qp.process(query)
        assert result.original == query

    def test_min_length_filter(self):
        qp = QueryProcessor(min_length=5, use_transformers=False)
        result = qp.process("hi")
        assert result.tokens == []
        assert result.intent == "unknown"


class TestTokenize:
    def setup_method(self):
        self.qp = QueryProcessor(use_transformers=False)

    def test_basic_tokenize(self):
        tokens = self.qp._tokenize("hello world", "en")
        assert "hello" in tokens
        assert "world" in tokens

    def test_punctuation_removed(self):
        tokens = self.qp._tokenize("hello, world!", "en")
        assert "hello" in tokens
        assert "world" in tokens
        assert "," not in " ".join(tokens)


class TestRemoveStopwords:
    def setup_method(self):
        self.qp = QueryProcessor(use_transformers=False)

    def test_english_stopwords(self):
        result = self.qp._remove_stopwords(["the", "user", "is", "active"], "en")
        assert "the" not in result
        assert "user" in result
        assert "is" not in result

    def test_vietnamese_stopwords(self):
        result = self.qp._remove_stopwords(["của", "tìm", "kiếm", "là"], "vi")
        assert "của" not in result
        assert "tìm" in result

    def test_short_words_filtered(self):
        result = self.qp._remove_stopwords(["a", "ab", "abc"], "en")
        assert "a" not in result
        assert "ab" in result


class TestExpandSynonyms:
    def setup_method(self):
        self.qp = QueryProcessor(use_transformers=False)

    def test_synonym_mapped_to_canonical(self):
        result = self.qp._expand_synonyms(["fetch"], "en")
        assert "get" in result

    def test_unknown_word_kept(self):
        result = self.qp._expand_synonyms(["unusualword"], "en")
        assert "unusualword" in result


class TestExtractCodeEntities:
    def setup_method(self):
        self.qp = QueryProcessor(use_transformers=False)

    def test_camel_case_extracted(self):
        entities = self.qp._extract_code_entities("getUserById")
        assert "getUserById" in entities

    def test_snake_case_extracted(self):
        entities = self.qp._extract_code_entities("get_user_by_id")
        assert "get_user_by_id" in entities

    def test_code_keywords_filtered(self):
        entities = self.qp._extract_code_entities("class def return")
        assert "class" not in entities
        assert "def" not in entities


class TestVietnameseDetection:
    def setup_method(self):
        self.qp = QueryProcessor(use_transformers=False)

    def test_vietnamese_with_diacritics_detected(self):
        assert self.qp.detect_language("tìm kiếm") == "vi"

    def test_vietnamese_without_diacritics_detected(self):
        result = self.qp.detect_language("tim kiem nguoi dung")
        assert result == "vi"

    def test_english_not_vietnamese(self):
        assert self.qp.detect_language("search for user") == "en"

    def test_code_query_english(self):
        assert self.qp.detect_language("def getUserById") == "en"


class TestVietnameseTokenization:
    def setup_method(self):
        self.qp = QueryProcessor(use_transformers=False)

    def test_without_diacritics_still_works(self):
        result_diacritics = self.qp.process("tìm kiếm lỗi")
        result_stripped = self.qp.process("tim kiem loi")
        assert result_diacritics.language == "vi"
        assert result_stripped.language == "vi"

    def test_normalized_query_present(self):
        result = self.qp.process("tìm kiếm đăng nhập")
        assert hasattr(result, "normalized_query")
        assert result.normalized_query != ""


class TestVietnameseStopwords:
    def setup_method(self):
        self.qp = QueryProcessor(use_transformers=False)

    def test_vietnamese_stopwords_with_diacritics_removed(self):
        result = self.qp._remove_stopwords(["của", "tìm", "kiếm"], "vi")
        assert "của" not in result
        assert "tìm" in result

    def test_vietnamese_stopwords_without_diacritics_removed(self):
        result = self.qp._remove_stopwords(["cua", "tim", "kiem"], "vi")
        assert "cua" not in result
        assert "tim" in result


class TestVietnameseSynonyms:
    def setup_method(self):
        self.qp = QueryProcessor(use_transformers=False)

    def test_synonym_without_diacritics(self):
        result = self.qp._expand_synonyms(["login"], "vi")
        assert any(t in result for t in ["đăng nhập", "dang nhap", "login"])

    def test_vietnamese_synonym_maps_to_english(self):
        result = self.qp._expand_synonyms(["tìm"], "vi")
        assert any(t in result for t in ["tìm", "tìm kiếm", "search"])


class TestVietnameseIntent:
    def setup_method(self):
        self.qp = QueryProcessor(use_transformers=False)

    def test_find_intent_vietnamese_diacritics(self):
        result = self.qp.process("tìm hàm đăng nhập")
        assert result.intent == "find"

    def test_find_intent_vietnamese_no_diacritics(self):
        result = self.qp.process("tim ham dang nhap")
        assert result.intent == "find"

    def test_debug_intent_vietnamese(self):
        result = self.qp.process("sửa lỗi đăng nhập")
        assert result.intent == "debug"

    def test_debug_intent_vietnamese_no_diacritics(self):
        result = self.qp.process("sua loi dang nhap")
        assert result.intent == "debug"
