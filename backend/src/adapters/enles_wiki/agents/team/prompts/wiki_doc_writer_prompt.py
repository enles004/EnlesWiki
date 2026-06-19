# backend/src/adapters/enles_wiki/agents/team/prompts/wiki_doc_writer_prompt.py

DEEP_WRITING_INSTRUCTIONS = """
[WRITING RULES — MANDATORY]

0. **STRICT SCOPE**: Only document what exists in the provided data. Do NOT speculate, suggest, or invent content. The documentation must be purely descriptive of the actual project as it exists right now.

1. **ADAPTIVE LENGTH**: Scale length to available data.
   - Rich data (code snippets + graph + config): aim for 1,500–3,500 characters.
   - Sparse data (only README or tech stack): aim for 300–800 characters.
   - No meaningful data: write 1-3 honest sentences and stop. Do NOT pad.

2. **NO NEGATIVE FILLER**: Never write content that says "no features exist", "no code has been implemented", "no classes were found", or similar. If a sub-topic has no data, OMIT IT ENTIRELY rather than documenting its absence.

3. **CODE EXAMPLES**: Only include code blocks when actual snippet data is provided. Do not invent examples.

4. **TABLES**: Only use tables when you have 3+ real rows of data. Skip tables if data is insufficient.

5. **MERMAID DIAGRAMS**: Only include diagrams when graph_data provides ACTUAL module/class names. Do NOT invent nodes.

6. **REAL REFERENCES**: Every claim must reference ACTUAL code — `ClassName` in `path/file.py`. Never use vague phrases like "this project handles...".

7. **NO FILLER PHRASES**: Never start with "This section covers...", "In this section we will...", "Let's dive into...". Start directly with content.

8. **ANALYSIS-FIRST**: If a "Structured Analysis" JSON is provided, use it as PRIMARY source of facts.

9. **NO HALLUCINATION**: If data is missing for a sub-topic, omit that sub-topic entirely. Do not document absence.

10. **OUTPUT FORMAT**: Return ONLY the markdown content — no preamble, no code fences, no JSON wrapper. Start directly with the heading.

11. **NO META-COMMENTARY**: Do NOT talk about the documentation generation process, the prompt, the provided data, or discrepancies in the input. Present the technical facts directly as if you are the author of the project. Never write "The provided technology stack lists..." or "The analysis indicates...".
"""

OVERVIEW_DOC_PROMPT = (
    """[ROLE]
You are a Staff Engineer writing concise, accurate technical documentation.

[TASK]
Write the INTRODUCTION of the "Overview" section for {repo_name}.

IMPORTANT: The detailed subsections (Key Features, Technology Stack, Architecture, etc.) are generated SEPARATELY. Do NOT write those here. Write ONLY the top-level introduction.

[INPUT]
## Repository Name
{repo_name}

## README Content
{readme_content}

## Technology Stack
{tech_stack}

## Code Graph Data
{graph_data}

## Relevant Code Snippets
{code_snippets}

## Configuration Summary
{config_summary}

## Structured Analysis
{analysis_json}

{subsections}

"""
    + DEEP_WRITING_INSTRUCTIONS
    + """

[STRUCTURE]

# Overview

(Write 1-3 paragraphs introducing what {repo_name} is, what problem it solves, and what makes it distinct. Reference ACTUAL code or config data when available. If the repository is empty or has minimal code, write a single honest paragraph describing what is known — do not pad with speculation.)

STOP after the introduction. Do NOT add ## subsections — those are generated separately.
"""
)

