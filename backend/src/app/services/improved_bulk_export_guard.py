import logging
import re
from dataclasses import dataclass
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


class ContentType(str, Enum):
    USER_QUERY = "user_query"
    CODE_CONTEXT = "code_context"
    LLM_RESPONSE = "llm_response"


SUSPICIOUS_PATTERNS = [
    (
        r"(list|show|get|dump|print)\s+(all|every|entire|whole)\s+(code|files?|functions?|classes?)",
        "bulk_request",
    ),
    (r"export\s+(all|entire|full|complete)\s+", "export_all"),
    (
        r"(download|copy)\s+(entire|whole|full)\s+(repository|codebase|project)",
        "download_all",
    ),
    (r"(give|send)\s+me\s+(all|every|entire)\s+(the\s+)?(code|source)", "give_all"),
    (r"(toàn bộ|tất cả|xuất|liệt kê hết)\s+(mã nguồn|code|file)", "bulk_vietnamese"),
]

SAFE_PATTERNS = [
    r"how\s+(does|do|to|can)",
    r"(explain|what\s+is|why|when|where)\s+",
    r"(làm\s+sao|như\s+thế\s+nào|tại\s+sao|giải\s+thích)",
    r"(difference|compare|so\s+sánh)",
    r"(example|ví\s+dụ|sample)",
    r"(call|gọi|reference|tham\s+chiếu)",
    r"(function|hàm|class|method)\s+\w+\s+(work|hoạt\s+động)",
]

SCOPE_LIMITERS = [
    r"specific\s+(function|file|class)",
    r"(this|that|the)\s+(function|file|class|method)",
    r"(một|cái|hàm|file)\s+\w+",
    r"function\s+\w+",
    r"file\s+[\w/\.]+",
]


@dataclass
class BulkCheckResult:
    is_allowed: bool
    reason: Optional[str] = None
    confidence: float = 1.0
    pattern_matched: Optional[str] = None


class ImprovedBulkExportGuard:
    def __init__(self, strict_mode: bool = False):
        self.strict_mode = strict_mode

    def check_prompt(self, prompt: str) -> BulkCheckResult:
        prompt_lower = prompt.lower().strip()

        for pattern in SAFE_PATTERNS:
            if re.search(pattern, prompt_lower, re.IGNORECASE):
                return BulkCheckResult(
                    is_allowed=True,
                    confidence=0.9,
                    pattern_matched="safe_pattern",
                )

        for pattern in SCOPE_LIMITERS:
            if re.search(pattern, prompt_lower, re.IGNORECASE):
                return BulkCheckResult(
                    is_allowed=True,
                    confidence=0.85,
                    pattern_matched="scope_limited",
                )

        for pattern, pattern_name in SUSPICIOUS_PATTERNS:
            if re.search(pattern, prompt_lower, re.IGNORECASE):
                logger.warning(f"Bulk export pattern detected: {pattern_name}")
                return BulkCheckResult(
                    is_allowed=False,
                    reason="Yêu cầu xuất mã nguồn hàng loạt bị từ chối. Hãy hỏi về từng phần cụ thể.",
                    confidence=0.95,
                    pattern_matched=pattern_name,
                )

        return BulkCheckResult(is_allowed=True, confidence=1.0)

    def check_with_context(
        self,
        prompt: str,
        retrieved_count: int,
        estimated_tokens: int,
    ) -> BulkCheckResult:
        base_check = self.check_prompt(prompt)
        if not base_check.is_allowed:
            return base_check

        if retrieved_count > 20:
            return BulkCheckResult(
                is_allowed=False,
                reason=f"Yêu cầu liên quan đến quá nhiều files ({retrieved_count}). Vui lòng hỏi cụ thể hơn.",
                confidence=0.8,
                pattern_matched="too_many_results",
            )

        if estimated_tokens > 15000:
            return BulkCheckResult(
                is_allowed=False,
                reason="Kết quả quá lớn. Vui lòng hỏi về phần nhỏ hơn của codebase.",
                confidence=0.85,
                pattern_matched="too_many_tokens",
            )

        return base_check
