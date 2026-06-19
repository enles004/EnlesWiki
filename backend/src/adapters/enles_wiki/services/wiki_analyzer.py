import json
import logging
import re
from typing import Optional

from src.adapters.enles_wiki.agents.team.prompts.wiki_doc_analyzer_prompt import (
    ANALYSIS_PROMPT_MAP,
    OVERVIEW_ANALYSIS_PROMPT,
)

logger = logging.getLogger(__name__)


class WikiAnalyzer:
    """Pass 1 of the wiki generation pipeline: structured analysis."""

    def __init__(self, generator):
        self._generator = generator

    @staticmethod
    def _repair_json(raw: str) -> str:
        """Best-effort cleanup of common LLM JSON malformations.

        Only safe transforms are applied. Crucially it does NOT blindly convert
        single quotes to double quotes — that breaks apostrophes inside string
        values (e.g. "user's activity") and was a frequent cause of parse
        failures. Already-valid JSON is returned untouched.
        """
        s = raw.strip()

        # Strip markdown code fences.
        if s.startswith("```"):
            s = s[3:]
            if s[:4].lower() == "json":
                s = s[4:]
        if s.endswith("```"):
            s = s.rsplit("```", 1)[0]
        s = s.strip()

        # Drop any prose around the JSON: keep from the first {/[ to the last }/].
        starts = [i for i in (s.find("{"), s.find("[")) if i != -1]
        if starts:
            s = s[min(starts):]
        end = max(s.rfind("}"), s.rfind("]"))
        if end != -1:
            s = s[: end + 1]
        s = s.strip()

        # If it already parses, never risk mangling it.
        try:
            json.loads(s)
            return s
        except json.JSONDecodeError:
            pass

        # Safe repairs only: strip trailing commas, quote bare keys.
        s = re.sub(r",\s*([}\]])", r"\1", s)
        s = re.sub(r'(?<!")(\b[a-zA-Z_]\w*\b)(?=\s*:)(?!\s*")', r'"\1"', s)
        return s

    async def analyze(self, section_slug: str, repo_name: str, context: dict) -> str:
        template = ANALYSIS_PROMPT_MAP.get(section_slug, OVERVIEW_ANALYSIS_PROMPT)

        try:
            keys = self._extract_template_keys(template) - {"repo_name"}
            prompt = template.format(
                repo_name=repo_name,
                **{k: context.get(k, "") for k in keys},
            )
        except KeyError:
            prompt = template.format(
                repo_name=repo_name,
                readme_content=context.get("readme_content", ""),
                graph_data=context.get("graph_data", ""),
                code_snippets=context.get("code_snippets", ""),
                tech_stack=context.get("tech_stack", ""),
                config_summary=context.get("config_summary", ""),
                config_files_content=context.get("config_files_content", ""),
                build_commands=context.get("build_commands", ""),
                docker_info=context.get("docker_info", ""),
                ci_cd_info=context.get("ci_cd_info", ""),
            )

        try:
            result = await self._generator.generate(
                query=prompt,
                name="analyze",
                profile_name="wiki_doc",
            )

            if result.is_err():
                logger.warning(
                    "Wiki analysis failed for '%s': %s", section_slug, result.err_value
                )
                return ""

            content = result.ok_value.strip()
            content = self._repair_json(content)

            json.loads(content)
            return content

        except json.JSONDecodeError as e:
            logger.warning(
                "Wiki analysis JSON parse failed for '%s': %s", section_slug, e
            )
            return ""
        except Exception as e:
            logger.error("Wiki analyzer exception for '%s': %s", section_slug, e)
            return ""

    @staticmethod
    def _extract_template_keys(template: str) -> set:
        return set(re.findall(r"\{(\w+)\}", template))
