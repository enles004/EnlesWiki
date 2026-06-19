import json
import logging

from src.app.enles_wiki.services.retrieval_planner import RetrievalPlanner
from src.app.enles_wiki.generator import Generator
from src.domain.retrieval_plan import QueryMode, RetrievalPlan
from src.app.enles_wiki.agents.orchestrator_state import IntentType
from libs.result import Result, Return, Error
from src.adapters.enles_wiki.nlp.vietnamese import VietnameseNLP

logger = logging.getLogger(__name__)


class LLMRetrievalPlanner(RetrievalPlanner):
    def __init__(
        self,
        generator: Generator,
        fast_prompt: str,
        thinking_prompt: str,
    ):
        self._generator = generator
        self._fast_prompt = fast_prompt
        self._thinking_prompt = thinking_prompt
        self._vn_nlp = VietnameseNLP()

    async def plan(
        self, query: str, mode: QueryMode, intent: IntentType
    ) -> Result[RetrievalPlan, Error]:
        prompt_template = (
            self._thinking_prompt if mode == QueryMode.THINKING else self._fast_prompt
        )
        intent_str = intent.value if isinstance(intent, IntentType) else str(intent)
        normalized_query = (
            self._vn_nlp.normalize(query)
            if self._vn_nlp.is_vietnamese(query)
            else query
        )
        prompt_text = prompt_template.format(query=normalized_query, intent=intent_str)

        result = await self._generator.generate(
            query=prompt_text, name="plan", profile_name="planner"
        )

        if result.is_err():
            logger.warning(f"Planner failed: {result.err_value}, using default plan")
            return Return.ok(self._default_plan(mode))

        try:
            content = result.ok_value.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]

            plan_data = json.loads(content.strip())
            plan = RetrievalPlan.model_validate(plan_data)
            return Return.ok(plan)
        except Exception as e:
            logger.warning(f"Plan parse failed: {e}, using default plan")
            return Return.ok(self._default_plan(mode))

    def _default_plan(self, mode: QueryMode) -> RetrievalPlan:
        if mode == QueryMode.THINKING:
            return RetrievalPlan(mode=QueryMode.THINKING, query_type="complex")
        return RetrievalPlan(mode=QueryMode.FAST, query_type="simple_semantic")
