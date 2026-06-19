from abc import ABC, abstractmethod
from typing import Any


class CostTracker(ABC):
    @abstractmethod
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
        pass

    @abstractmethod
    async def track_from_response(
        self,
        response: Any,
        purpose: str,
        user_id: str | None = None,
        repo_id: str | None = None,
        provider: str = "openai",
    ) -> None:
        """Extract usage metadata from a LangChain LLM response and log it."""
        pass
