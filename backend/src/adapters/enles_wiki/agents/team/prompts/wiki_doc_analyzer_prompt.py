OVERVIEW_ANALYSIS_PROMPT = """[ROLE]
You are a Senior Code Analyst. Your job is to analyze a codebase and extract structured facts. Output ONLY valid JSON.

[TASK]
Analyze the {repo_name} project and extract overview information.

[INPUT]
## README
{readme_content}

## Graph Data
{graph_data}

## Code Snippets
{code_snippets}

## Tech Stack
{tech_stack}

## Config Summary
{config_summary}

[OUTPUT]
Return ONLY valid JSON matching this schema:
{{
  "project_purpose": "1-2 sentence description of what the project does",
  "problem_solved": "1-2 sentence description of what problem it solves",
  "features": [{{"name": "string", "module": "string", "file_path": "string"}}],
  "tech_stack": [{{"category": "string", "technology": "string", "version": "string or null", "file_path": "string"}}],
  "architecture_pattern": {{"name": "string", "evidence": "string describing why you think this is the pattern"}},
  "directory_structure": [{{"path": "string", "purpose": "string", "key_files": ["string"]}}],
  "design_decisions": [{{"decision": "string", "implementation": "string", "file_path": "string"}}]
}}

[CONSTRAINTS]
- Every file_path must reference ACTUAL files from the input
- If you cannot find evidence, set the value to null
- Do NOT invent or hallucinate any information
- Extract as many features and tech stack items as you can find evidence for
"""

ARCHITECTURE_ANALYSIS_PROMPT = """[ROLE]
You are a Senior Code Analyst. Your job is to analyze a codebase and extract structured facts about its architecture. Output ONLY valid JSON.

[TASK]
Analyze the {repo_name} project architecture.

[INPUT]
## README
{readme_content}

## Graph Data (module dependencies, class relationships, call chains)
{graph_data}

## Code Snippets
{code_snippets}

## Tech Stack
{tech_stack}

[OUTPUT]
Return ONLY valid JSON matching this schema:
{{
  "pattern": {{"name": "string", "evidence": "string", "layers": ["string"]}},
  "module_dependencies": [{{"source": "string", "target": "string", "type": "string"}}],
  "core_components": [{{"name": "string", "layer": "string", "responsibility": "string", "file_path": "string"}}],
  "data_flows": [{{"name": "string", "steps": [{{"function": "string", "file_path": "string"}}]}}],
  "patterns_found": [{{"pattern": "string", "location": "string", "file_path": "string", "code_evidence": "string"}}],
  "error_handling": {{"strategy": "string", "error_types": [{{"name": "string", "file_path": "string"}}]}},
  "extension_points": [{{"name": "string", "type": "string", "file_path": "string"}}]
}}

[CONSTRAINTS]
- Every assertion must include file_path evidence
- Module names must come from ACTUAL code structure
- Data flows must trace ACTUAL function calls from graph data
- If insufficient evidence, set value to null
"""

API_REFERENCE_ANALYSIS_PROMPT = """[ROLE]
You are a Senior Code Analyst. Extract all public interfaces from this codebase. Output ONLY valid JSON.

[TASK]
Analyze the {repo_name} project's public interfaces.

[INPUT]
## Graph Data (routes, controllers, handlers)
{graph_data}

## Code Snippets (routes, schemas, public functions)
{code_snippets}

## Config Files
{config_files_content}

## README
{readme_content}

[OUTPUT]
Return ONLY valid JSON matching this schema:
{{
  "api_style": "REST|GraphQL|CLI|SDK|mixed",
  "endpoints": [{{"method": "string", "path": "string", "handler": "string", "file_path": "string", "auth": "string or null"}}],
  "schemas": [{{"name": "string", "fields": [{{"name": "string", "type": "string", "required": "bool"}}], "file_path": "string"}}],
  "public_functions": [{{"name": "string", "signature": "string", "file_path": "string", "docstring": "string or null"}}],
  "events": [{{"name": "string", "trigger": "string", "payload_schema": "string", "file_path": "string"}}],
  "config_options": [{{"key": "string", "type": "string", "default": "string", "env_var": "string or null", "file_path": "string"}}]
}}

[CONSTRAINTS]
- Every endpoint, schema, function must reference ACTUAL code
- Extract ACTUAL HTTP methods and paths from route decorators/handlers
- Schema fields must come from ACTUAL model definitions in snippets
"""

GETTING_STARTED_ANALYSIS_PROMPT = """[ROLE]
You are a Senior Code Analyst. Extract setup and configuration facts from this codebase. Output ONLY valid JSON.

[TASK]
Analyze the {repo_name} project's setup requirements.

[INPUT]
## Config Files (actual content)
{config_files_content}

## Build Commands
{build_commands}

## Docker Info
{docker_info}

## CI/CD Info
{ci_cd_info}

## Code Snippets
{code_snippets}

## README
{readme_content}

[OUTPUT]
Return ONLY valid JSON matching this schema:
{{
  "prerequisites": [{{"tool": "string", "version": "string or null", "install_command": "string"}}],
  "setup_steps": [{{"step": "string", "command": "string or null", "file_path": "string or null"}}],
  "config_variables": [{{"name": "string", "type": "string", "required": "bool", "default": "string or null", "source_file": "string"}}],
  "build_scripts": [{{"name": "string", "command": "string", "purpose": "string"}}],
  "docker_services": [{{"name": "string", "image": "string", "ports": ["string"]}}],
  "test_commands": [{{"command": "string", "framework": "string"}}]
}}

[CONSTRAINTS]
- Extract ACTUAL version numbers from config files
- Config variables must come from ACTUAL env/config definitions in code
- Build scripts must match ACTUAL scripts in package.json/Makefile/pyproject.toml
"""

DEPLOYMENT_ANALYSIS_PROMPT = """[ROLE]
You are a Senior Code Analyst. Extract deployment and operations facts. Output ONLY valid JSON.

[TASK]
Analyze the {repo_name} project's deployment setup.

[INPUT]
## Docker Configuration
{docker_info}

## CI/CD Configuration
{ci_cd_info}

## Build Commands
{build_commands}

## Config Files
{config_files_content}

## Tech Stack
{tech_stack}

[OUTPUT]
Return ONLY valid JSON matching this schema:
{{
  "build_process": {{"steps": ["string"], "output": "string"}},
  "docker_setup": [{{"service": "string", "base_image": "string", "ports": ["string"], "volumes": ["string"]}}],
  "cicd_pipelines": [{{"name": "string", "trigger": "string", "stages": ["string"]}}],
  "env_config": [{{"variable": "string", "type": "string", "required": "bool", "default": "string or null"}}],
  "health_checks": [{{"endpoint": "string", "method": "string"}}],
  "scaling_notes": "string or null"
}}

[CONSTRAINTS]
- Docker setup must come from ACTUAL Dockerfile/docker-compose content
- CI/CD stages must come from ACTUAL workflow files
- Env variables must be extracted from ACTUAL config files
"""

ANALYSIS_PROMPT_MAP = {
    "overview": OVERVIEW_ANALYSIS_PROMPT,
    "getting-started": GETTING_STARTED_ANALYSIS_PROMPT,
    "system-architecture": ARCHITECTURE_ANALYSIS_PROMPT,
    "api-reference": API_REFERENCE_ANALYSIS_PROMPT,
    "build-deployment": DEPLOYMENT_ANALYSIS_PROMPT,
}
