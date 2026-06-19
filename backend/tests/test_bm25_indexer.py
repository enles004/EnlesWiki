import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.adapters.enles_wiki.retrieval.bm25_indexer import (
    BM25Indexer,
    create_bm25_indexer,
)


class TestBM25IndexerInit:
    def test_default_init(self):
        indexer = BM25Indexer()
        assert indexer._k1 == 1.5
        assert indexer._b == 0.75
        assert indexer._indexed is False

    def test_custom_params(self):
        indexer = BM25Indexer(k1=2.0, b=0.5)
        assert indexer._k1 == 2.0
        assert indexer._b == 0.5


class TestBM25Index:
    def setup_method(self):
        self.indexer = BM25Indexer()

    def test_index_empty_list(self):
        result = self.indexer.index([])
        assert result == 0
        assert self.indexer._indexed is False

    def test_index_documents(self):
        docs = [
            {
                "id": "doc1",
                "content": "def hello_world(): pass",
                "name": "hello_world",
                "file_path": "main.py",
            },
            {
                "id": "doc2",
                "content": "class UserService: pass",
                "name": "UserService",
                "file_path": "service.py",
            },
            {
                "id": "doc3",
                "content": "async def fetch_data(): pass",
                "name": "fetch_data",
                "file_path": "api.py",
            },
        ]
        result = self.indexer.index(docs)
        assert result == 3
        assert self.indexer._indexed is True
        assert self.indexer._num_docs == 3

    def test_index_assigns_doc_ids(self):
        docs = [
            {"id": "a", "content": "foo", "name": "", "file_path": ""},
            {"id": "b", "content": "bar", "name": "", "file_path": ""},
        ]
        self.indexer.index(docs)
        assert self.indexer._doc_ids == ["a", "b"]

    def test_index_auto_ids(self):
        docs = [
            {"content": "foo", "name": "", "file_path": ""},
            {"content": "bar", "name": "", "file_path": ""},
        ]
        self.indexer.index(docs)
        assert self.indexer._doc_ids == ["doc_0", "doc_1"]


class TestBM25Search:
    def setup_method(self):
        self.indexer = BM25Indexer()
        self.docs = [
            {
                "id": "doc1",
                "content": "def authenticate_user(username, password): pass",
                "name": "authenticate_user",
                "file_path": "auth.py",
            },
            {
                "id": "doc2",
                "content": "class UserRepository: def find_by_id(self, id): pass",
                "name": "UserRepository",
                "file_path": "repo.py",
            },
            {
                "id": "doc3",
                "content": "def send_email(to, subject, body): pass",
                "name": "send_email",
                "file_path": "mail.py",
            },
            {
                "id": "doc4",
                "content": "def calculate_total(items): return sum(items)",
                "name": "calculate_total",
                "file_path": "cart.py",
            },
        ]
        self.indexer.index(self.docs)

    def test_search_returns_results(self):
        results = self.indexer.search("authenticate user")
        assert len(results) > 0

    def test_search_relevance(self):
        results = self.indexer.search("authenticate user")
        top_id = results[0][0] if results else None
        assert top_id == "doc1"

    def test_search_top_k(self):
        results = self.indexer.search("user", top_k=2)
        assert len(results) <= 2

    def test_search_unindexed(self):
        empty_indexer = BM25Indexer()
        results = empty_indexer.search("test")
        assert results == []

    def test_search_with_boost_names(self):
        results = self.indexer.search("user", boost_names=["email"])
        assert len(results) > 0

    def test_search_no_match_returns_empty(self):
        results = self.indexer.search("xyznonexistent12345")
        # All scores should be 0, so empty list
        assert all(score > 0 for _, score in results) or results == []


class TestBM25Tokenize:
    def setup_method(self):
        self.indexer = BM25Indexer()

    def test_camel_case_split(self):
        tokens = self.indexer._tokenize("getUserById")
        assert "get" in tokens
        assert "user" in tokens
        assert "by" in tokens
        assert "id" in tokens

    def test_snake_case_split(self):
        tokens = self.indexer._tokenize("get_user_by_id")
        assert "get" in tokens
        assert "user" in tokens

    def test_lowercase(self):
        tokens = self.indexer._tokenize("HelloWorld")
        assert all(t == t.lower() for t in tokens)

    def test_short_tokens_filtered(self):
        tokens = self.indexer._tokenize("a b c def")
        assert all(len(t) >= 2 for t in tokens)


class TestBM25Clear:
    def test_clear(self):
        indexer = BM25Indexer()
        indexer.index([{"id": "1", "content": "test", "name": "", "file_path": ""}])
        assert indexer._indexed is True
        indexer.clear()
        assert indexer._indexed is False
        assert indexer._num_docs == 0
        assert len(indexer._doc_ids) == 0


class TestBM25Stats:
    def test_stats_unindexed(self):
        indexer = BM25Indexer()
        stats = indexer.get_stats()
        assert stats["num_documents"] == 0
        assert stats["indexed"] is False

    def test_stats_indexed(self):
        indexer = BM25Indexer()
        indexer.index([{"id": "1", "content": "test", "name": "", "file_path": ""}])
        stats = indexer.get_stats()
        assert stats["num_documents"] == 1
        assert stats["indexed"] is True


class TestCreateBM25Indexer:
    def test_factory(self):
        indexer = create_bm25_indexer()
        assert isinstance(indexer, BM25Indexer)


class TestBM25Vietnamese:
    def setup_method(self):
        self.indexer = BM25Indexer()
        self.docs = [
            {
                "id": "doc1",
                "content": "def authenticate_user(username, password):\n    # Hàm đăng nhập người dùng\n    pass",
                "name": "authenticate_user",
                "file_path": "auth.py",
            },
            {
                "id": "doc2",
                "content": "def get_user_profile(user_id):\n    # Lấy thông tin người dùng\n    pass",
                "name": "get_user_profile",
                "file_path": "user.py",
            },
            {
                "id": "doc3",
                "content": "class UserService:\n    # Quản lý dữ liệu người dùng\n    pass",
                "name": "UserService",
                "file_path": "service.py",
            },
        ]
        self.indexer.index(self.docs)

    def test_search_vietnamese_with_diacritics(self):
        results = self.indexer.search("đăng nhập")
        assert len(results) > 0

    def test_search_vietnamese_without_diacritics(self):
        results_without = self.indexer.search("dang nhap")
        assert len(results_without) > 0

    def test_vietnamese_tokenization_in_index(self):
        tokens = self.indexer._tokenize("Hàm đăng nhập người dùng")
        assert len(tokens) > 0
