import os
import re
import logging
import warnings
from dataclasses import dataclass
from typing import Optional

from src.adapters.enles_wiki.nlp.vietnamese import VietnameseNLP

os.environ.setdefault("TRANSFORMERS_NO_ADVISORY_WARNINGS", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

logger = logging.getLogger(__name__)

TRANSFORMERS_AVAILABLE = False
_transformer_pipeline = None

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    try:
        from transformers import pipeline as _hf_pipeline

        try:
            import torch

            _transformer_pipeline = _hf_pipeline(
                "text-classification",
                model="cardiffnlp/tweet-topic-21-multi",
                top_k=None,
            )
            TRANSFORMERS_AVAILABLE = True
            logger.info("Loaded transformers pipeline for NLP")
        except ImportError:
            logger.info("torch not installed, using rule-based NLP")
        except Exception as e:
            logger.info(
                "transformers pipeline unavailable (%s), using rule-based NLP", e
            )
    except ImportError:
        logger.info("transformers not installed, using rule-based NLP")


@dataclass
class ProcessedQuery:
    original: str
    tokens: list[str]
    language: str
    intent: str
    code_entities: list[str]
    normalized_query: str = ""


class QueryProcessor:
    """NLP xử lý ngôn ngữ tự nhiên cho queries"""

    STOPWORDS = {
        "en": {
            "the",
            "a",
            "an",
            "in",
            "on",
            "at",
            "to",
            "for",
            "of",
            "is",
            "are",
            "was",
            "were",
            "be",
            "been",
            "being",
            "have",
            "has",
            "had",
            "do",
            "does",
            "did",
            "will",
            "would",
            "could",
            "should",
            "may",
            "might",
            "must",
            "can",
            "this",
            "that",
            "these",
            "those",
            "i",
            "you",
            "he",
            "she",
            "it",
            "we",
            "they",
            "what",
            "which",
            "who",
            "whom",
            "where",
            "when",
            "why",
            "how",
            "all",
            "each",
            "every",
            "both",
            "few",
            "more",
            "most",
            "other",
            "some",
            "such",
            "no",
            "nor",
            "not",
            "only",
            "own",
            "same",
            "so",
            "than",
            "too",
            "very",
            "s",
            "t",
            "d",
            "ll",
            "re",
            "ve",
            "m",
            "o",
            "y",
            "ain",
            "aren",
            "couldn",
            "didn",
            "doesn",
            "hadn",
            "hasn",
            "haven",
            "isn",
            "ma",
            "mightn",
            "mustn",
            "needn",
            "shan",
            "shouldn",
            "wasn",
            "weren",
            "won",
            "wouldn",
        },
        "vi": {
            "của",
            "cua",
            "trong",
            "với",
            "voi",
            "cho",
            "được",
            "duoc",
            "là",
            "la",
            "và",
            "va",
            "các",
            "cac",
            "một",
            "mot",
            "những",
            "nhung",
            "từ",
            "đến",
            "den",
            "về",
            "ve",
            "khi",
            "nếu",
            "neu",
            "thì",
            "thi",
            "bao",
            "nhiêu",
            "nhieu",
            "cũng",
            "cung",
            "như",
            "nhu",
            "hay",
            "đã",
            "da",
            "đang",
            "dang",
            "sẽ",
            "se",
            "phải",
            "phai",
            "không",
            "khong",
            "nên",
            "nen",
            "có",
            "co",
            "lên",
            "len",
            "xuống",
            "xuong",
            "vào",
            "vao",
            "ra",
            "ở",
            "tại",
            "tai",
            "từng",
            "tung",
            "mỗi",
            "này",
            "nay",
            "đó",
            "do",
            "kia",
            "vậy",
            "vay",
            "thế",
            "the",
            "nhỉ",
            "nhé",
            "ạ",
            "ừ",
            "ờ",
        },
    }

    SYNONYMS = {
        "en": {
            "get": [
                "find",
                "search",
                "show",
                "list",
                "fetch",
                "retrieve",
                "locate",
                "where",
            ],
            "create": ["add", "new", "insert", "make", "build", "init"],
            "update": ["edit", "modify", "change", "alter", "patch"],
            "delete": ["remove", "drop", "erase", "clear", "destroy"],
            "auth": [
                "login",
                "logout",
                "signin",
                "signout",
                "password",
                "jwt",
                "token",
                "session",
            ],
            "user": ["account", "profile", "person", "account"],
            "function": ["func", "method", "procedure", "subroutine"],
            "class": ["cls", "type", "object"],
            "config": ["setting", "settings", "options", "preference", "preferences"],
            "test": ["spec", "specs", "unittest", "mock", "fixture"],
            "file": ["files", "source"],
            "code": ["codes", "source"],
            "api": ["endpoint", "route"],
            "error": ["bug", "issue", "exception"],
            "database": ["db", "db"],
        },
        "vi": {
            "tìm": [
                "tìm kiếm",
                "search",
                "show",
                "hiển thị",
                "lấy",
                "tim",
                "tim kiem",
                "hien thi",
            ],
            "tạo": [
                "thêm",
                "mới",
                "add",
                "create",
                "khởi tạo",
                "tao",
                "them",
                "moi",
                "khoi tao",
            ],
            "xóa": ["remove", "delete", "xoá", "bỏ", "xoa", "boa"],
            "sửa": ["update", "edit", "chỉnh sửa", "sua", "chinh sua"],
            "đăng nhập": ["login", "auth", "signin", "dang nhap"],
            "người dùng": ["user", "account", "tài khoản", "nguoi dung", "tai khoan"],
            "hàm": ["function", "method", "func", "ham"],
            "lớp": ["class", "type", "lop"],
            "cấu hình": ["config", "setting", "cau hinh"],
            "kiểm tra": ["test", "spec", "kiem tra"],
            "lỗi": ["error", "bug", "exception", "loi"],
            "dữ liệu": ["data", "database", "db", "du lieu"],
            "giao diện": ["ui", "interface", "frontend", "giao dien"],
            "máy chủ": ["server", "backend", "api", "may chu"],
            "bảo mật": ["security", "auth", "protect", "bao mat"],
            "thư viện": ["library", "package", "module", "thu vien"],
        },
    }

    CODE_KEYWORDS = {
        "en": {
            "def",
            "class",
            "function",
            "method",
            "import",
            "export",
            "return",
            "if",
            "else",
            "elif",
            "for",
            "while",
            "try",
            "except",
            "finally",
            "with",
            "as",
            "async",
            "await",
            "const",
            "let",
            "var",
            "null",
            "undefined",
            "true",
            "false",
            "void",
            "public",
            "private",
            "protected",
            "static",
            "abstract",
            "interface",
            "enum",
            "struct",
            "trait",
            "implements",
            "extends",
            "new",
            "this",
            "super",
            "lambda",
            "yield",
            "raise",
            "pass",
            "break",
            "continue",
            "assert",
            "global",
            "nonlocal",
            "del",
            "in",
            "is",
            "not",
            "and",
            "or",
            "from",
        },
        "vi": {
            "def",
            "class",
            "hàm",
            "phương thức",
            "import",
            "export",
            "return",
            "nếu",
            "khác",
            "thử",
            "ngoại trừ",
            "try",
            "except",
            "async",
            "chờ",
        },
    }

    FIND_TOKENS = {
        "find",
        "search",
        "get",
        "show",
        "list",
        "where",
        "locate",
        "tìm",
        "lấy",
        "show",
        "tim",
        "lay",
        "tim kiem",
        "hien thi",
    }
    EXPLAIN_TOKENS = {
        "how",
        "why",
        "explain",
        "what",
        "work",
        "原理",
        "cách",
        "tại sao",
        "làm sao",
        "cach",
        "tai sao",
        "lam sao",
    }
    DEBUG_TOKENS = {
        "debug",
        "fix",
        "error",
        "bug",
        "issue",
        "problem",
        "fail",
        "sửa",
        "lỗi",
        "sua",
        "loi",
    }

    def __init__(
        self,
        min_length: int = 2,
        default_lang: str = "vi",
        use_transformers: bool = True,
    ):
        self._min_length = min_length
        self._default_lang = default_lang

        self._vn_nlp = VietnameseNLP()

        self._transformer_pipeline = None
        if (
            use_transformers
            and TRANSFORMERS_AVAILABLE
            and _transformer_pipeline is not None
        ):
            self._transformer_pipeline = _transformer_pipeline

    def detect_language(self, query: str) -> str:
        if not query:
            return self._default_lang
        if self._vn_nlp.is_vietnamese(query):
            return "vi"
        return "en"

    def process(self, query: str, context: Optional[dict] = None) -> ProcessedQuery:
        """Process query thành tokens"""
        if not query or len(query.strip()) < self._min_length:
            logger.warning(f"Query too short: {query}")
            return ProcessedQuery(
                original=query or "",
                tokens=[],
                language=self._default_lang,
                intent="unknown",
                code_entities=[],
            )

        lang = self.detect_language(query)

        tokens = self._tokenize(query, lang)
        tokens = self._remove_stopwords(tokens, lang)
        tokens = self._expand_synonyms(tokens, lang)

        code_entities = self._extract_code_entities(query)

        intent = self._detect_intent(tokens)

        if context:
            context_keywords = context.get("keywords", [])
            tokens.extend(context_keywords)

        tokens = list(dict.fromkeys(tokens))

        normalized_query = (
            self._vn_nlp.normalize(query) if lang == "vi" else query.lower()
        )

        return ProcessedQuery(
            original=query,
            tokens=tokens,
            language=lang,
            intent=intent,
            code_entities=code_entities,
            normalized_query=normalized_query,
        )

    def _tokenize(self, text: str, lang: str) -> list[str]:
        text = text.lower()
        text = re.sub(r"[^\w\s]", " ", text)
        if lang == "vi":
            tokens = self._vn_nlp.segment(text)
            return [t for t in tokens if len(t) >= 1]
        words = text.split()
        return [w for w in words if len(w) >= 1]

    def _remove_stopwords(self, words: list[str], lang: str) -> list[str]:
        """Remove stopwords"""
        stopwords = self.STOPWORDS.get(lang, self.STOPWORDS["en"])
        return [w for w in words if w not in stopwords and len(w) >= 2]

    def _expand_synonyms(self, words: list[str], lang: str) -> list[str]:
        """Map synonyms to canonical form"""
        syn_map = self.SYNONYMS.get(lang, self.SYNONYMS["en"])

        expanded = []
        for word in words:
            found = False
            for canonical, synonyms in syn_map.items():
                if word in synonyms:
                    expanded.append(canonical)
                    found = True
                    break
            if not found:
                expanded.append(word)

        return expanded

    def _extract_code_entities(self, query: str) -> list[str]:
        """Trích xuất code identifiers"""
        entities = []

        entities.extend(re.findall(r"[a-z]+[A-Z][a-zA-Z]*", query))

        entities.extend(re.findall(r"[a-z]+_[a-z]+", query))

        entities.extend(re.findall(r"\b[a-z][a-z0-9_]*\b", query.lower()))

        code_kw = self.CODE_KEYWORDS["en"]
        entities = [e for e in entities if e not in code_kw and len(e) > 2]

        return list(dict.fromkeys(entities))[:10]

    def _detect_intent(self, tokens: list[str]) -> str:
        """Phát hiện intent"""
        for t in tokens:
            if t in self.FIND_TOKENS:
                return "find"
            if t in self.EXPLAIN_TOKENS:
                return "explain"
            if t in self.DEBUG_TOKENS:
                return "debug"

        return "general"
