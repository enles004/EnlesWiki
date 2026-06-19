import logging
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)

_DEFAULT_BUDGETS = {
    "readme_content": 10000,
    "graph_data": 8000,
    "code_snippets": 8000,
    "tech_stack": 2000,
    "config_summary": 3000,
    "config_files_content": 5000,
    "build_commands": 3000,
    "docker_info": 4000,
    "ci_cd_info": 4000,
    "section_description": 2000,
}


class SectionType(Enum):
    OVERVIEW = "overview"
    GETTING_STARTED = "getting-started"
    ARCHITECTURE = "system-architecture"
    API_REFERENCE = "api-reference"
    DEPLOYMENT = "build-deployment"
    CUSTOM = "custom"


_SECTION_CONTEXT_MAP = {
    SectionType.OVERVIEW: {
        "include": [
            "readme_content",
            "graph_data",
            "tech_stack",
            "config_summary",
            "code_snippets",
        ],
        "skip": ["docker_info", "ci_cd_info", "config_files_content", "build_commands"],
    },
    SectionType.GETTING_STARTED: {
        "include": [
            "readme_content",
            "config_files_content",
            "build_commands",
            "docker_info",
            "ci_cd_info",
            "tech_stack",
            "code_snippets",
        ],
        "skip": ["graph_data"],
    },
    SectionType.ARCHITECTURE: {
        "include": [
            "readme_content",
            "graph_data",
            "code_snippets",
            "tech_stack",
            "config_summary",
        ],
        "skip": ["docker_info", "ci_cd_info", "config_files_content", "build_commands"],
    },
    SectionType.API_REFERENCE: {
        "include": [
            "readme_content",
            "code_snippets",
            "graph_data",
            "config_files_content",
        ],
        "skip": ["docker_info", "ci_cd_info", "build_commands", "config_summary"],
    },
    SectionType.DEPLOYMENT: {
        "include": [
            "docker_info",
            "ci_cd_info",
            "build_commands",
            "config_files_content",
            "readme_content",
            "tech_stack",
        ],
        "skip": ["graph_data", "code_snippets"],
    },
    SectionType.CUSTOM: {
        "include": None,
        "skip": [],
    },
}


def _truncate(value: str, limit: int) -> str:
    if len(value) > limit:
        return value[:limit] + "\n...[truncated]"
    return value


class ContextFilter:
    def __init__(self, max_total_chars: Optional[int] = None):
        self._max_total_chars = max_total_chars

    def filter(self, section_type: SectionType, context: dict) -> dict:
        config = _SECTION_CONTEXT_MAP.get(
            section_type, _SECTION_CONTEXT_MAP[SectionType.CUSTOM]
        )

        if config["include"] is None:
            result = {
                k: _truncate(str(v), _DEFAULT_BUDGETS.get(k, 5000))
                for k, v in context.items()
            }
        else:
            result = {}
            for key in config["include"]:
                raw = context.get(key, "")
                budget = _DEFAULT_BUDGETS.get(key, 5000)
                result[key] = _truncate(str(raw) if raw else "", budget)
            for key in config["skip"]:
                result[key] = ""

        if self._max_total_chars:
            result = self._enforce_total_budget(result)

        return result

    def _enforce_total_budget(self, context: dict) -> dict:
        total = sum(len(v) for v in context.values())
        if total <= self._max_total_chars:
            return context

        sorted_keys = sorted(context.keys(), key=lambda k: len(context[k]))
        for key in sorted_keys:
            if total <= self._max_total_chars:
                break
            removed = len(context[key])
            context[key] = context[key][
                : max(0, len(context[key]) - (total - self._max_total_chars))
            ]
            total -= removed - len(context[key])

        return context
