from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class ContextItem:
    node_id: str
    file_path: str
    start_line: int
    end_line: int
    code_text: str
    score: float
    priority: float = 1.0
    token_count: Optional[int] = None

    def __post_init__(self):
        if self.token_count is None:
            self.token_count = self._estimate_tokens(self.code_text)

    @staticmethod
    def _estimate_tokens(text: str) -> int:
        try:
            import tiktoken

            enc = tiktoken.get_encoding("cl100k_base")
            return len(enc.encode(text))
        except:
            return len(text) // 4


@dataclass
class ContextWindowConfig:
    max_tokens: int = 8000
    reserved_for_prompt: int = 1000
    reserved_for_answer: int = 2000
    max_items: int = 10
    truncate_long_items: bool = True
    max_item_tokens: int = 1500


class ContextWindowManager(ABC):
    @abstractmethod
    def fit_context(
        self,
        items: list[ContextItem],
        priorities: Optional[list[float]] = None,
    ) -> tuple[list[ContextItem], bool]:
        """Fit items into the context window, truncating if necessary."""
        pass

    @abstractmethod
    def estimate_total_tokens(self, items: list[ContextItem]) -> int:
        """Estimate total tokens for a list of items."""
        pass
