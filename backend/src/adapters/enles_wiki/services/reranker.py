import logging
import asyncio
from abc import ABC
from dataclasses import dataclass
from typing import Optional

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate

from libs.result import Result, Return, Error
from src.domain.models import SearchResult
from src.app.services.reranker import ReRanker, RankedResult

logger = logging.getLogger(__name__)


RERANK_PROMPT = """You are a relevance scoring engine. Score how well a code snippet answers a query.

Score the relevance of this code snippet to the user's query.

Query: {query}

Code snippet from {file_path}:
```
{code}
```

Instructions:
- Score from 0 to 10 (10 = highly relevant, 0 = not relevant)
- Consider: Does the code directly answer the query? Is it the main implementation or just a reference?
- Only return a single number (0-10), nothing else.

Score:"""


class CrossEncoderReRanker(ReRanker):
    def __init__(self, model: str = "gemini-2.0-flash", api_key: Optional[str] = None):
        self.llm = ChatGoogleGenerativeAI(
            model=model,
            temperature=0.0,
            google_api_key=api_key,
        )
        self.prompt = ChatPromptTemplate.from_messages([("user", RERANK_PROMPT)])

    async def rerank(
        self,
        query: str,
        candidates: list[SearchResult],
        top_k: int = 5,
    ) -> list[SearchResult]:
        if len(candidates) <= top_k:
            return candidates

        logger.info(f"ReRanking {len(candidates)} candidates to top {top_k} in parallel")

        async def _score_candidate(candidate: SearchResult) -> RankedResult:
            try:
                score = await self._score_relevance(query, candidate)
                return RankedResult(
                    result=candidate,
                    original_score=candidate.score,
                    rerank_score=score,
                    final_score=self._combine_scores(candidate.score, score),
                )
            except Exception as e:
                logger.warning(f"Failed to rerank candidate {candidate.node_id}: {e}")
                return RankedResult(
                    result=candidate,
                    original_score=candidate.score,
                    rerank_score=candidate.score * 10,
                    final_score=candidate.score,
                )

        tasks = [_score_candidate(c) for c in candidates]
        ranked_results = await asyncio.gather(*tasks)

        # Sort the results by final score descending
        ranked_results = list(ranked_results)
        ranked_results.sort(key=lambda x: x.final_score, reverse=True)

        top_results = [r.result for r in ranked_results[:top_k]]
        logger.info(
            f"ReRanking complete. Top result score: {ranked_results[0].final_score:.2f}"
        )
        return top_results

    async def _score_relevance(self, query: str, candidate: SearchResult) -> float:
        code_snippet = candidate.code_text[:1500]

        chain = self.prompt | self.llm
        response = await chain.ainvoke(
            {
                "query": query,
                "file_path": candidate.file_path,
                "code": code_snippet,
            }
        )

        try:
            score = float(response.content.strip())
            return min(max(score, 0), 10)
        except ValueError:
            logger.warning(f"Invalid score response: {response.content}")
            return 5.0

    @staticmethod
    def _combine_scores(original: float, rerank: float, weight: float = 0.6) -> float:
        normalized_original = original * 10
        return weight * rerank + (1 - weight) * normalized_original


class SimpleReRanker(ReRanker):
    async def rerank(
        self,
        query: str,
        candidates: list[SearchResult],
        top_k: int = 5,
    ) -> list[SearchResult]:
        query_terms = set(query.lower().split())

        def keyword_boost(result: SearchResult) -> float:
            code_lower = result.code_text.lower()
            matches = sum(1 for term in query_terms if term in code_lower)
            boost = matches / len(query_terms) if query_terms else 0
            return result.score + (boost * 0.3)

        sorted_candidates = sorted(candidates, key=keyword_boost, reverse=True)
        return sorted_candidates[:top_k]
