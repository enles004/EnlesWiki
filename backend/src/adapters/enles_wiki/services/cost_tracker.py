import logging
from collections.abc import Callable
from typing import Any

from config import LLMConfig
from src.app.enles_wiki.services.cost_tracker import (
    CostTracker as CostTrackerInterface,
)
from src.app.enles_wiki.services.usage_context import (
    get_usage_repo_id,
    get_usage_user_id,
)
from src.app.services.unit_of_work import UnitOfWork
from src.domain.sql_models import LLMUsageLog

logger = logging.getLogger(__name__)


class SQLCostTracker(CostTrackerInterface):
    def __init__(self, llm_config: LLMConfig, uow_factory: Callable[[], UnitOfWork]):
        self.llm_config = llm_config
        self.uow_factory = uow_factory

    async def track(
        self,
        purpose: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        user_id: str | None = None,
        repo_id: str | None = None,
        provider: str = "openai",
    ) -> None:
        try:
            # Deep call sites rarely know who triggered the call — fall back
            # to the attribution set at the route/task entry point.
            user_id = user_id or get_usage_user_id()
            repo_id = repo_id or get_usage_repo_id()

            total_tokens = prompt_tokens + completion_tokens
            estimated_cost = self.llm_config.estimate_cost(
                model, prompt_tokens, completion_tokens
            )
            log = LLMUsageLog(
                purpose=purpose,
                model=model,
                provider=provider,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
                estimated_cost=estimated_cost,
                user_id=user_id,
                repo_id=repo_id,
            )
            async with self.uow_factory() as uow:
                await uow.llm_usage_repository.add(log)
                await uow.commit()
        except Exception as e:
            logger.warning(f"Failed to track LLM usage: {e}")

    async def track_from_response(
        self,
        response: Any,
        purpose: str,
        user_id: str | None = None,
        repo_id: str | None = None,
        provider: str = "openai",
    ) -> None:
        try:
            usage = getattr(response, "usage_metadata", None)
            if not usage:
                return

            # LangChain AIMessage carries the model name in response_metadata,
            # not as a direct attribute.
            metadata = getattr(response, "response_metadata", None) or {}
            model = (
                metadata.get("model_name")
                or metadata.get("model")
                or getattr(response, "model", None)
                or "unknown"
            )
            if "/" in model:
                model = model.split("/")[-1]

            def _read(key_lc: str, key_oa: str) -> int:
                # LangChain usage_metadata uses input_tokens/output_tokens;
                # raw OpenAI payloads use prompt_tokens/completion_tokens.
                if isinstance(usage, dict):
                    return usage.get(key_lc) or usage.get(key_oa) or 0
                return getattr(usage, key_lc, 0) or getattr(usage, key_oa, 0) or 0

            prompt_tokens = _read("input_tokens", "prompt_tokens")
            completion_tokens = _read("output_tokens", "completion_tokens")

            await self.track(
                purpose=purpose,
                model=model,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                user_id=user_id,
                repo_id=repo_id,
                provider=provider,
            )
        except Exception as e:
            logger.warning(f"Failed to track LLM usage from response: {e}")
