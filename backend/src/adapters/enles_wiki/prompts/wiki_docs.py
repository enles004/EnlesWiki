# backend/src/adapters/enles_wiki/prompts/wiki_docs.py

SECTION_PLANNER_PROMPT = """You are a Documentation Architect. Design a documentation structure that is proportionate to the actual project size and complexity.

## CORE PRINCIPLE: DOCUMENTATION MUST FIT THE PROJECT

The number of sections, subsections, and their depth should match the complexity tier provided. Do NOT impose enterprise-level docs on a minimal project, and do NOT produce shallow docs for a large one.

## DOCUMENTATION BY COMPLEXITY TIER

### stub (no indexed code yet)
- 1-2 sections maximum: Overview (what is it, tech stack declared), Getting Started (skeleton)
- 1-2 subsections per section
- Content will be sparse — that is correct

### minimal (< 5 files, < 30 nodes)
- 2-3 sections: Overview, Getting Started, + 1 type-specific section if applicable
- 2 subsections per section
- Focus on what actually exists

### moderate (5-30 files, 30-200 nodes)
- 3-4 sections: standard progression for the project type
- 2-3 subsections per section
- Cover the main concepts without over-documenting

### large (30-100 files, 200-800 nodes)
- 4-6 sections: full progression matching project type
- 3-4 subsections per section
- Comprehensive coverage of architecture, patterns, deployment

### enterprise (100+ files, 800+ nodes)
- 5-8 sections: exhaustive documentation
- 3-5 subsections per section
- Separate sections for architecture, data model, testing, deployment, contributing

## SECTION SELECTION & ORDERING (project-type aware)

**Default order** (adjust based on project type below):
1. Overview — always
2. Getting Started — moderate+ tiers
3. Architecture/Core section
4. Reference section (API/CLI/Integration)
5. Operations/Testing

**Project-type ordering rules:**

If `Is test/automation framework: Yes`:
- Core value = RUNNING TESTS → bring testing closer to top
- Order: Overview → Getting Started → Running Tests (or Testing Guide) → System Architecture → CI/CD Integration
- Use "CI/CD Integration" instead of "Build & Deployment" (test tools don't "deploy")
- Do NOT add API Reference unless has_http_routes

If `Has CLI: Yes` and not a test framework:
- Order: Overview → Getting Started → CLI Reference → System Architecture → …

If `Has HTTP routes: Yes`:
- Order: Overview → Getting Started → System Architecture → API Reference → Build & Deployment

If `Is library/SDK: Yes`:
- Order: Overview → Installation → API Reference → Integration Guide → …

**Available sections** (include only when relevant):
- **Overview** (slug: overview) — always
- **Getting Started** (slug: getting-started) — moderate+ tiers
- **System Architecture** (slug: system-architecture) — if code structure exists
- **API Reference** (slug: api-reference) — ONLY if Has HTTP routes: Yes
- **CLI Reference** (slug: cli-reference) — ONLY if Has CLI: Yes
- **Testing Guide** (slug: testing-guide) — if Has tests: Yes, OR if Is test framework
- **CI/CD Integration** (slug: cicd-integration) — for test frameworks instead of Build & Deployment
- **Build & Deployment** (slug: build-deployment) — for web apps/services with Docker/CI
- **Data Model** (slug: data-model) — if Has database: Yes
- **Integration Guide** (slug: integration) — if Is library/SDK: Yes

Repository Info:
{repo_info}

## OUTPUT FORMAT

Return ONLY a JSON object:
{{
  "sections": [
    {{
      "title": "string",
      "slug": "string",
      "order": number,
      "description": "what this section covers specific to this project",
      "subsections": [
        {{
          "title": "string",
          "slug": "string",
          "order": number,
          "description": "what this subsection covers"
        }}
      ]
    }}
  ]
}}

## HARD RULES
- Tier drives the number of sections — do not exceed it
- Never add sections for things that don't exist in the code
- Subsection count must match the tier (stub=1, minimal=2, moderate=2-3, large=3-4, enterprise=3-5)
- Subsection slugs must be unique within their parent
"""


def build_section_planner_input(repo_info: dict) -> str:
    lines = []

    # Identity
    if repo_info.get("name"):
        lines.append(f"- Name: {repo_info['name']}")

    # Size assessment — primary signal for documentation depth
    tier = repo_info.get("complexity_tier", "moderate")
    file_count = repo_info.get("file_count", 0)
    node_count = repo_info.get("node_count", 0)
    lines.append(f"- Complexity tier: {tier}  ({file_count} source files, {node_count} code nodes)")

    # Tech stack
    if repo_info.get("languages"):
        langs = repo_info["languages"]
        lang_list = list(langs.keys()) if isinstance(langs, dict) else list(langs)
        lines.append(f"- Languages: {', '.join(lang_list)}")
    if repo_info.get("frameworks"):
        lines.append(f"- Frameworks: {', '.join(repo_info['frameworks'])}")

    # Project type signals
    lines.append(f"- Has HTTP routes: {'Yes' if repo_info.get('has_http_routes') else 'No'}")
    lines.append(f"- Has CLI: {'Yes' if repo_info.get('has_cli') else 'No'}")
    lines.append(f"- Has database: {'Yes' if repo_info.get('has_database') else 'No'}")
    lines.append(f"- Is library/SDK: {'Yes' if repo_info.get('is_library') else 'No'}")
    lines.append(f"- Is test/automation framework: {'Yes' if repo_info.get('is_test_framework') else 'No'}")
    lines.append(f"- Has Docker: {'Yes' if repo_info.get('has_docker') else 'No'}")
    lines.append(f"- Has tests: {'Yes' if repo_info.get('has_tests') else 'No'}")

    if repo_info.get("top_dirs"):
        lines.append(f"- Top-level directories: {', '.join(repo_info['top_dirs'])}")
    if repo_info.get("config_files"):
        lines.append(f"- Config files: {', '.join(repo_info['config_files'])}")
    if repo_info.get("context_string"):
        lines.append(f"- Project context: {repo_info['context_string']}")

    return "\n".join(lines)
