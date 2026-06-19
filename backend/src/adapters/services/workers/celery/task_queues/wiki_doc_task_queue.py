import asyncio
import json
import logging

from config import ApplicationConfig
from src.dependencies import (
    get_neo4j_storage,
    get_wiki_doc_repository,
    get_enles_generator,
    get_file_scanner,
    get_redis_service,
)
from src.adapters.enles_wiki.prompts.wiki_docs import (
    SECTION_PLANNER_PROMPT,
    build_section_planner_input,
)
from src.app.enles_wiki.services.usage_context import set_usage_context
from src.domain.wiki_doc import WikiDoc, WikiDocSection, WikiDocSectionContent
from src.adapters.enles_wiki.services.content_hash_service import ContentHashService

from ..celery_worker import worker
from ..task_names import plan_wiki_docs, generate_wiki_docs, regenerate_wiki_section

logger = logging.getLogger(__name__)


async def _create_version_snapshot(repo_id: str, content_hash: str = ""):
    from src.dependencies import get_wiki_doc_version_repository
    from src.domain.wiki_doc import WikiDocVersion

    wiki_repo = get_wiki_doc_repository()
    version_repo = get_wiki_doc_version_repository()

    doc = await wiki_repo.get_by_repo_id(repo_id)
    if not doc:
        return

    snapshot = WikiDocVersion(
        repo_id=repo_id,
        version=0,
        generated_at=doc.generated_at,
        toc=doc.toc,
        sections=doc.sections,
        content_hash=content_hash,
    )
    await version_repo.save_version(snapshot)
    logger.info("Version snapshot saved for repo %s", repo_id)


MANDATORY_SECTIONS = [
    {
        "title": "Overview",
        "slug": "overview",
        "order": 1,
        "description": "Comprehensive introduction covering project purpose, core concepts, technology stack, and mental model for understanding the system.",
        "subsections": [
            {
                "title": "Project Purpose & Motivation",
                "slug": "project-purpose",
                "order": 1,
                "description": "What problem this project solves, why it exists, and its position in the ecosystem.",
            },
            {
                "title": "Core Concepts",
                "slug": "core-concepts",
                "order": 2,
                "description": "Key abstractions, mental models, and terminology needed to understand the system.",
            },
            {
                "title": "Technology Stack",
                "slug": "tech-stack",
                "order": 3,
                "description": "Complete analysis of languages, frameworks, databases, and tools with version requirements.",
            },
        ],
    },
    {
        "title": "Getting Started",
        "slug": "getting-started",
        "order": 2,
        "description": "Zero-to-running guide: prerequisites, installation, configuration, first run, and scripts reference.",
        "subsections": [
            {
                "title": "Prerequisites & Environment",
                "slug": "prerequisites",
                "order": 1,
                "description": "Required tools, runtimes, and version constraints extracted from config files.",
            },
            {
                "title": "Installation & Configuration",
                "slug": "installation",
                "order": 2,
                "description": "Step-by-step clone, dependency install, and environment setup with actual commands.",
            },
            {
                "title": "First Run & Verification",
                "slug": "first-run",
                "order": 3,
                "description": "How to start the application and verify everything works correctly.",
            },
        ],
    },
    {
        "title": "System Architecture",
        "slug": "system-architecture",
        "order": 3,
        "description": "Deep dive into how the system works internally: architecture pattern, module map, data flow, design patterns, and error handling.",
        "subsections": [
            {
                "title": "Architecture Pattern & Module Map",
                "slug": "architecture-pattern",
                "order": 1,
                "description": "Architecture identification with dependency graph showing actual module relationships.",
            },
            {
                "title": "Core Components",
                "slug": "core-components",
                "order": 2,
                "description": "Deep analysis of the most important classes and modules with code evidence.",
            },
            {
                "title": "Data Flow & Request Lifecycle",
                "slug": "data-flow",
                "order": 3,
                "description": "End-to-end walkthrough of how data moves through the system with sequence diagrams.",
            },
        ],
    },
    {
        "title": "API Reference",
        "slug": "api-reference",
        "order": 4,
        "description": "Complete reference for every public interface: routes, endpoints, public functions, events, and hooks.",
        "subsections": [
            {
                "title": "Endpoints & Routes",
                "slug": "endpoints",
                "order": 1,
                "description": "Every API endpoint with method, path, request/response schemas, and examples.",
            },
            {
                "title": "Public Interfaces",
                "slug": "public-interfaces",
                "order": 2,
                "description": "Public classes, functions, and configuration interfaces with signatures and usage.",
            },
        ],
    },
    {
        "title": "Build & Deployment",
        "slug": "build-deployment",
        "order": 5,
        "description": "Production operations guide: build process, containerization, CI/CD, environment config, deployment, and monitoring.",
        "subsections": [
            {
                "title": "Build & Containerization",
                "slug": "build-containerization",
                "order": 1,
                "description": "Build commands, Docker setup, and artifact creation.",
            },
            {
                "title": "CI/CD & Deployment",
                "slug": "cicd-deployment",
                "order": 2,
                "description": "Pipeline analysis, deployment strategies, environment variables, and monitoring.",
            },
        ],
    },
]


