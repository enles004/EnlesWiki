import json
import logging
import time

logger = logging.getLogger(__name__)


def build_trace_step(
    agent_name: str,
    action: str,
    label: str,
    status: str,
    **meta,
) -> dict:
    return {
        "step": f"{agent_name.lower()}_{action}",
        "label": label,
        "status": status,
        "meta": {"agent": agent_name, **meta},
        "timestamp": time.time(),
    }


async def emit_progress(
    task,
    message: str,
    **details,
) -> None:
    """Emit an intermediate progress event if progress_callback is available."""
    if task.progress_callback is None:
        return
    await task.progress_callback(
        {
            "type": "progress",
            "step": f"{task.agent_name.lower()}_progress",
            "message": message,
            "timestamp": time.time(),
            **details,
        }
    )


def format_snippets(snippets: list[dict]) -> str:
    if not snippets:
        return "No code snippets provided."

    parts = []
    for snippet in snippets:
        file_path = snippet.get("file_path", "unknown")
        line_range = snippet.get("line_range", "N/A")
        code_text = snippet.get("code_text", "")
        parts.append(
            f"### File: {file_path} (Lines: {line_range})\n```\n{code_text}\n```"
        )

    return "\n\n".join(parts)


def parse_json_response(raw: str, fallback: dict | None = None) -> dict:
    if fallback is None:
        fallback = {}

    content = raw.strip()

    if content.startswith("```json"):
        content = content[7:]
    if content.startswith("```"):
        content = content[3:]
    if content.endswith("```"):
        content = content[:-3]

    try:
        return json.loads(content.strip())
    except json.JSONDecodeError:
        logger.warning("Failed to parse JSON response, returning fallback")
        return fallback
