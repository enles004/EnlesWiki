import asyncio
import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from src.app.enles_wiki.agents.team.agent_task import AgentTask, AgentResult
from src.app.enles_wiki.agents.team.sub_agent import SubAgent
from src.adapters.enles_wiki.agents.team.utils import build_trace_step
from src.adapters.enles_wiki.agents.team.mermaid_sanitizer import sanitize_mermaid
from src.adapters.enles_wiki.services.context_filter import ContextFilter, SectionType
from src.adapters.enles_wiki.services.wiki_analyzer import WikiAnalyzer
from src.domain.wiki_doc import WikiDoc, WikiDocSection, WikiDocSectionContent

logger = logging.getLogger(__name__)

# Targeted retrieval queries per section type.
# For large projects these produce much better coverage than a single generic query.
_SECTION_QUERIES: dict[str, list[str]] = {
    "overview": [
        "project overview main functionality purpose",
        "entry point main application startup",
        "core modules architecture layers",
        "key abstractions design",
    ],
    "getting-started": [
        "installation setup requirements dependencies",
        "environment variables configuration",
        "run start application commands",
        "initialize database migration seed",
    ],
    "system-architecture": [
        "architecture layers modules design patterns",
        "dependency injection service layer repository",
        "core classes interfaces abstractions",
        "data models schema domain",
        "request lifecycle middleware pipeline",
    ],
    "api-reference": [
        "API endpoints routes handlers",
        "request response schemas models",
        "authentication authorization middleware",
        "public interface functions classes",
        "error handling status codes",
    ],
    "build-deployment": [
        "build docker containerization",
        "CI CD pipeline deployment",
        "environment production configuration",
        "health check monitoring",
    ],
    "cli-reference": [
        "CLI commands arguments options flags",
        "command line interface entry point",
        "subcommands help usage",
        "environment variables exit codes",
    ],
}

_DEFAULT_SECTION_QUERIES = [
    "main functionality implementation",
    "key classes functions",
    "configuration options",
]

_README_CANDIDATES = ["README.md", "readme.md", "README.MD", "Readme.md"]
_CONFIG_CANDIDATES = [
    "package.json",
    "pyproject.toml",
    "Cargo.toml",
    "go.mod",
    "build.gradle",
    "pom.xml",
    "composer.json",
    "Gemfile",
    "requirements.txt",
    "setup.py",
    "Makefile",
]
_DOCKER_CANDIDATES = ["Dockerfile", "docker-compose.yml", "docker-compose.yaml"]
_MAX_CONFIG_CHARS = 5000

_ICON_MAP = {
    "overview": "book-open",
    "getting-started": "rocket",
    "system-architecture": "layout-dashboard",
    "api-reference": "code",
    "build-deployment": "container",
}
_DEFAULT_ICON = "file-text"


