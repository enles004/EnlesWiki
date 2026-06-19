import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.adapters.enles_wiki.nlp.vietnamese import VietnameseNLP


class TestStripDiacritics:
    def setup_method(self):
        self.nlp = VietnameseNLP()

    def test_strips_vietnamese_diacritics(self):
        assert self.nlp.strip_diacritics("tìm kiếm") == "tim kiem"

    def test_strips_all_vowel_forms(self):
        cases = {
            "àáảãạ": "aaaaa",
            "ăằắẳẵặ": "aaaaaa",
            "âầấẩẫậ": "aaaaaa",
            "èéẻẽẹ": "eeeee",
            "êềếểễệ": "eeeeee",
            "ìíỉĩị": "iiiii",
            "òóỏõọ": "ooooo",
            "ôồốổỗộ": "oooooo",
            "ơờớởỡợ": "oooooo",
            "ùúủũụ": "uuuuu",
            "ưừứửữự": "uuuuuu",
            "ỳýỷỹỵ": "yyyyy",
        }
        for inp, expected in cases.items():
            assert self.nlp.strip_diacritics(inp) == expected, f"Failed for {inp}"

    def test_strips_d(self):
        assert self.nlp.strip_diacritics("đăng nhập") == "dang nhap"

    def test_preserves_english(self):
        assert self.nlp.strip_diacritics("hello world") == "hello world"

    def test_handles_empty_string(self):
        assert self.nlp.strip_diacritics("") == ""

    def test_mixed_vietnamese_english(self):
        result = self.nlp.strip_diacritics("lập trình Python")
        assert result == "lap trinh Python"


class TestNormalize:
    def setup_method(self):
        self.nlp = VietnameseNLP()

    def test_lowercases_and_strips(self):
        assert self.nlp.normalize("TÌM KIẾM") == "tim kiem"

    def test_handles_empty(self):
        assert self.nlp.normalize("") == ""

    def test_preserves_ascii(self):
        assert self.nlp.normalize("Hello World") == "hello world"

    def test_mixed_case_diacritics(self):
        assert self.nlp.normalize("Đăng Nhập") == "dang nhap"


class TestIsVietnamese:
    def setup_method(self):
        self.nlp = VietnameseNLP()

    def test_detects_with_diacritics(self):
        assert self.nlp.is_vietnamese("tìm kiếm trong cơ sở dữ liệu") is True

    def test_detects_without_diacritics(self):
        text = "tim kiem trong co so du lieu"
        assert self.nlp.is_vietnamese(text) is True

    def test_rejects_english(self):
        assert self.nlp.is_vietnamese("hello world foo bar") is False

    def test_rejects_code(self):
        assert self.nlp.is_vietnamese("def function(arg): return arg + 1") is False

    def test_handles_empty(self):
        assert self.nlp.is_vietnamese("") is False

    def test_detects_telex_patterns(self):
        assert self.nlp.is_vietnamese("dang nhap he thong") is True

    def test_single_diacritical_word(self):
        assert self.nlp.is_vietnamese("tìm") is True

    def test_mixed_vietnamese_english(self):
        assert self.nlp.is_vietnamese("tìm kiếm code") is True


class TestSegment:
    def setup_method(self):
        self.nlp = VietnameseNLP()

    def test_preserves_compound_words(self):
        tokens = self.nlp.segment("tìm kiếm đăng nhập")
        assert len(tokens) > 0
        assert any("tìm" in t for t in tokens) or any(
            "tim" in t.lower() for t in tokens
        )

    def test_handles_english(self):
        tokens = self.nlp.segment("hello world")
        assert tokens == ["hello", "world"]

    def test_handles_empty(self):
        assert self.nlp.segment("") == []

    def test_single_word(self):
        tokens = self.nlp.segment("hello")
        assert tokens == ["hello"]

    def test_vietnamese_compound(self):
        tokens = self.nlp.segment("cơ sở dữ liệu")
        assert len(tokens) > 0


class TestExpandVariants:
    def setup_method(self):
        self.nlp = VietnameseNLP()

    def test_returns_both_forms(self):
        result = self.nlp.expand_variants("tìm")
        assert "tìm" in result
        assert "tim" in result

    def test_english_unchanged(self):
        result = self.nlp.expand_variants("hello")
        assert result == ["hello"]

    def test_empty_string(self):
        result = self.nlp.expand_variants("")
        assert result == [""]


class TestTokenizeForSearch:
    def setup_method(self):
        self.nlp = VietnameseNLP()

    def test_handles_vietnamese_with_diacritics(self):
        tokens = self.nlp.tokenize_for_search("tìm kiếm")
        assert len(tokens) >= 2
        has_original = any("tìm" in t for t in tokens)
        has_normalized = any("tim" in t.lower() for t in tokens)
        assert has_original or has_normalized

    def test_handles_vietnamese_without_diacritics(self):
        tokens = self.nlp.tokenize_for_search("tim kiem")
        assert len(tokens) >= 2

    def test_handles_english(self):
        tokens = self.nlp.tokenize_for_search("hello world")
        assert "hello" in tokens
        assert "world" in tokens

    def test_handles_empty(self):
        assert self.nlp.tokenize_for_search("") == []

    def test_deduplicates(self):
        tokens = self.nlp.tokenize_for_search("hello hello")
        hello_count = sum(1 for t in tokens if t == "hello")
        assert hello_count == 1

    def test_includes_normalized_variants(self):
        tokens = self.nlp.tokenize_for_search("tìm")
        lower_tokens = [t.lower() for t in tokens]
        assert "tim" in lower_tokens
