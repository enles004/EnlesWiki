import json
import logging

from src.app.enles_wiki.agents.team.agent_task import AgentTask, AgentResult
from src.app.enles_wiki.agents.team.sub_agent import SubAgent
from src.adapters.enles_wiki.agents.team.utils import build_trace_step
from src.adapters.enles_wiki.agents.team.prompts.wiki_doc_writer_prompt import (
    SECTION_PROMPT_MAP,
    ADDITIONAL_SECTION_DOC_PROMPT,
    SUBSECTION_DOC_PROMPT,
)

logger = logging.getLogger(__name__)

_TRUNCATE_LIMITS = {
    "readme_content": 10000,
    "graph_data": 8000,
    "code_snippets": 8000,
    "config_files_content": 5000,
    "config_summary": 3000,
    "build_commands": 3000,
    "docker_info": 4000,
    "ci_cd_info": 4000,
    "tech_stack": 2000,
    "section_description": 2000,
}


def _truncate(value: str, limit: int) -> str:
    if len(value) > limit:
        return value[:limit] + "\n...[truncated]"
    return value


def _safe_str(value, fallback: str = "N/A") -> str:
    if value is None:
        return fallback
    if isinstance(value, (dict, list)):
        return json.dumps(value, indent=2, ensure_ascii=False)
    return str(value)


def _clean_llm_output(content: str) -> str:
    result = content.strip()
    if result.startswith("```") and result.endswith("```"):
        first_newline = result.find("\n")
        if first_newline != -1:
            result = result[first_newline + 1 : -3].strip()
    for prefix in [
        "Here is the",
        "Here's the",
        "Certainly",
        "Below is",
        "Sure",
    ]:
        if result.lower().startswith(prefix.lower()):
            idx = result.find("\n")
            if idx != -1 and idx < 200:
                result = result[idx + 1 :].strip()
    return result