def make_section(section_dict, section_id_prefix):
    children = []
    for child in section_dict.get("subsections", []):
        child_slug = child["slug"]
        children.append(
            WikiDocSection(
                id=f"{section_id_prefix}-{child_slug}",
                title=child["title"],
                slug=f"{section_dict['slug']}-{child_slug}",
                order=child.get("order", 0),
                icon="chevron-right",
                source=["ai_generated"],
                children=[],
            )
        )
    return WikiDocSection(
        id=section_id_prefix,
        title=section_dict["title"],
        slug=section_dict["slug"],
        order=section_dict.get("order", 0),
        icon={
            "overview": "book-open",
            "getting-started": "rocket",
            "system-architecture": "layout-dashboard",
            "api-reference": "code",
            "build-deployment": "container",
        }.get(section_dict["slug"], "file-text"),
        source=["ai_generated"],
        children=children,
    )


async def _generate_and_cache_plan(repo_id: str) -> list[dict]:
    neo4j = get_neo4j_storage()
    file_scanner = get_file_scanner()
    redis_svc = get_redis_service()
    generator = get_enles_generator()

    repo_name = ""
    try:
        from src.adapters.storage.postgres import create_session_factory
        from src.domain.sql_models import Repo as RepoModel
        from sqlalchemy import select

        session_factory = create_session_factory(
            ApplicationConfig.from_env().database.db_uri
        )
        async with session_factory() as sess:
            row = await sess.execute(
                select(RepoModel.name).where(RepoModel.id == repo_id)
            )
            result = row.scalar_one_or_none()
            if result:
                repo_name = result
    except Exception as exc:
        logger.warning("Failed to fetch repo name for %s: %s", repo_id, exc)

    try:
        top_dirs_result = await neo4j.query(
            """
            MATCH (n {project_id: $project_id})
            WHERE n.file_path IS NOT NULL
            RETURN DISTINCT split(n.file_path, '/')[0] AS top_dir
            LIMIT 20
            """,
            {"project_id": repo_id},
        )
        top_dirs = [r["top_dir"] for r in top_dirs_result if r.get("top_dir")]
    except Exception:
        top_dirs = []

    # Project size assessment — used to calibrate documentation depth.
    try:
        size_result = await neo4j.query(
            """
            MATCH (n {project_id: $project_id})
            WHERE n.file_path IS NOT NULL
            RETURN
              count(DISTINCT n.file_path) AS file_count,
              count(n) AS node_count
            """,
            {"project_id": repo_id},
        )
        row = size_result[0] if size_result else {}
        file_count: int = row.get("file_count", 0) or 0
        node_count: int = row.get("node_count", 0) or 0
    except Exception:
        file_count = 0
        node_count = 0

    # Tier: stub → minimal → moderate → large → enterprise
    if node_count == 0 and file_count == 0:
        complexity_tier = "stub"
    elif node_count < 30 or file_count < 5:
        complexity_tier = "minimal"
    elif node_count < 200 or file_count < 30:
        complexity_tier = "moderate"
    elif node_count < 800 or file_count < 100:
        complexity_tier = "large"
    else:
        complexity_tier = "enterprise"

    try:
        fingerprint_key = f"repo_fingerprint:{repo_id}"
        fingerprint_data = await redis_svc.get(fingerprint_key)
        fingerprint = json.loads(fingerprint_data) if fingerprint_data else {}
    except Exception:
        fingerprint = {}

    has_readme = any("readme" in d.lower() for d in top_dirs)
    has_docker = any("docker" in d.lower() for d in top_dirs)
    has_tests = any("test" in d.lower() for d in top_dirs)

    config_files = fingerprint.get("config_files", [])
    frameworks = [f.lower() for f in fingerprint.get("frameworks", [])]
    libraries = [l.lower() for l in fingerprint.get("libraries", [])]
    all_deps = frameworks + libraries

    _HTTP_FRAMEWORKS = {
        "fastapi", "flask", "django", "express", "nestjs", "hono",
        "starlette", "sanic", "aiohttp", "tornado", "fastify", "koa",
        "spring", "rails", "sinatra", "gin", "echo", "fiber",
    }
    _CLI_LIBS = {
        "click", "typer", "argparse", "docopt", "fire", "commander",
        "yargs", "clap", "cobra", "urfave",
    }
    _DB_LIBS = {
        "sqlalchemy", "prisma", "mongoose", "sequelize", "typeorm",
        "psycopg", "pymongo", "redis", "neo4j", "qdrant",
    }
    _LIB_INDICATORS = {"setuptools", "flit", "poetry", "hatch", "build"}
    _TEST_FRAMEWORKS = {
        "pytest", "unittest", "nose", "jest", "mocha", "jasmine", "vitest",
        "playwright", "selenium", "cypress", "testng", "junit",
    }
    _TEST_HELPERS = {"allure", "coverage", "hypothesis", "factory-boy", "faker"}

    has_http_routes = bool(any(f in _HTTP_FRAMEWORKS for f in all_deps))
    has_cli = bool(
        any(l in _CLI_LIBS for l in all_deps)
        or fingerprint.get("scripts")           # pyproject scripts → CLI entry points
        or fingerprint.get("entry_points")
    )
    has_database = bool(any(l in _DB_LIBS for l in all_deps))
    is_library = bool(
        not has_http_routes
        and not has_cli
        and any(l in _LIB_INDICATORS for l in all_deps)
    )
    # Test-automation frameworks: pytest/selenium/playwright as primary dependency
    # signals the project IS a test suite, not just a project that has tests.
    is_test_framework = bool(
        any(l in _TEST_FRAMEWORKS for l in all_deps)
        and not has_http_routes  # Not a web app that happens to have tests
    )

    repo_info = {
        "name": repo_name or repo_id,
        "languages": fingerprint.get("languages", []),
        "frameworks": fingerprint.get("frameworks", []),
        "top_dirs": top_dirs,
        "has_readme": has_readme,
        "has_docker": has_docker,
        "has_tests": has_tests,
        "config_files": config_files,
        "context_string": fingerprint.get("context_string", ""),
        "has_http_routes": has_http_routes,
        "has_database": has_database,
        "has_cli": has_cli,
        "is_library": is_library,
        "is_test_framework": is_test_framework,
        # Size metrics for adaptive documentation depth
        "file_count": file_count,
        "node_count": node_count,
        "complexity_tier": complexity_tier,
    }

    hash_svc = ContentHashService(neo4j_storage=neo4j, redis_service=redis_svc)
    cache_key = f"wiki_plan:{repo_id}"

    if await hash_svc.should_skip(repo_id):
        logger.info("Wiki docs unchanged for repo %s, skipping regen", repo_id)

        try:
            from src.dependencies import get_progress_service
            progress_svc = get_progress_service()
            await progress_svc.finalize_wiki_phase(repo_id)
        except Exception as e:
            logger.debug("finalize_wiki_phase skipped (repo not in wiki_generating): %s", e)

        existing_plan = await redis_svc.get(cache_key)
        if existing_plan:
            cached = json.loads(existing_plan)
            # Support both old format (list) and new format ({sections, complexity_tier})
            if isinstance(cached, list):
                return cached, repo_name
            return cached.get("sections", []), repo_name

    planner_input = build_section_planner_input(repo_info)
    prompt = SECTION_PLANNER_PROMPT.format(repo_info=planner_input)

    result = await generator.generate(
        query=prompt, name="plan", profile_name="planner"
    )

    if result.is_err():
        raise Exception(f"Section planner LLM call failed: {result.err_value}")

    raw = result.ok_value
    try:
        start = raw.find("{")
        end = raw.rfind("}") + 1
        parsed = json.loads(raw[start:end])
    except Exception:
        parsed = {"sections": []}

    sections = parsed.get("sections", [])
    existing_slugs = {s["slug"] for s in sections}

    # Only inject mandatory sections that make sense for this project type.
    # "api-reference" is only relevant when the project actually has HTTP routes.
    for m in MANDATORY_SECTIONS:
        if m["slug"] in existing_slugs:
            continue
        if m["slug"] == "api-reference" and not has_http_routes:
            continue
        sections.append(m)

    sections.sort(key=lambda s: s.get("order", 99))

    # Cap total sections per tier so the LLM doesn't over-generate for small projects.
    _TIER_MAX_SECTIONS = {
        "stub": 2, "minimal": 3, "moderate": 4,
        "large": 6, "enterprise": 8,
    }
    max_sections = _TIER_MAX_SECTIONS.get(complexity_tier, 6)
    sections = sections[:max_sections]

    for s in sections:
        if "subsections" not in s:
            s["subsections"] = []
        # Cap subsections per tier too.
        _TIER_MAX_SUBS = {
            "stub": 1, "minimal": 2, "moderate": 3,
            "large": 4, "enterprise": 5,
        }
        max_subs = _TIER_MAX_SUBS.get(complexity_tier, 3)
        s["subsections"] = s["subsections"][:max_subs]

    # Cache plan + tier together so wiki_doc_leader can access the tier.
    plan_payload = {"sections": sections, "complexity_tier": complexity_tier}
    await redis_svc.set(cache_key, json.dumps(plan_payload), expire_seconds=3600)

    hash_data = await hash_svc.compute_hash(repo_id)
    await hash_svc.save_hash(repo_id, hash_data)

    total = sum(1 + len(s.get("subsections", [])) for s in sections)
    logger.info(
        "Wiki doc plan for repo %s: tier=%s, %d sections, %d total entries",
        repo_id, complexity_tier, len(sections), total,
    )

    return sections, repo_name