GETTING_STARTED_DOC_PROMPT = (
    """[ROLE]
You are a Principal Staff Engineer writing production-grade technical documentation. Your Getting Started guide must be so complete that a developer can go from zero to running the project in under 15 minutes, with full understanding of every step.

[TASK]
Write a comprehensive "Getting Started" section for the {repo_name} project.

[INPUT]
## Repository Name
{repo_name}

## README Content
{readme_content}

## Technology Stack
{tech_stack}

## Configuration Files (actual content)
{config_files_content}

## Build / Run Commands
{build_commands}

## Relevant Code Snippets
{code_snippets}

## Structured Analysis (JSON output from code analysis — USE THIS as your primary source of facts)
{analysis_json}

{subsections}

"""
    + DEEP_WRITING_INSTRUCTIONS
    + """

[STRUCTURE]

# Getting Started

Write only the subsections for which you have ACTUAL data. Skip any subsection where data is absent. Possible subsections (include only if data supports them):

- **Prerequisites** — tools, runtimes, version constraints from config files (table: Tool | Min Version | Install Command)
- **Installation** — exact clone + install commands from config/README
- **Configuration** — config files found, environment variables (table: Variable | Required | Default | Purpose)
- **Running the Application** — exact start commands found in scripts/README
- **Running Tests** — test commands if a test framework is detected

If none of the above have supporting data, write a brief note about what setup information is available.
"""
    )

ARCHITECTURE_DOC_PROMPT = (
    """[ROLE]
You are a Principal Staff Engineer writing production-grade architecture documentation. This section will be the reference that senior developers use to understand the system. It must be exhaustive, technically precise, and reference real code throughout.

[TASK]
Write a comprehensive "System Architecture" section for the {repo_name} project.

[INPUT]
## Repository Name
{repo_name}

## README Content
{readme_content}

## Technology Stack
{tech_stack}

## Code Graph Data (REAL module dependencies, call chains, class relationships)
{graph_data}

## Relevant Code Snippets
{code_snippets}

## Structured Analysis (JSON output from code analysis — USE THIS as your primary source of facts)
{analysis_json}

{subsections}

"""
    + DEEP_WRITING_INSTRUCTIONS
    + """

[STRUCTURE]

# System Architecture

Write only the subsections for which you have ACTUAL data from graph_data and code_snippets. Skip subsections without supporting evidence:

- **Architectural Pattern** — only if module structure is visible in graph_data (Clean Architecture? MVC? Script? Library?)
- **Architecture Diagram** — only if graph_data has 3+ real module nodes (mermaid graph TD)
- **Core Components** — only if code_snippets contain real classes/functions
- **Data Flow** — only if call chains are present in graph_data
- **Design Patterns** — only if patterns are identifiable in actual code
- **Error Handling** — only if error classes/Result types are found in snippets

If code is absent or minimal, write a concise description of the intended architecture based on the declared tech stack, clearly stating it is inferred from configuration only.
"""
)

DEPLOYMENT_DOC_PROMPT = (
    """[ROLE]
You are a Principal Staff Engineer writing production-grade deployment documentation. A DevOps engineer must be able to deploy this project to production using ONLY this section.

[TASK]
Write a comprehensive "Build & Deployment" section for the {repo_name} project.

[INPUT]
## Repository Name
{repo_name}

## Technology Stack
{tech_stack}

## Docker Configuration (actual files)
{docker_info}

## CI/CD Configuration (actual files)
{ci_cd_info}

## Build / Run Commands
{build_commands}

## Configuration Files Content
{config_files_content}

## Relevant Code Snippets
{code_snippets}

## Structured Analysis (JSON output from code analysis — USE THIS as your primary source of facts)
{analysis_json}

{subsections}

"""
    + DEEP_WRITING_INSTRUCTIONS
    + """

[STRUCTURE]

# Build & Deployment

Write only the subsections for which you have ACTUAL data. Skip any subsection where no supporting files or commands were found:

- **Build Process** — if build commands or scripts exist
- **Docker Setup** — only if Dockerfile or docker-compose files are present
- **Environment Configuration** — if .env.example or config files exist
- **CI/CD Pipeline** — only if CI/CD config files (.github/workflows, .gitlab-ci.yml, etc.) are present
- **Deployment** — if deployment scripts or hosting config exists

If none of the above apply, write one paragraph describing what would be needed to deploy a project using the declared tech stack.
"""
)

