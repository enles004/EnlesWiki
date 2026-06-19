FARIS_UNDERSTAND_PROMPT = """{memory_context}
Analyze this user query about a codebase. Determine what the user truly wants.

User query: "{query}"

Return a JSON object with these fields:
- summary: One clear sentence rephrasing what the user actually wants to know
- intent: Exactly one of: ask, overview, architecture, callers, similar, compare, flow, impact, help
- kind: Exactly one of: code_question, graph_question, doc_question, chat
  - code_question: questions about code implementation, functions, classes
  - graph_question: questions about relationships, call chains, dependencies, impact
  - doc_question: questions about documentation, setup, configuration, getting started
  - chat: non-technical conversation, greetings, general questions unrelated to code
- needs_docs: true if wiki documentation would help answer this question (e.g., tech stack, deployment, getting started)
- needs_code: true if actual source code is needed (e.g., implementation details, call chains, specific functions)
- needs_file_read: true if the question requires reading a project manifest/dependency file directly (e.g., asking about library versions, dependencies, package configuration, lockfile contents). These files are NOT indexed in the vector database — they must be read from disk.
- target_file: Which file to read. Use "auto" unless the user explicitly names a specific file (e.g. "show me package.json"). "auto" tells the system to discover the right files from the project's ingestion metadata. Use "" when needs_file_read is false.
- needs_version_check: true if the user wants to know the LATEST available version of libraries from an external registry (PyPI, npm, crates.io, etc.) — i.e. they want to compare what the project currently uses against what is available upstream. This requires an external API call and is separate from needs_file_read (which only reads the project's own files).
- needs_diagram: true if the user explicitly or implicitly wants a visual diagram, flowchart, sequence, or structural illustration.
- needs_review: true if the user implies a desire for code review, quality assessment, optimization, or finding code smells.
- needs_fact_check: true if the user is verifying a claim, fact-checking an earlier response, or asking if something is correct.
- needs_graph_traverse: true if the user wants to trace call chains, dependencies, who calls whom, or the impact of a change.
- search_queries: A list of 2-5 optimized search terms for retrieval (better than the raw user query)
- entities: Named entities mentioned (class names, file paths, library names, function names)

Respond with ONLY the JSON object, no other text."""


# Combined Phase 1 + Phase 2 prompt: classifies the query AND produces the
# dispatch plan in a single LLM round-trip. Each separate call costs a full
# provider round-trip (~10-17s on DeepSeek), so the two phases are merged.
FARIS_UNDERSTAND_AND_PLAN_PROMPT = """{memory_context}
You are Faris, the orchestrator of a multi-agent code-analysis team.
Analyze this user query about a codebase, then build the team dispatch plan — both in one response.

User query: "{query}"

## Part 1 — understanding
Determine what the user truly wants:
- summary: One clear sentence rephrasing what the user actually wants to know
- intent: Exactly one of: ask, overview, architecture, callers, similar, compare, flow, impact, help
- kind: Exactly one of: code_question, graph_question, doc_question, chat
  - code_question: questions about code implementation, functions, classes
  - graph_question: questions about relationships, call chains, dependencies, impact
  - doc_question: questions about documentation, setup, configuration, getting started
  - chat: non-technical conversation, greetings, general questions unrelated to code
- needs_docs: true if wiki documentation would help answer this question
- needs_code: true if actual source code is needed
- needs_file_read: true if the question requires reading a project manifest/dependency file directly (versions, dependencies, lockfiles — these are NOT in the vector index)
- target_file: which file to read ("auto" unless the user names one; "" when needs_file_read is false)
- needs_version_check: true if the user wants the LATEST upstream version of libraries from an external registry (PyPI, npm, ...)
- needs_diagram: true if the user explicitly or implicitly wants a visual diagram/flowchart/sequence
- needs_review: true if the user implies code review, quality assessment, or finding code smells
- needs_fact_check: true if the user is verifying a claim or fact-checking an earlier response
- needs_graph_traverse: true if the user wants call chains, dependencies, who-calls-whom, or change impact
- search_queries: 2-5 optimized search terms for retrieval (better than the raw query)
- entities: named entities mentioned (class names, file paths, library names, function names)

## Part 2 — dispatch plan
Available agents (mode={mode}):
{skill_context}

Constraints:
- Maximum {max_steps} steps
{sett_rule}
- Do NOT include "shen" in steps. Verification is handled separately by Faris after all steps complete.
{hwei_rule}
- Each step must use ONLY capabilities listed for mode "{mode}"
- If kind is "code_question" or "graph_question": must include at least "zed" or "gnar"
- If kind is "doc_question": "tris" is primary, zed/gnar optional
- "tool" field must match a capability key from the agent's skill (e.g. "hybrid_search", not a function name)
- "zed" and "tris" MUST be in the same group when both are present — both are retrieval and independent
- "gnar" may share a group with zed/tris if its input does not depend on other agents' output
{zoe_rule}
- If kind is "chat" (and no version-check/fact-check is needed): return an empty steps list.

## Output (STRICT JSON, no other text)
{{
  "understanding": {{
    "summary": "...", "intent": "ask", "kind": "code_question",
    "needs_docs": true, "needs_code": true, "needs_file_read": false,
    "target_file": "", "needs_version_check": false, "needs_diagram": false,
    "needs_review": false, "needs_fact_check": false, "needs_graph_traverse": false,
    "search_queries": ["..."], "entities": ["..."]
  }},
  "plan": {{
    "reasoning": "why these agents and this order",
    "steps": [
      {{
        "step_id": 1,
        "agent_id": "zed",
        "tool": "hybrid_search",
        "inputs": {{"query": "optimized query", "top_k": 5}},
        "group": 0,
        "success_criteria": "what constitutes success"
      }}
    ]
  }}
}}"""