class DocWriter(SubAgent):
    name = "DocWriter"
    role = "Documentation Writer"
    description = "Generates wiki documentation sections from repository analysis data"

    def __init__(self, generator):
        self._generator = generator

    async def execute(self, task: AgentTask) -> AgentResult:
        ctx = task.context
        section_slug = ctx.get("section_slug", "")
        section_title = ctx.get("section_title", "Documentation")

        readme_raw = _safe_str(ctx.get("readme_content"))
        graph_raw = _safe_str(ctx.get("graph_data"))
        snippets_raw = _safe_str(ctx.get("code_snippets"))
        tech_stack_raw = _safe_str(ctx.get("tech_stack"))
        config_summary_raw = _safe_str(ctx.get("config_summary"))
        config_files_raw = _safe_str(ctx.get("config_files_content"))
        build_commands_raw = _safe_str(ctx.get("build_commands"))
        docker_raw = _safe_str(ctx.get("docker_info"))
        cicd_raw = _safe_str(ctx.get("ci_cd_info"))
        section_desc_raw = _safe_str(ctx.get("section_description"))
        analysis_json = ctx.get("analysis_json", "")
        subsections_raw = ctx.get("section_subsections", [])

        readme_content = _truncate(readme_raw, _TRUNCATE_LIMITS["readme_content"])
        graph_data = _truncate(graph_raw, _TRUNCATE_LIMITS["graph_data"])
        code_snippets = _truncate(snippets_raw, _TRUNCATE_LIMITS["code_snippets"])
        tech_stack = _truncate(tech_stack_raw, _TRUNCATE_LIMITS["tech_stack"])
        config_summary = _truncate(
            config_summary_raw, _TRUNCATE_LIMITS["config_summary"]
        )
        config_files_content = _truncate(
            config_files_raw, _TRUNCATE_LIMITS["config_files_content"]
        )
        build_commands = _truncate(
            build_commands_raw, _TRUNCATE_LIMITS["build_commands"]
        )
        docker_info = _truncate(docker_raw, _TRUNCATE_LIMITS["docker_info"])
        ci_cd_info = _truncate(cicd_raw, _TRUNCATE_LIMITS["ci_cd_info"])
        section_description = _truncate(
            section_desc_raw, _TRUNCATE_LIMITS["section_description"]
        )
        repo_name = ctx.get("repo_name", "Unknown")

        # Subsection context: tell the DocWriter it is writing a child section,
        # not a standalone doc. Prevents identity confusion and duplicate content.
        parent_section_title = ctx.get("parent_section_title", "")
        sibling_titles: list[str] = ctx.get("sibling_subsection_titles", [])
        is_subsection = bool(parent_section_title)

        subsections_text = ""
        if subsections_raw:
            lines = [
                "## Required Subsections (write a brief 1-2 sentence summary for each, then add a link)"
            ]
            for sub in subsections_raw:
                sub_title = sub.get("title", "") if isinstance(sub, dict) else str(sub)
                sub_desc = sub.get("description", "") if isinstance(sub, dict) else ""
                sub_slug = sub.get("slug", "") if isinstance(sub, dict) else ""
                line = f"- **{sub_title}**"
                if sub_slug:
                    line += f" (slug: {sub_slug})"
                if sub_desc:
                    line += f": {sub_desc}"
                lines.append(line)
            lines.append(
                "\nFor each subsection above: write a 1-2 sentence summary, "
                "then add a link like: → [Full details in Subsection Title](#subsection-slug). "
                "Do NOT write the full content — it will be generated separately."
            )
            subsections_text = "\n".join(lines)

        # Subsections always use the focused subsection prompt, regardless of slug,
        # so they don't accidentally pick up the full parent-section template.
        if is_subsection:
            template = SUBSECTION_DOC_PROMPT
        else:
            template = SECTION_PROMPT_MAP.get(section_slug, ADDITIONAL_SECTION_DOC_PROMPT)

        siblings_note = (
            f"Sibling subsections (DO NOT repeat their content): {', '.join(sibling_titles)}"
            if sibling_titles else ""
        )

        try:
            prompt = template.format(
                repo_name=repo_name,
                readme_content=readme_content,
                graph_data=graph_data,
                code_snippets=code_snippets,
                tech_stack=tech_stack,
                config_summary=config_summary,
                config_files_content=config_files_content,
                build_commands=build_commands,
                docker_info=docker_info,
                ci_cd_info=ci_cd_info,
                section_title=section_title,
                section_description=section_description,
                subsections=subsections_text,
                analysis_json=analysis_json,
                parent_section_title=parent_section_title,
                siblings_note=siblings_note,
            )
        except KeyError:
            available = {
                "repo_name": repo_name,
                "readme_content": readme_content,
                "graph_data": graph_data,
                "code_snippets": code_snippets,
                "tech_stack": tech_stack,
                "config_summary": config_summary,
                "config_files_content": config_files_content,
                "build_commands": build_commands,
                "docker_info": docker_info,
                "ci_cd_info": ci_cd_info,
                "section_title": section_title,
                "section_description": section_description,
                "subsections": subsections_text,
                "analysis_json": analysis_json,
                "parent_section_title": parent_section_title,
                "siblings_note": siblings_note,
            }
            prompt = template.format_map(available)

        try:
            result = await self._generator.generate(
                query=prompt,
                name="plan",
                profile_name="wiki_doc",
            )

            if result.is_err():
                logger.error(
                    "DocWriter generation failed for section '%s': %s",
                    section_slug,
                    result.err_value,
                )
                return AgentResult(
                    agent_name=self.name,
                    status="failed",
                    output={
                        "content_markdown": f"# {section_title}\n\nContent generation failed.",
                    },
                    trace_step=build_trace_step(
                        agent_name=self.name,
                        action="writing",
                        label=f"Failed to write '{section_title}' section",
                        status="failed",
                        error=str(result.err_value),
                    ),
                )

            content = _clean_llm_output(result.ok_value)

            trace_step = build_trace_step(
                agent_name=self.name,
                action="writing",
                label=f"Wrote '{section_title}' section ({len(content)} chars)",
                status="completed",
                section_slug=section_slug,
            )

            return AgentResult(
                agent_name=self.name,
                status="success",
                output={"content_markdown": content},
                trace_step=trace_step,
            )

        except Exception as e:
            logger.error("DocWriter exception for section '%s': %s", section_slug, e)
            return AgentResult(
                agent_name=self.name,
                status="failed",
                output={
                    "content_markdown": f"# {section_title}\n\nContent generation failed.",
                },
                trace_step=build_trace_step(
                    agent_name=self.name,
                    action="writing",
                    label=f"Failed to write '{section_title}' section",
                    status="failed",
                    error=str(e),
                ),
            )