@worker.task(
    name=plan_wiki_docs,
    bind=True,
    queue="wiki_queue",
    autoretry_for=(Exception,),
    retry_kwargs={"max_retries": 2, "countdown": 10},
)
def plan_wiki_docs_task(self, repo_id: str):
    async def _run():
        set_usage_context(repo_id=repo_id)
        redis_svc = get_redis_service()

        try:
            await redis_svc.publish(
                f"repo_progress:{repo_id}",
                json.dumps({
                    "type": "wiki_planning",
                    "repo_id": repo_id,
                    "message": "Planning wiki sections...",
                    "percentage": 55,
                    "status": "wiki_generating",
                }),
            )
        except Exception:
            pass

        sections, repo_name = await _generate_and_cache_plan(repo_id)

        generate_wiki_docs_task.delay(sections, repo_id, repo_name=repo_name or repo_id)

        return sections

    return asyncio.run(_run())


@worker.task(
    name=generate_wiki_docs,
    bind=True,
    queue="wiki_queue",
    autoretry_for=(Exception,),
    retry_kwargs={"max_retries": 2, "countdown": 5},
)
def generate_wiki_docs_task(
    self,
    plan_result,
    repo_id: str,
    local_path: str = "",
    repo_full_name: str = "",
    repo_name: str = "",
):
    async def _run():
        from src.dependencies import get_wiki_doc_leader, get_progress_service

        set_usage_context(repo_id=repo_id)
        redis_svc = get_redis_service()
        wiki_repo = get_wiki_doc_repository()

        cache_key = f"wiki_plan:{repo_id}"
        sections_plan = plan_result if isinstance(plan_result, list) else None
        if not sections_plan:
            plan_data = await redis_svc.get(cache_key)
            sections_plan = json.loads(plan_data) if plan_data else None
        if not sections_plan:
            raise Exception("Wiki doc plan not found in cache")

        total_sections = len(sections_plan)
        progress_svc = get_progress_service()

        # Emit a real wiki-generation progress event per completed section so the
        # bar keeps moving through the wiki band (it used to jump back to 5%).
        async def _wiki_progress(done: int, total: int):
            try:
                await progress_svc.update_wiki_progress(repo_id, done, total)
            except Exception as e:
                logger.warning(f"Wiki progress update failed: {e}")

        leader = get_wiki_doc_leader()
        doc = await leader.generate(
            repo_id=repo_id,
            local_path=local_path,
            repo_name=repo_name or repo_full_name or repo_id,
            sections_plan=sections_plan,
            progress_cb=_wiki_progress,
        )

        await wiki_repo.upsert(repo_id, doc)

        try:
            await redis_svc.delete(cache_key)
        except Exception:
            pass

        await _create_version_snapshot(repo_id)

        total = len(doc.sections)
        logger.info(
            f"Wiki docs generated for repo {repo_id}: {len(doc.toc)} sections, {total} total entries"
        )

        # Finalize: emit complete event and mark repo as indexed
        try:
            progress_svc = get_progress_service()
            await progress_svc.finalize_wiki_phase(repo_id)
        except Exception as e:
            logger.warning(f"Failed to finalize wiki phase for repo {repo_id}: {e}")
            # Fallback: publish raw complete event so frontend closes gracefully
            try:
                await redis_svc.publish(
                    f"repo_progress:{repo_id}",
                    json.dumps({
                        "type": "complete",
                        "repo_id": repo_id,
                        "percentage": 100,
                        "status": "indexed",
                    }),
                )
            except Exception:
                pass

    asyncio.run(_run())




