import logging
from typing import Optional

try:
    from rank_bm25 import BM25Okapi

    RANK_BM25_AVAILABLE = True
except ImportError:
    RANK_BM25_AVAILABLE = False
    BM25Okapi = None
    logging.warning("rank-bm25 not available, using fallback BM25")

import re

from src.adapters.enles_wiki.nlp.vietnamese import VietnameseNLP

logger = logging.getLogger(__name__)


class BM25Indexer:
    """BM25 keyword search using rank-bm25 library"""

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self._k1 = k1
        self._b = b
        self._bm25 = None
        self._doc_ids = []
        self._num_docs = 0
        self._indexed = False
        self._doc_token_freqs = []  # For fallback
        self._vn_nlp = VietnameseNLP()

        if not RANK_BM25_AVAILABLE:
            logger.warning("BM25Indexer: using fallback implementation")

    def index(self, documents: list[dict]) -> int:
        """Build BM25 index from code chunks"""
        if not documents:
            return 0

        self._doc_ids = [doc.get("id", f"doc_{i}") for i, doc in enumerate(documents)]

        if RANK_BM25_AVAILABLE and BM25Okapi:
            tokenized_corpus = []
            for doc in documents:
                content = doc.get("content", "")
                name = doc.get("name", "")
                file_path = doc.get("file_path", "")
                combined = f"{name} {content} {file_path}"
                tokens = self._tokenize(combined)
                tokenized_corpus.append(tokens)
            self._bm25 = BM25Okapi(tokenized_corpus)
        else:
            self._doc_token_freqs = []
            for doc in documents:
                content = doc.get("content", "")
                name = doc.get("name", "")
                file_path = doc.get("file_path", "")
                combined = f"{name} {content} {file_path}"
                tokens = self._tokenize(combined)
                self._doc_token_freqs.append(tokens)

        self._num_docs = len(documents)
        self._indexed = True
        logger.info(f"BM25 indexed {self._num_docs} documents")
        return self._num_docs

    def _tokenize(self, text: str) -> list[str]:
        exact_tokens = []
        exact_tokens.extend(re.findall(r'\b[a-zA-Z0-9_]+\.[a-zA-Z0-9]+\b', text))
        exact_tokens.extend(re.findall(r'\b[a-z]+(?:_[a-z0-9]+)+\b', text.lower()))

        text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
        text = text.lower()
        text = re.sub(r"[^\w\s]", " ", text)
        text = re.sub(r"_", " ", text)

        if self._vn_nlp.is_vietnamese(text):
            segmented = self._vn_nlp.segment(text)
            tokens = []
            for t in segmented:
                tokens.extend(t.split("_"))
        else:
            tokens = text.split()

        stripped = [self._vn_nlp.strip_diacritics(t).lower() for t in tokens]
        all_tokens = list(dict.fromkeys(tokens + stripped))

        base_tokens = [t for t in all_tokens if len(t) >= 2]
        return list(dict.fromkeys(base_tokens + exact_tokens))

    def search(
        self,
        query: str,
        top_k: int = 10,
        boost_names: list[str] = None,
    ) -> list[tuple[str, float]]:
        """Search with BM25 scoring"""
        if not self._indexed:
            return []

        query_tokens = self._tokenize(query)

        if boost_names:
            query_tokens.extend(boost_names)

        if RANK_BM25_AVAILABLE and self._bm25:
            scores = self._bm25.get_scores(query_tokens)
            doc_scores = [
                (self._doc_ids[i], scores[i])
                for i in range(len(scores))
                if scores[i] > 0
            ]
        else:
            doc_scores = self._search_fallback(query_tokens)

        doc_scores.sort(key=lambda x: x[1], reverse=True)
        return doc_scores[:top_k]

    def _search_fallback(self, query_tokens: list[str]) -> list[tuple[str, float]]:
        """Simple fallback BM25 implementation"""
        doc_scores = []

        for i, doc_tokens in enumerate(self._doc_token_freqs):
            score = 0.0
            for term in query_tokens:
                if term in doc_tokens:
                    tf = doc_tokens.count(term)
                    score += tf * (self._k1 + 1) / (tf + self._k1)

            if score > 0:
                doc_scores.append((self._doc_ids[i], score))

        return doc_scores

    def clear(self):
        """Clear the index"""
        self._bm25 = None
        self._doc_ids.clear()
        self._doc_token_freqs.clear()
        self._num_docs = 0
        self._indexed = False

    def get_stats(self) -> dict:
        """Get index statistics"""
        return {
            "num_documents": self._num_docs,
            "indexed": self._indexed,
        }


def create_bm25_indexer() -> BM25Indexer:
    """Factory function"""
    return BM25Indexer()
