import logging

from src.app.enles_wiki.generator import Generator
from src.app.enles_wiki.retriever import Retriever
from src.app.enles_wiki.services.iterative_retriever import IterativeRetriever
from src.app.services.context_window_manager import ContextItem, ContextWindowManager
from src.app.services.reranker import ReRanker
from src.domain.models import SearchResult
from src.domain.retrieval_plan import PlanQueries, RetrievalPlan
from libs.result import Result, Error
from src.adapters.enles_wiki.nlp.vietnamese import VietnameseNLP

logger = logging.getLogger(__name__)

_SUFFICIENCY_MIN_ITEMS = 3
_SUFFICIENCY_MIN_AVG_SCORE = 0.7


class StandardIterativeRetriever(IterativeRetriever):
    def __init__(
        self,
        hybrid_retriever: Retriever,
        reranker: ReRanker,
        context_manager: ContextWindowManager,
        generator: Generator,
        ragas_evaluator=None,
    ):
        self._retriever = hybrid_retriever
        self._reranker = reranker
        self._context_manager = context_manager
        self._generator = generator
        self._ragas_evaluator = ragas_evaluator
        self._vn_nlp = VietnameseNLP()

    async def retrieve(self, plan: RetrievalPlan, project_id: str) -> list[dict]:
        all_queries = list(plan.queries.keyword + plan.queries.semantic)
        accumulated: list[SearchResult] = []
        seen_ids: set[str] = set()

        for iteration in range(1, plan.retrieval.iterations + 1):
            if iteration == 1:
                queries = all_queries
            else:
                queries = await self._generate_followup(plan, accumulated, iteration)
                if not queries:
                    break

            iteration_results: list[SearchResult] = []
            for query in queries:
                result: Result[list[SearchResult], Error] = (
                    await self._retriever.retrieve(
                        query,
                        plan.retrieval.initial_top_k,
                        project_id,
                    )
                )
                if result.is_ok():
                    iteration_results.extend(result.unwrap())

            if plan.ranking.rerank and iteration_results:
                for query in queries:
                    iteration_results = await self._reranker.rerank(
                        query,
                        iteration_results,
                        top_k=plan.retrieval.final_top_k,
                    )

            for r in iteration_results:
                if r.node_id not in seen_ids:
                    accumulated.append(r)
                    seen_ids.add(r.node_id)

            if iteration < plan.retrieval.iterations:
                if await self._is_quality_sufficient(accumulated, queries):
                    logger.debug(
                        "Sufficient quality after iteration %d (%d items)",
                        iteration,
                        len(accumulated),
                    )
                    break

        fitted = self._fit_context(accumulated, plan)
        return fitted

    async def _is_quality_sufficient(
        self, results: list[SearchResult], queries: list[str]
    ) -> bool:
        if len(results) < _SUFFICIENCY_MIN_ITEMS:
            return False

        avg_score = sum(r.score for r in results) / len(results)
        if avg_score >= _SUFFICIENCY_MIN_AVG_SCORE:
            logger.debug(
                "Sufficient quality: %d items, avg_score=%.2f",
                len(results),
                avg_score,
            )
            return True

        if self._ragas_evaluator is not None:
            try:
                contexts = [r.code_text for r in results[:10]]
                primary_query = queries[0] if queries else ""
                eval_result = await self._ragas_evaluator.evaluate_retrieval_quality(
                    question=primary_query,
                    answer="",
                    contexts=contexts,
                )
                if eval_result.is_ok():
                    quality = eval_result.ok_value
                    logger.info(
                        "RAGAS retrieval check: faithfulness=%.2f relevancy=%.2f",
                        quality.faithfulness,
                        quality.answer_relevancy,
                    )
                    if quality.answer_relevancy >= 0.5:
                        return True
            except Exception as e:
                logger.warning("RAGAS retrieval check failed: %s", e)

        return False

    def _is_sufficient(self, results: list[SearchResult]) -> bool:
        if len(results) < _SUFFICIENCY_MIN_ITEMS:
            return False
        avg_score = sum(r.score for r in results) / len(results)
        return avg_score >= _SUFFICIENCY_MIN_AVG_SCORE

    async def _generate_followup(
        self,
        plan: RetrievalPlan,
        current_results: list[SearchResult],
        iteration: int,
    ) -> list[str]:
        snippets = "\n".join(
            f"- {r.file_path}:{r.start_line}-{r.end_line} (score={r.score:.2f})"
            for r in current_results[:10]
        )
        lang_note = ""
        primary_q = (
            plan.queries.semantic[0]
            if plan.queries.semantic
            else (plan.queries.keyword[0] if plan.queries.keyword else "")
        )
        if primary_q and self._vn_nlp.is_vietnamese(primary_q):
            lang_note = "\nThe original query is in Vietnamese. Generate follow-up queries in both Vietnamese (with and without diacritics) and English."
        prompt = (
            "You are a retrieval gap analyzer. Identify gaps in search results.\n\n"
            f"Original query type: {plan.query_type}\n"
            f"Mode: {plan.mode.value}\n"
            f"Current results ({len(current_results)} items):\n{snippets}\n\n"
            "Identify gaps in these results and suggest follow-up search queries. "
            "Return ONLY a JSON array of query strings, no explanation."
            f"{lang_note}"
        )
        gen_result = await self._generator.generate(
            query=prompt,
            language="json",
            context=None,
            name="followup_queries",
        )
        if gen_result.is_err():
            logger.warning("Followup generation failed: %s", gen_result.unwrap_err())
            return []

        try:
            import json

            raw = gen_result.unwrap()
            text = raw if isinstance(raw, str) else str(raw)
            parsed = json.loads(text)
            if isinstance(parsed, list):
                return [str(q) for q in parsed if isinstance(q, str)]
        except (json.JSONDecodeError, Exception) as exc:
            logger.warning("Failed to parse followup queries: %s", exc)
        return []

    def _fit_context(
        self, results: list[SearchResult], plan: RetrievalPlan
    ) -> list[dict]:
        items = [
            ContextItem(
                node_id=r.node_id,
                file_path=r.file_path,
                start_line=r.start_line,
                end_line=r.end_line,
                code_text=r.code_text,
                score=r.score,
                priority=r.score,
            )
            for r in results
        ]
        fitted, _ = self._context_manager.fit_context(items)
        return [
            {
                "node_id": item.node_id,
                "file_path": item.file_path,
                "start_line": item.start_line,
                "end_line": item.end_line,
                "code_text": item.code_text,
                "score": item.score,
            }
            for item in fitted
        ]
