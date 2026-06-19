import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.domain.models import SearchResult
from src.adapters.enles_wiki.retrieval.rrf_fusion import RRFFusion


def _make_result(
    node_id: str, score: float, file_path: str = "src/main.py"
) -> SearchResult:
    return SearchResult(
        code_text=f"code for {node_id}",
        file_path=file_path,
        start_line=1,
        end_line=10,
        node_id=node_id,
        score=score,
        metadata={"name": node_id},
    )


class TestRRFFusionInit:
    def test_default_k(self):
        rrf = RRFFusion()
        assert rrf._k == 60

    def test_custom_k(self):
        rrf = RRFFusion(k=100)
        assert rrf._k == 100


class TestRRFFuse:
    def setup_method(self):
        self.rrf = RRFFusion(k=60)

    def test_fuse_empty_both(self):
        result = self.rrf.fuse([], [])
        assert result == []

    def test_fuse_semantic_only(self):
        semantic = [_make_result("a", 0.9), _make_result("b", 0.7)]
        result = self.rrf.fuse(semantic, [])
        assert len(result) == 2
        assert result[0].node_id in ("a", "b")

    def test_fuse_bm25_only(self):
        bm25 = [("x", 5.0), ("y", 3.0)]
        result = self.rrf.fuse([], bm25)
        assert len(result) == 2
        assert all(r.metadata.get("fusion_method") == "bm25_only" for r in result)

    def test_fuse_returns_results(self):
        semantic = [_make_result("a", 0.9), _make_result("b", 0.7)]
        bm25 = [("b", 5.0)]

        result = self.rrf.fuse(semantic, bm25)
        assert len(result) >= 2

        for r in result:
            assert r.metadata.get("fusion_method") == "rrf"

    def test_fuse_preserves_result_fields(self):
        semantic = [_make_result("a", 0.9, "src/auth.py")]
        bm25 = [("a", 5.0)]

        result = self.rrf.fuse(semantic, bm25)
        assert result[0].file_path == "src/auth.py"
        assert result[0].code_text == "code for a"

    def test_fuse_shared_doc_appears(self):
        semantic = [_make_result("shared", 0.5)]
        bm25 = [("shared", 10.0), ("other", 5.0)]

        result = self.rrf.fuse(semantic, bm25)
        ids = {r.node_id for r in result}
        assert "shared" in ids

    def test_fuse_uses_ensemble_retriever(self):
        rrf = RRFFusion(k=60)
        semantic = [_make_result("a", 0.9)]
        bm25 = [("a", 5.0)]
        result = rrf.fuse(semantic, bm25)
        assert len(result) >= 1
        assert all(r.metadata.get("fusion_method") == "rrf" for r in result)


class TestRRFFuseMulti:
    def setup_method(self):
        self.rrf = RRFFusion(k=60)

    def test_fuse_multi_empty(self):
        result = self.rrf.fuse_multi([])
        assert result == []

    def test_fuse_multi_returns_results(self):
        result = self.rrf.fuse_multi([[("a", 5.0), ("b", 3.0)]])
        assert len(result) >= 1
        ids = {doc_id for doc_id, _ in result}
        assert "a" in ids

    def test_fuse_multi_combines_lists(self):
        lists = [
            [("a", 5.0), ("b", 3.0)],
            [("b", 4.0), ("c", 2.0)],
        ]
        result = self.rrf.fuse_multi(lists)
        ids = {doc_id for doc_id, _ in result}
        assert "a" in ids
        assert len(ids) >= 2

    def test_fuse_multi_returns_tuples(self):
        result = self.rrf.fuse_multi([[("x", 5.0), ("y", 3.0)]])
        for item in result:
            assert isinstance(item, tuple)
            assert len(item) == 2