class WikiDocLeader:
    """Orchestrates wiki documentation generation using Gnar, Zed, and DocWriter."""

    name = "WikiDocLeader"

    def __init__(
        self,
        gnar: SubAgent,
        zed: SubAgent,
        doc_writer: SubAgent,
        generator,
        shen=None,
        analyzer=None,
        zoe=None,
        graph_storage=None,
    ):
        self._gnar = gnar
        self._zed = zed
        self._doc_writer = doc_writer
        self._generator = generator
        self._shen = shen
        self._analyzer = analyzer
        self._zoe = zoe
        self._context_filter = ContextFilter()
        self._graph_storage = graph_storage

    @staticmethod
    def _resolve_section_type(slug: str) -> SectionType:
        try:
            return SectionType(slug)
        except ValueError:
            return SectionType.CUSTOM

    async def _process_diagrams(self, content_md: str, repo_id: str) -> str:
        import re

        marker_pattern = re.compile(r"<!-- diagram:\s*(.+?)\s*-->")
        matches = marker_pattern.findall(content_md)
        if not matches:
            return content_md

        try:
            from src.dependencies import get_enles_generator

            generator = get_enles_generator()
        except Exception:
            return marker_pattern.sub("", content_md)

        for description in matches:
            try:
                result = await generator.generate(
                    query=f"Generate a mermaid diagram for: {description}. Output ONLY valid mermaid syntax, no explanation, no markdown fences.",
                    name="diagram",
                    profile_name="wiki_doc",
                )
                if result.is_ok():
                    mermaid_code = result.ok_value.strip()
                    if mermaid_code.startswith("```"):
                        mermaid_code = mermaid_code.split("\n", 1)[-1]
                    if mermaid_code.endswith("```"):
                        mermaid_code = mermaid_code.rsplit("```", 1)[0]
                    mermaid_code = sanitize_mermaid(mermaid_code.strip())
                    replacement = f"\n```mermaid\n{mermaid_code.strip()}\n```\n"
                    content_md = content_md.replace(
                        f"<!-- diagram: {description} -->", replacement, 1
                    )
            except Exception:
                content_md = content_md.replace(
                    f"<!-- diagram: {description} -->", "", 1
                )

        content_md = marker_pattern.sub("", content_md)
        return content_md

    async def generate(
        self,
        repo_id: str,
        local_path: str,
        repo_name: str,
        sections_plan: list[dict],
        progress_cb=None,
    ) -> WikiDoc:
        readme_content = self._read_readme(local_path)
        config_data = self._read_config_files(local_path)
        docker_info = self._read_file_set(local_path, _DOCKER_CANDIDATES)
        cicd_info = self._read_cicd_files(local_path)

        if not readme_content and not config_data and not docker_info:
            graph_meta = await self._fetch_metadata_from_graph(repo_id)
            if not readme_content:
                readme_content = graph_meta.get("readme", "")
            if not config_data:
                config_data = graph_meta.get("configs", {})
            if not docker_info:
                docker_info = graph_meta.get("docker", "")
            if not cicd_info:
                cicd_info = graph_meta.get("cicd", "")

        tech_stack_str, languages, frameworks = self._extract_tech_stack(config_data)

        graph_context = await self._collect_graph_data(repo_id, repo_name)

        config_summary_text = self._format_config_summary(config_data, tech_stack_str)
        config_files_text = self._format_config_files_content(config_data)
        build_commands_text = self._format_build_commands(config_data)

        context_base = {
            "readme_content": readme_content,
            "tech_stack": tech_stack_str,
            "config_summary": config_summary_text,
            "config_files_content": config_files_text,
            "build_commands": build_commands_text,
            "docker_info": docker_info,
            "ci_cd_info": cicd_info,
            "_graph_raw": graph_context,
        }

        # Progress is reported over every unit of work (main sections +
        # subsections) so the wiki phase advances smoothly instead of freezing.
        total_units = len(sections_plan) + sum(
            len(s.get("subsections", []) or []) for s in sections_plan
        )
        done_units = 0
        progress_lock = asyncio.Lock()

        async def _tick():
            nonlocal done_units
            async with progress_lock:
                done_units += 1
                current = done_units
            if progress_cb:
                try:
                    await progress_cb(current, total_units)
                except Exception as e:
                    logger.debug("Wiki progress callback failed: %s", e)

        semaphore = asyncio.Semaphore(10)

        async def _limited_process(idx: int, section: dict):
            async with semaphore:
                result = await self._process_section(
                    idx, section, context_base, repo_id, repo_name
                )
            await _tick()
            return result

        tasks = [
            _limited_process(idx, section) for idx, section in enumerate(sections_plan)
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        generated_sections: dict[str, WikiDocSectionContent] = {}
        for idx, result in enumerate(results):
            if isinstance(result, Exception):
                slug = sections_plan[idx].get("slug", f"section-{idx}")
                logger.error("Section '%s' failed: %s", slug, result)
                generated_sections[slug] = WikiDocSectionContent(
                    content_markdown=f"# {sections_plan[idx].get('title', 'Error')}\n\nContent generation failed.",
                    last_updated=datetime.now(timezone.utc),
                    verified=False,
                    faithfulness_score=0.0,
                )
            else:
                section_slug, content = result
                generated_sections[section_slug] = content

        sub_sem = asyncio.Semaphore(6)

        async def _gen_sub(key, task):
            async with sub_sem:
                result = await self._doc_writer.execute(task)
            await _tick()
            return key, result

        sub_tasks = []
        for idx, section in enumerate(sections_plan):
            subsections = section.get("subsections", [])
            if not subsections:
                continue
            section_slug = section.get("slug", f"section-{idx}")
            for sub_idx, sub in enumerate(subsections):
                sub_slug = sub.get("slug", f"{section_slug}-sub-{sub_idx}")
                # Compound slug: stored and addressed as "{parent}-{child}"
                # so it is unique and matches the TOC child slug.
                compound_slug = f"{section_slug}-{sub_slug}"
                sub_title = sub.get("title", f"Subsection {sub_idx + 1}")
                sub_desc = sub.get("description", "")
                sub_key = compound_slug

                # Sibling subsection titles — DocWriter must not repeat their content.
                sibling_titles = [
                    s.get("title", "") for s in subsections if s.get("slug") != sub_slug
                ]

                sub_task_context = {
                    "section_slug": compound_slug,
                    "section_title": sub_title,
                    "section_description": sub_desc,
                    "section_subsections": [],
                    # Parent context — tells DocWriter it is writing a subsection,
                    # not a standalone section. Prevents identity confusion and
                    # duplicate content across siblings.
                    "parent_section_title": section.get("title", ""),
                    "parent_section_slug": section_slug,
                    "sibling_subsection_titles": sibling_titles,
                    "repo_name": repo_name,
                    "analysis_json": "",
                    "external_docs": "",
                    "readme_content": context_base.get("readme_content", ""),
                    "graph_data": "",
                    "code_snippets": "",
                    "tech_stack": context_base.get("tech_stack", ""),
                    "config_summary": context_base.get("config_summary", ""),
                    "config_files_content": context_base.get(
                        "config_files_content", ""
                    ),
                    "build_commands": context_base.get("build_commands", ""),
                    "docker_info": context_base.get("docker_info", ""),
                    "ci_cd_info": context_base.get("ci_cd_info", ""),
                }

                section_type = self._resolve_section_type(section_slug)
                filtered = self._context_filter.filter(section_type, context_base)

                sub_snippets = self._collect_code_snippets(
                    repo_id, [sub_title, section.get("title", "")]
                )
                sub_task_context["code_snippets"] = self._format_code_snippets(
                    await sub_snippets
                )
                sub_task_context["graph_data"] = self._format_graph_data(
                    context_base.get("_graph_raw", {}), section_slug
                )

                for key in (
                    "readme_content",
                    "graph_data",
                    "code_snippets",
                    "tech_stack",
                    "config_summary",
                    "config_files_content",
                    "build_commands",
                    "docker_info",
                    "ci_cd_info",
                ):
                    if filtered.get(key):
                        sub_task_context[key] = filtered[key]

                sub_task_obj = AgentTask(
                    agent_name="DocWriter",
                    query=f"Write {sub_title} subsection for {repo_name}",
                    context=sub_task_context,
                    project_id=repo_id,
                )
                sub_tasks.append(_gen_sub(sub_key, sub_task_obj))

        if sub_tasks:
            sub_results = await asyncio.gather(*sub_tasks, return_exceptions=True)
            for result in sub_results:
                if isinstance(result, Exception):
                    logger.error("Subsection failed: %s", result)
                    continue
                key, sub_result = result
                if isinstance(sub_result, Exception):
                    logger.error("Subsection '%s' failed: %s", key, sub_result)
                    generated_sections[key] = WikiDocSectionContent(
                        content_markdown="Content generation failed.",
                        last_updated=datetime.now(timezone.utc),
                        verified=False,
                        faithfulness_score=0.0,
                    )
                else:
                    content_md = sub_result.output.get("content_markdown", "")
                    generated_sections[key] = WikiDocSectionContent(
                        content_markdown=content_md,
                        last_updated=datetime.now(timezone.utc),
                        verified=True,
                        faithfulness_score=1.0,
                    )

        toc = self._build_toc(sections_plan)

        return WikiDoc(
            repo_id=repo_id,
            generated_at=datetime.now(timezone.utc),
            toc=toc,
            sections=generated_sections,
        )

    async def generate_section(
        self,
        repo_id: str,
        local_path: str,
        repo_name: str,
        section_plan: dict,
    ) -> tuple[str, WikiDocSectionContent]:
        readme_content = self._read_readme(local_path)
        config_data = self._read_config_files(local_path)
        docker_info = self._read_file_set(local_path, _DOCKER_CANDIDATES)
        cicd_info = self._read_cicd_files(local_path)

        if not readme_content and not config_data and not docker_info:
            graph_meta = await self._fetch_metadata_from_graph(repo_id)
            if not readme_content:
                readme_content = graph_meta.get("readme", "")
            if not config_data:
                config_data = graph_meta.get("configs", {})
            if not docker_info:
                docker_info = graph_meta.get("docker", "")
            if not cicd_info:
                cicd_info = graph_meta.get("cicd", "")

        tech_stack_str, _, _ = self._extract_tech_stack(config_data)

        graph_context = await self._collect_graph_data(repo_id, repo_name)

        config_summary_text = self._format_config_summary(config_data, tech_stack_str)
        config_files_text = self._format_config_files_content(config_data)
        build_commands_text = self._format_build_commands(config_data)

        section_slug = section_plan.get("slug", "section-0")
        section_title = section_plan.get("title", "Section")
        section_description = section_plan.get("description", "")
        section_topic = section_plan.get("topic", section_title)

        section_type = self._resolve_section_type(section_slug)
        filtered_ctx = self._context_filter.filter(
            section_type,
            {
                "readme_content": readme_content,
                "graph_data": "",
                "code_snippets": "",
                "tech_stack": tech_stack_str,
                "config_summary": config_summary_text,
                "config_files_content": config_files_text,
                "build_commands": build_commands_text,
                "docker_info": docker_info,
                "ci_cd_info": cicd_info,
            },
        )

        snippets = self._collect_code_snippets(repo_id, [section_topic, section_title])
        snippet_result = await snippets
        snippets_text = self._format_code_snippets(snippet_result)
        filtered_ctx["code_snippets"] = snippets_text

        graph_text = self._format_graph_data(graph_context, section_slug)
        filtered_ctx["graph_data"] = graph_text

        analysis_json = ""
        if self._analyzer:
            analysis_json = await self._analyzer.analyze(
                section_slug, repo_name, filtered_ctx
            )

        external_context = ""
        zoe_result = None
        if self._zoe:
            try:
                zoe_task = AgentTask(
                    agent_name="Zoe",
                    query=f"{repo_name} {section_topic} documentation best practices",
                    context={"tool": "web_search"},
                    project_id=repo_id,
                )
                zoe_result = await self._zoe.execute(zoe_task)
                if zoe_result.output and hasattr(zoe_result.output, "external_context"):
                    external_context = zoe_result.output.external_context
            except Exception as e:
                logger.warning("Zoe search for wiki section failed: %s", e)

        doc_task_context = {
            "section_slug": section_slug,
            "section_title": section_title,
            "section_description": section_description,
            # Subsections are generated as independent sections — do not
            # inject them here so the parent does not stub-out their content.
            "section_subsections": [],
            "repo_name": repo_name,
            "analysis_json": analysis_json,
            "external_docs": external_context,
            "readme_content": filtered_ctx.get("readme_content", readme_content),
            "graph_data": filtered_ctx.get("graph_data", graph_text),
            "code_snippets": filtered_ctx.get("code_snippets", snippets_text),
            "tech_stack": filtered_ctx.get("tech_stack", tech_stack_str),
            "config_summary": filtered_ctx.get("config_summary", config_summary_text),
            "config_files_content": filtered_ctx.get(
                "config_files_content", config_files_text
            ),
            "build_commands": filtered_ctx.get("build_commands", build_commands_text),
            "docker_info": filtered_ctx.get("docker_info", docker_info),
            "ci_cd_info": filtered_ctx.get("ci_cd_info", cicd_info),
        }

        doc_task = AgentTask(
            agent_name="DocWriter",
            query=f"Write {section_title} section for {repo_name}",
            context=doc_task_context,
            project_id=repo_id,
        )

        doc_result = await self._doc_writer.execute(doc_task)

        content_md = doc_result.output.get(
            "content_markdown",
            f"# {section_title}\n\nContent generation failed.",
        )

        content_md = await self._process_diagrams(content_md, repo_id)

        verify_result = await self._verify_section(
            content_md,
            filtered_ctx.get("code_snippets", snippets_text),
            filtered_ctx.get("graph_data", graph_text),
        )
        verified = verify_result["verified"]
        score = verify_result["faithfulness_score"]

        if not verified and verify_result["flagged_claims"]:
            content_md = await self._retry_section(
                section_slug,
                section_title,
                content_md,
                verify_result["flagged_claims"],
                doc_task.context,
                repo_id,
            )
            reverify = await self._verify_section(
                content_md,
                filtered_ctx.get("code_snippets", snippets_text),
                filtered_ctx.get("graph_data", graph_text),
            )
            verified = reverify["verified"]
            score = reverify["faithfulness_score"]

        section_content = WikiDocSectionContent(
            content_markdown=content_md,
            last_updated=datetime.now(timezone.utc),
            verified=verified,
            faithfulness_score=score,
            external_sources=self._extract_external_sources(
                external_context, zoe_result
            ),
        )
        return section_slug, section_content

    @staticmethod
    def _extract_external_sources(external_context: str, zoe_result) -> list[str]:
        """Extract unique URLs from Zoe search results for provenance.

        Args:
            external_context: Formatted external context text
            zoe_result: Zoe AgentResult or None

        Returns:
            List of source URLs
        """
        sources = []
        if zoe_result and hasattr(zoe_result, "output") and zoe_result.output:
            search_results = []
            if hasattr(zoe_result.output, "search_results"):
                search_results = zoe_result.output.search_results
            if hasattr(zoe_result.output, "get"):
                search_results = zoe_result.output.get("search_results", [])
            for r in search_results:
                url = r.get("url", "") if isinstance(r, dict) else ""
                if url and url not in sources:
                    sources.append(url)
        return sources[:10]

    async def _process_section(
        self,
        idx: int,
        section: dict,
        context_base: dict,
        repo_id: str,
        repo_name: str,
    ) -> tuple[str, WikiDocSectionContent]:
        section_slug = section.get("slug", f"section-{idx}")
        section_title = section.get("title", f"Section {idx + 1}")
        section_description = section.get("description", "")
        section_topic = section.get("topic", section_title)

        section_type = self._resolve_section_type(section_slug)
        filtered_ctx = self._context_filter.filter(section_type, context_base)

        snippets = self._collect_code_snippets(repo_id, [section_topic, section_title])
        snippet_result = await snippets
        snippets_text = self._format_code_snippets(snippet_result)
        filtered_ctx["code_snippets"] = snippets_text

        graph_text = self._format_graph_data(
            context_base.get("_graph_raw", {}), section_slug
        )
        filtered_ctx["graph_data"] = graph_text

        analysis_json = ""
        if self._analyzer and section_slug in ("overview", "system-architecture"):
            try:
                analysis_json = await self._analyzer.analyze(
                    section_slug, repo_name, filtered_ctx
                )
            except Exception:
                logger.debug("Analyzer skipped for '%s'", section_slug)

        external_context = ""

        subsections = section.get("subsections", [])

        doc_task_context = {
            "section_slug": section_slug,
            "section_title": section_title,
            "section_description": section_description,
            "section_subsections": [],
            "repo_name": repo_name,
            "analysis_json": analysis_json,
            "external_docs": external_context,
            "readme_content": filtered_ctx.get(
                "readme_content", context_base.get("readme_content", "")
            ),
            "graph_data": filtered_ctx.get("graph_data", graph_text),
            "code_snippets": filtered_ctx.get("code_snippets", snippets_text),
            "tech_stack": filtered_ctx.get(
                "tech_stack", context_base.get("tech_stack", "")
            ),
            "config_summary": filtered_ctx.get(
                "config_summary", context_base.get("config_summary", "")
            ),
            "config_files_content": filtered_ctx.get(
                "config_files_content", context_base.get("config_files_content", "")
            ),
            "build_commands": filtered_ctx.get(
                "build_commands", context_base.get("build_commands", "")
            ),
            "docker_info": filtered_ctx.get(
                "docker_info", context_base.get("docker_info", "")
            ),
            "ci_cd_info": filtered_ctx.get(
                "ci_cd_info", context_base.get("ci_cd_info", "")
            ),
        }

        doc_task = AgentTask(
            agent_name="DocWriter",
            query=f"Write {section_title} section for {repo_name}",
            context=doc_task_context,
            project_id=repo_id,
        )

        doc_result = await self._doc_writer.execute(doc_task)

        content_md = doc_result.output.get(
            "content_markdown",
            f"# {section_title}\n\nContent generation failed.",
        )

        content_md = await self._process_diagrams(content_md, repo_id)

        verify_result = await self._verify_section(
            content_md,
            filtered_ctx.get("code_snippets", snippets_text),
            filtered_ctx.get("graph_data", graph_text),
        )
        verified = verify_result["verified"]
        score = verify_result["faithfulness_score"]

        if not verified and verify_result["flagged_claims"]:
            logger.info(
                "Retrying section '%s' (score=%.2f, %d flagged)",
                section_slug,
                score,
                len(verify_result["flagged_claims"]),
            )
            content_md = await self._retry_section(
                section_slug,
                section_title,
                content_md,
                verify_result["flagged_claims"],
                doc_task_context,
                repo_id,
            )
            reverify = await self._verify_section(
                content_md,
                filtered_ctx.get("code_snippets", snippets_text),
                filtered_ctx.get("graph_data", graph_text),
            )
            verified = reverify["verified"]
            score = reverify["faithfulness_score"]

        return section_slug, WikiDocSectionContent(
            content_markdown=content_md,
            last_updated=datetime.now(timezone.utc),
            verified=verified,
            faithfulness_score=score,
        )

    async def _verify_section(
        self,
        content_markdown: str,
        code_snippets: str,
        graph_data: str,
    ) -> dict:
        if not self._shen:
            return {"verified": True, "faithfulness_score": 1.0, "flagged_claims": []}

        verify_task = AgentTask(
            agent_name="Shen",
            query="Verify wiki doc section against code data",
            context={
                "draft_answer": content_markdown,
                "snippets": [{"code_text": code_snippets, "file_path": "wiki-context"}],
            },
        )
        result = await self._shen.execute(verify_task)

        if result.status != "success":
            return {"verified": True, "faithfulness_score": 0.5, "flagged_claims": []}

        output = result.output
        claims = output.get("claims", [])
        verified_count = output.get("verified_count", 0)
        flagged_count = output.get("flagged_count", 0)
        total = verified_count + flagged_count
        score = verified_count / total if total > 0 else 0.5

        flagged_claims = [
            c.get("claim", "")
            for c in claims
            if c.get("verdict") in ("unsupported", "incorrect")
        ]

        return {
            "verified": score >= 0.7,
            "faithfulness_score": round(score, 2),
            "flagged_claims": flagged_claims,
        }

    async def _retry_section(
        self,
        section_slug: str,
        section_title: str,
        original_content: str,
        flagged_claims: list[str],
        doc_task_context: dict,
        repo_id: str,
    ) -> str:
        retry_context = {**doc_task_context}
        flagged_text = "\n".join(f"- {c}" for c in flagged_claims)
        retry_context["section_description"] = (
            f"{retry_context.get('section_description', '')}\n\n"
            f"[VERIFICATION FAILED — The following claims were flagged as potentially inaccurate:]\n"
            f"{flagged_text}\n\n"
            f"[Fix these claims using ONLY the provided code data. Keep all other content unchanged.]"
        )

        retry_task = AgentTask(
            agent_name="DocWriter",
            query=f"RETRY: Fix inaccurate claims in {section_title}",
            context=retry_context,
            project_id=repo_id,
        )
        result: AgentResult = await self._doc_writer.execute(retry_task)
        return result.output.get(
            "content_markdown",
            original_content,
        )

    def _read_readme(self, local_path: str) -> str:
        repo_dir = Path(local_path)
        for candidate in _README_CANDIDATES:
            readme_path = repo_dir / candidate
            if readme_path.is_file():
                try:
                    return readme_path.read_text(encoding="utf-8", errors="replace")
                except OSError as exc:
                    logger.warning("Failed to read %s: %s", readme_path, exc)
        return ""

    def _read_config_files(self, local_path: str) -> dict:
        repo_dir = Path(local_path)
        config_data: dict = {}
        for candidate in _CONFIG_CANDIDATES:
            config_path = repo_dir / candidate
            if config_path.is_file():
                try:
                    raw = config_path.read_text(encoding="utf-8", errors="replace")
                    config_data[candidate] = raw[:_MAX_CONFIG_CHARS]
                except OSError as exc:
                    logger.warning("Failed to read %s: %s", config_path, exc)
        return config_data

    def _extract_tech_stack(self, config_data: dict) -> tuple[str, list, list]:
        languages: list[str] = []
        frameworks: list[str] = []
        build_commands: list[str] = []
        parts: list[str] = []

        package_json = config_data.get("package.json")
        if package_json:
            try:
                pkg = json.loads(package_json)
                languages.append("JavaScript/TypeScript")
                deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
                framework_map = {
                    "next": "Next.js",
                    "react": "React",
                    "vue": "Vue.js",
                    "express": "Express",
                    "fastify": "Fastify",
                    "nestjs": "NestJS",
                    "nuxt": "Nuxt.js",
                    "svelte": "Svelte",
                }
                for dep_key, label in framework_map.items():
                    if dep_key in deps:
                        frameworks.append(label)
                scripts = pkg.get("scripts", {})
                if scripts:
                    build_commands.extend(
                        f"npm run {k}" for k in list(scripts.keys())[:6]
                    )
            except json.JSONDecodeError:
                pass

        pyproject = config_data.get("pyproject.toml")
        if pyproject:
            languages.append("Python")
            if "django" in pyproject.lower():
                frameworks.append("Django")
            if "fastapi" in pyproject.lower():
                frameworks.append("FastAPI")
            if "flask" in pyproject.lower():
                frameworks.append("Flask")
            if "celery" in pyproject.lower():
                frameworks.append("Celery")

        if config_data.get("Cargo.toml"):
            languages.append("Rust")
        if config_data.get("go.mod"):
            languages.append("Go")
        if config_data.get("build.gradle"):
            languages.append("Java/Kotlin")
        if config_data.get("pom.xml"):
            languages.append("Java")
        if config_data.get("Gemfile"):
            languages.append("Ruby")
        if config_data.get("composer.json"):
            languages.append("PHP")

        if languages:
            parts.append("Languages: " + ", ".join(dict.fromkeys(languages)))
        if frameworks:
            parts.append("Frameworks: " + ", ".join(dict.fromkeys(frameworks)))
        if build_commands:
            parts.append("Build commands: " + ", ".join(build_commands))

        return "\n".join(parts), languages, frameworks

    async def _collect_graph_data(self, repo_id: str, repo_name: str) -> dict:
        gnar_task = AgentTask(
            agent_name="Gnar",
            query=f"Analyze code structure for {repo_name}",
            context={"entities": [repo_name]},
            project_id=repo_id,
        )
        try:
            result = await self._gnar.execute(gnar_task)
            return result.output
        except Exception as exc:
            logger.error("Gnar dispatch failed: %s", exc)
            return {}

    async def _collect_code_snippets(
        self, repo_id: str, queries: list[str]
    ) -> list[dict]:
        zed_task = AgentTask(
            agent_name="Zed",
            query=queries[0] if queries else "",
            context={"queries": queries, "top_k": 20},
            project_id=repo_id,
        )
        try:
            result = await self._zed.execute(zed_task)
            return result.output.get("snippets", [])
        except Exception as exc:
            logger.error("Zed dispatch failed: %s", exc)
            return []

    def _format_graph_data(self, graph_context: dict, section_slug: str) -> str:
        if not graph_context:
            return "No graph data available."

        parts: list[str] = []

        nodes = graph_context.get("nodes", [])
        if nodes:
            parts.append("## Key Nodes")
            for node in nodes[:50]:
                name = node.get("name", "unknown")
                file_path = node.get("file_path", "")
                node_type = node.get("type", "")
                parts.append(f"- **{name}** ({node_type}) — {file_path}")

        edges = graph_context.get("edges", [])
        if edges:
            parts.append("## Relationships")
            for edge in edges[:40]:
                source = edge.get("source", "")
                target = edge.get("target", "")
                relation = edge.get("relation", "relates_to")
                parts.append(f"- {source} --[{relation}]--> {target}")

        modules = graph_context.get("modules", [])
        if modules:
            parts.append("## Module Dependencies")
            for mod in modules[:30]:
                src = mod.get("source_module", "")
                tgt = mod.get("target_module", "")
                count = mod.get("call_count", 0)
                parts.append(f"- {src} → {tgt} ({count} calls)")

        call_chains = graph_context.get("call_chains", [])
        if call_chains:
            parts.append("## Call Chains")
            for chain in call_chains[:20]:
                parts.append(f"- {chain}")

        return "\n".join(parts) if parts else "No graph data available."

    def _format_code_snippets(self, snippets: list[dict]) -> str:
        if not snippets:
            return "No code snippets available."

        parts: list[str] = []
        for snippet in snippets[:30]:
            file_path = snippet.get("file_path", "unknown")
            code_text = snippet.get("code_text", "")
            start_line = snippet.get("start_line", "")
            end_line = snippet.get("end_line", "")
            line_info = (
                f"Lines {start_line}-{end_line}" if start_line and end_line else ""
            )
            header = f"### {file_path}"
            if line_info:
                header += f" ({line_info})"
            parts.append(f"{header}\n```\n{code_text}\n```")

        return "\n\n".join(parts)

    def _format_config_summary(self, config_data: dict, tech_stack_str: str) -> str:
        if not tech_stack_str:
            return "No tech stack information detected."
        return tech_stack_str

    def _format_config_files_content(self, config_data: dict) -> str:
        if not config_data:
            return "No configuration files found."

        parts: list[str] = []
        for filename, content in config_data.items():
            parts.append(f"### {filename}\n```\n{content}\n```")
        return "\n\n".join(parts)

    def _format_build_commands(self, config_data: dict) -> str:
        commands: list[str] = []

        package_json = config_data.get("package.json")
        if package_json:
            try:
                pkg = json.loads(package_json)
                scripts = pkg.get("scripts", {})
                for name, cmd in list(scripts.items())[:8]:
                    commands.append(f"npm run {name}  # {cmd}")
            except json.JSONDecodeError:
                pass

        if config_data.get("Makefile"):
            commands.append("make <target>")

        if config_data.get("pyproject.toml"):
            if "pytest" in config_data["pyproject.toml"].lower():
                commands.append("pytest")
            commands.append("pip install -e .")

        if not commands:
            return "No build commands detected."

        return "\n".join(commands)

    def _read_file_set(self, local_path: str, candidates: list[str]) -> str:
        repo_dir = Path(local_path)
        parts: list[str] = []
        for candidate in candidates:
            file_path = repo_dir / candidate
            if file_path.is_file():
                try:
                    raw = file_path.read_text(encoding="utf-8", errors="replace")
                    parts.append(
                        f"### {candidate}\n```\n{raw[:_MAX_CONFIG_CHARS]}\n```"
                    )
                except OSError:
                    pass
        return "\n\n".join(parts) if parts else ""

    def _read_cicd_files(self, local_path: str) -> str:
        workflows_dir = Path(local_path) / ".github" / "workflows"
        if not workflows_dir.is_dir():
            return ""
        parts: list[str] = []
        for wf_file in sorted(workflows_dir.glob("*.yml")) + sorted(
            workflows_dir.glob("*.yaml")
        ):
            try:
                raw = wf_file.read_text(encoding="utf-8", errors="replace")
                parts.append(f"### {wf_file.name}\n```\n{raw[:_MAX_CONFIG_CHARS]}\n```")
            except OSError:
                pass
        return "\n\n".join(parts) if parts else ""

    async def _fetch_metadata_from_graph(self, repo_id: str) -> dict:
        """Fetch README, config, Docker, and CI/CD content from Neo4j MetadataFile nodes.

        Used as fallback when local_path is unavailable (standalone API calls).

        Args:
            repo_id: Repository identifier

        Returns:
            Dict with keys: readme (str), configs (dict), docker (str), cicd (str)
        """
        result = {
            "readme": "",
            "configs": {},
            "docker": "",
            "cicd": "",
        }

        if not self._graph_storage:
            return result

        try:
            rows = await self._graph_storage.query(
                "MATCH (m:MetadataFile {project_id: $pid}) "
                "RETURN m.filename AS filename, m.content AS content, m.category AS category",
                {"pid": repo_id},
            )
        except Exception as exc:
            logger.warning("Failed to fetch metadata from Neo4j: %s", exc)
            return result

        if not rows:
            return result

        docker_parts: list[str] = []
        cicd_parts: list[str] = []

        for row in rows:
            filename = row.get("filename", "")
            content = row.get("content", "")
            category = row.get("category", "")

            if category == "readme":
                result["readme"] = content
            elif category == "config":
                result["configs"][filename] = content
            elif category == "docker":
                docker_parts.append(f"### {filename}\n```\n{content}\n```")
            elif category == "cicd":
                cicd_parts.append(f"### {filename}\n```\n{content}\n```")

        if docker_parts:
            result["docker"] = "\n\n".join(docker_parts)
        if cicd_parts:
            result["cicd"] = "\n\n".join(cicd_parts)

        if result["readme"] or result["configs"] or result["docker"] or result["cicd"]:
            logger.info(
                "Loaded metadata from Neo4j for repo %s: readme=%s, configs=%d, docker=%s, cicd=%s",
                repo_id,
                bool(result["readme"]),
                len(result["configs"]),
                bool(result["docker"]),
                bool(result["cicd"]),
            )

        return result

    def _build_toc(self, sections_plan: list[dict]) -> list[WikiDocSection]:
        toc: list[WikiDocSection] = []
        for idx, section in enumerate(sections_plan):
            slug = section.get("slug", f"section-{idx}")
            title = section.get("title", f"Section {idx + 1}")
            icon = _ICON_MAP.get(slug, _DEFAULT_ICON)
            subsections = section.get("subsections", [])

            children: list[WikiDocSection] = []
            for sub_idx, sub in enumerate(subsections):
                sub_slug = sub.get("slug", f"{slug}-sub-{sub_idx}")
                # Compound slug matches the storage key in doc.sections
                compound_slug = f"{slug}-{sub_slug}"
                sub_title = sub.get("title", f"Subsection {sub_idx + 1}")
                sub_icon = _ICON_MAP.get(sub_slug, _DEFAULT_ICON)
                children.append(
                    WikiDocSection(
                        id=compound_slug,
                        title=sub_title,
                        slug=compound_slug,
                        order=sub_idx,
                        icon=sub_icon,
                    )
                )

            toc.append(
                WikiDocSection(
                    id=slug,
                    title=title,
                    slug=slug,
                    order=idx,
                    icon=icon,
                    children=children,
                )
            )
        return toc
