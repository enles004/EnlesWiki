import logging

from src.adapters.enles_wiki.agents.team.utils import (
    format_snippets,
    parse_json_response,
)
from src.adapters.enles_wiki.agents.team.prompts.shen_prompt import SHEN_VERIFY_PROMPT

logger = logging.getLogger(__name__)


class ShenTools:
    """Fact-checking tools used by the Shen agent for claim verification."""

    CAPABILITY_MAP = {
        "verify_claim": "verify_claim",
        "match_references": "match_references",
    }

    def __init__(self, generator):
        self._generator = generator

    async def match_references(self, draft_answer: str, snippets: list[dict]) -> dict:
        """Fast string matching of file path references in draft answer.

        Args:
            draft_answer: The draft answer text to check.
            snippets: List of snippet dicts with file_path keys.

        Returns:
            Dict with claims, verified_count, and flagged_count.
        """
        snippet_files = {s.get("file_path", "") for s in snippets}
        verified_count = 0
        flagged_count = 0
        claims = []

        for ref in snippet_files:
            if ref and ref in draft_answer:
                verified_count += 1
                claims.append(
                    {
                        "claim": f"Reference to {ref}",
                        "verdict": "verified",
                        "evidence": "File path found in snippets",
                    }
                )
            elif ref:
                flagged_count += 1

        return {
            "claims": claims,
            "verified_count": verified_count,
            "flagged_count": flagged_count,
        }

    async def verify_claim(self, draft_answer: str, snippets: list[dict]) -> dict:
        """Verify claims against code references via LLM.

        Args:
            draft_answer: The draft answer text to verify.
            snippets: List of snippet dicts with code references.

        Returns:
            Dict with claims, verified_count, flagged_count, and summary.
        """
        code_references = format_snippets(snippets)

        prompt = SHEN_VERIFY_PROMPT.format(
            draft_answer=draft_answer,
            code_references=code_references,
        )

        try:
            result = await self._generator.generate(
                query=prompt,
                name="plan",
                profile_name="wiki_doc",
            )

            if result.is_err():
                return {
                    "claims": [],
                    "verified_count": 0,
                    "flagged_count": 0,
                    "summary": "LLM generation failed",
                    "error": str(result.err_value),
                }

            raw = result.ok_value
            parsed = parse_json_response(
                raw,
                fallback={
                    "claims": [],
                    "summary": "Failed to parse verification response",
                },
            )

            raw_claims = parsed.get("claims", [])
            verified_count = sum(
                1 for c in raw_claims if c.get("verdict") == "verified"
            )
            flagged_count = sum(
                1
                for c in raw_claims
                if c.get("verdict") in ("unsupported", "incorrect")
            )

            return {
                "claims": raw_claims,
                "verified_count": verified_count,
                "flagged_count": flagged_count,
                "summary": parsed.get("summary", ""),
            }

        except Exception as e:
            logger.error("Shen verify_claim failed: %s", e)
            return {
                "claims": [],
                "verified_count": 0,
                "flagged_count": 0,
                "summary": "Verification failed",
                "error": str(e),
            }