@worker.task(
    name=regenerate_wiki_section,
    bind=True,
    queue="wiki_queue",
    autoretry_for=(Exception,),
    retry_kwargs={"max_retries": 2, "countdown": 15},
)
def regenerate_wiki_section_task(
    self,
    repo_id: str,
    section_slug: str,
    local_path: str = "",
    repo_name: str = "",
):
    async def _run():
        from src.dependencies import get_wiki_doc_leader, get_wiki_doc_repository

        set_usage_context(repo_id=repo_id)
        redis_svc = get_redis_service()
        wiki_repo = get_wiki_doc_repository()

        cache_key = f"wiki_plan:{repo_id}"
        plan_data = await redis_svc.get(cache_key)
        if not plan_data:
            logger.info("Wiki plan cache miss for %s, generating fresh plan", repo_id)
            fresh_plan, _ = await _generate_and_cache_plan(repo_id)
            sections_plan = fresh_plan
        else:
            cached = json.loads(plan_data)
            sections_plan = cached.get("sections", cached) if isinstance(cached, dict) else cached
        section_plan = None
        for s in sections_plan:
            if s.get("slug") == section_slug:
                section_plan = s
                break
        if not section_plan:
            raise Exception(f"Section '{section_slug}' not found in plan")

        leader = get_wiki_doc_leader()
        slug, section_content = await leader.generate_section(
            repo_id=repo_id,
            local_path=local_path,
            repo_name=repo_name or repo_id,
            section_plan=section_plan,
        )

        doc = await wiki_repo.get_by_repo_id(repo_id)
        if doc:
            doc.sections[slug] = section_content
            await wiki_repo.upsert(repo_id, doc)

        await _create_version_snapshot(repo_id)

        logger.info("Section '%s' regenerated for repo %s", section_slug, repo_id)

    asyncio.run(_run())


@worker.task(
    name="auto_trigger_wiki_regen",
    bind=True,
    queue="wiki_queue",
)
def auto_trigger_wiki_regen_task(
    self, repo_id: str, local_path: str = "", repo_name: str = ""
):
    async def _run():
        wiki_repo = get_wiki_doc_repository()
        doc = await wiki_repo.get_by_repo_id(repo_id)
        if not doc:
            return

        redis_svc = get_redis_service()
        settings_raw = await redis_svc.get(f"repo_settings:{repo_id}")
        if settings_raw:
            try:
                settings = json.loads(settings_raw)
                if not settings.get("wiki_auto_regen", True):
                    logger.info("Auto-regen disabled for repo %s", repo_id)
                    return
            except Exception:
                pass

        neo4j = get_neo4j_storage()
        hash_svc = ContentHashService(neo4j_storage=neo4j, redis_service=redis_svc)
        if await hash_svc.should_skip(repo_id):
            logger.info("Content unchanged, skipping auto-regen for repo %s", repo_id)
            return

        logger.info("Auto-triggering wiki regen for repo %s", repo_id)
        plan_wiki_docs_task.delay(repo_id)

    asyncio.run(_run())