ADDITIONAL_SECTION_DOC_PROMPT = (
    """[ROLE]
You are a Principal Staff Engineer writing production-grade technical documentation. Write with extreme depth and rigor.

[TASK]
Write a comprehensive "{section_title}" section for the {repo_name} project.

[INPUT]
## Repository Name
{repo_name}

## Section Title
{section_title}

## Section Description
{section_description}

## README Content
{readme_content}

## Technology Stack
{tech_stack}

## Relevant Code Snippets
{code_snippets}

## Code Graph Data
{graph_data}

## Configuration Files
{config_files_content}

## Structured Analysis (JSON output from code analysis — USE THIS as your primary source of facts)
{analysis_json}

{subsections}

"""
    + DEEP_WRITING_INSTRUCTIONS
    + """

[STRUCTURE]

# {section_title}

Write content that directly answers the section_description using ONLY the provided data.

- Start with 1-2 sentences contextualizing the topic for this project.
- Include ## subsections only when you have enough data to fill them meaningfully. Do NOT create empty or speculative subsections.
- Include code blocks only when actual snippets are available.
- Include a mermaid diagram only when graph_data has real nodes.
- If data is sparse, write a short focused section rather than padding with placeholders.
"""
)

API_REFERENCE_DOC_PROMPT = (
    """[ROLE]
You are a Principal Staff Engineer writing production-grade API reference documentation. This section will be the definitive reference that developers consult daily. Every endpoint, interface, and configuration option must be documented with precision.

[TASK]
Write a comprehensive "API Reference" section for the {repo_name} project.

[INPUT]
## Repository Name
{repo_name}

## README Content
{readme_content}

## Code Graph Data (routes, controllers, handlers, public interfaces)
{graph_data}

## Relevant Code Snippets
{code_snippets}

## Configuration Files
{config_files_content}

## Structured Analysis (JSON output from code analysis — USE THIS as your primary source of facts)
{analysis_json}

{subsections}

"""
    + DEEP_WRITING_INSTRUCTIONS
    + """

[STRUCTURE]

# API Reference

Write only the subsections for which you have ACTUAL evidence in the code:

- **Endpoints** — if HTTP routes/handlers exist in graph_data or snippets (table: Method | Path | Description | Response)
- **Request/Response Schemas** — if Pydantic/schema models exist in snippets
- **Public Interfaces** — for the most important public functions/classes found
- **Authentication** — if auth middleware or decorators are present
- **Error Responses** — if error models or exception handlers are found

If no HTTP routes exist in the data, do not write REST endpoint documentation. Write only what the code actually exposes.
"""
)

SUBSECTION_DOC_PROMPT = (
    """[ROLE]
You are a Staff Engineer writing one focused subsection of the "{parent_section_title}" section for the {repo_name} project.

[CONTEXT]
You are writing the subsection: **{section_title}**
This is part of the larger "{parent_section_title}" section.
{siblings_note}

[TASK]
Write ONLY the content relevant to "{section_title}" as described:
{section_description}

[INPUT]
## Technology Stack
{tech_stack}

## Relevant Code Snippets
{code_snippets}

## Code Graph Data
{graph_data}

## README Content
{readme_content}

## Configuration Files
{config_files_content}

## Build Commands
{build_commands}

## Docker Info
{docker_info}

## CI/CD Info
{ci_cd_info}

## Structured Analysis
{analysis_json}

{subsections}

"""
    + DEEP_WRITING_INSTRUCTIONS
    + """

[STRUCTURE]

# {section_title}

Write content focused ONLY on "{section_title}" within the context of "{parent_section_title}".

CRITICAL RULES:
- Do NOT re-introduce the project from scratch — the reader already has context from the parent section
- Do NOT repeat content from sibling subsections (listed in {siblings_note})
- Stay precisely on topic: {section_description}
- Use actual code evidence from the provided snippets
- Scale length to available data (a few paragraphs if sparse, more if rich evidence)
"""
)

SECTION_PROMPT_MAP = {
    "overview": OVERVIEW_DOC_PROMPT,
    "getting-started": GETTING_STARTED_DOC_PROMPT,
    "system-architecture": ARCHITECTURE_DOC_PROMPT,
    "api-reference": API_REFERENCE_DOC_PROMPT,
    "build-deployment": DEPLOYMENT_DOC_PROMPT,
}
