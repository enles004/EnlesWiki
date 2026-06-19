import logging
from typing import Optional

from src.app.services.context_window_manager import (
    ContextWindowManager,
    ContextWindowConfig,
    ContextItem,
)

logger = logging.getLogger(__name__)


class DefaultContextWindowManager(ContextWindowManager):
    def __init__(self, config: ContextWindowConfig = None):
        self.config = config or ContextWindowConfig()
        self._available_tokens = (
            self.config.max_tokens
            - self.config.reserved_for_prompt
            - self.config.reserved_for_answer
        )

    def fit_context(
        self,
        items: list[ContextItem],
        priorities: Optional[list[float]] = None,
    ) -> tuple[list[ContextItem], bool]:
        if not items:
            return [], False

        if priorities:
            for item, priority in zip(items, priorities):
                item.priority = priority

        sorted_items = sorted(items, key=lambda x: (x.priority, x.score), reverse=True)

        fitted_items = []
        total_tokens = 0
        was_truncated = False

        for item in sorted_items:
            if len(fitted_items) >= self.config.max_items:
                break

            item_tokens = item.token_count

            if (
                self.config.truncate_long_items
                and item_tokens > self.config.max_item_tokens
            ):
                item = self._truncate_item(item)
                item_tokens = item.token_count
                was_truncated = True

            if total_tokens + item_tokens <= self._available_tokens:
                fitted_items.append(item)
                total_tokens += item_tokens
            else:
                remaining_tokens = self._available_tokens - total_tokens
                if remaining_tokens > 200:
                    truncated = self._truncate_to_fit(item, remaining_tokens)
                    if truncated:
                        fitted_items.append(truncated)
                        was_truncated = True
                break

        logger.info(
            f"[ContextWindowManager] Fitted {len(fitted_items)}/{len(items)} items, "
            f"total tokens: {total_tokens}/{self._available_tokens}"
        )

        return fitted_items, was_truncated

    def _truncate_item(self, item: ContextItem) -> ContextItem:
        target_tokens = self.config.max_item_tokens
        lines = item.code_text.split("\n")

        head_lines = int(len(lines) * 0.4)
        tail_lines = int(len(lines) * 0.4)

        if head_lines + tail_lines >= len(lines):
            truncated_text = item.code_text
        else:
            head = "\n".join(lines[:head_lines])
            tail = "\n".join(lines[-tail_lines:])
            truncated_text = f"{head}\n\n... [truncated {len(lines) - head_lines - tail_lines} lines] ...\n\n{tail}"

        return ContextItem(
            node_id=item.node_id,
            file_path=item.file_path,
            start_line=item.start_line,
            end_line=item.end_line,
            code_text=truncated_text,
            score=item.score,
            priority=item.priority,
        )

    def _truncate_to_fit(
        self, item: ContextItem, available_tokens: int
    ) -> Optional[ContextItem]:
        if available_tokens < 100:
            return None

        target_chars = available_tokens * 4
        truncated_text = item.code_text[:target_chars]

        last_newline = truncated_text.rfind("\n")
        if last_newline > target_chars * 0.5:
            truncated_text = truncated_text[:last_newline]

        truncated_text += "\n... [truncated]"

        return ContextItem(
            node_id=item.node_id,
            file_path=item.file_path,
            start_line=item.start_line,
            end_line=item.end_line,
            code_text=truncated_text,
            score=item.score,
            priority=item.priority,
        )

    def estimate_total_tokens(self, items: list[ContextItem]) -> int:
        return sum(item.token_count or 0 for item in items)
