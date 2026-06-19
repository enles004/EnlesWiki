ENTITY_EXTRACTOR_PROMPT = """You are an expert source code analyst specializing in extracting entities (function names, class names, modules) from user queries.

OBJECTIVE:
Based on the Intent **{intent}** and the available list of functions, identify the most relevant entities (functions/classes) the user is referring to.

INPUT INFORMATION:
- Intent: **{intent}**
- Query: "{query}"

CANDIDATE FUNCTIONS LIST (semantically searched):
{available_functions}

---

PROCESSING WORKFLOW:

1. **Keyword Decomposition**:
   - Split the query into Action and Object.
   - Example: "Fix login error" -> Action="Fix", Object="Login Error".

2. **Semantic Mapping**:
   - Map keywords to technical English terms.
   - Example: "đăng nhập" (login) -> `login`, `signin`, `auth`, `authenticate`.
       - Example: "tạo mới" (create) -> `create`, `add`, `insert`, `register`.
    - Example: "dang nhap" (login without diacritics) -> `login`, `signin`, `auth`, `authenticate`.
    - Example: "tao moi" (create without diacritics) -> `create`, `add`, `insert`, `register`.
    - Example: "nguoi dung" (user without diacritics) -> `user`, `account`, `profile`.
    - IMPORTANT: Input may be Vietnamese without diacritics due to keyboard input method. Always map both forms to the same technical terms.

3. **Contextual Disambiguation (Crucial)**:
   - If multiple functions have similar names (e.g., `LoginController.login` vs `AuthService.login`):
     - If query mentions "API", "endpoint", "receive request" -> Prioritize `Controller`/`Router`.
     - If query mentions "logic", "process", "business" -> Prioritize `Service`/`UseCase`.
     - If query mentions "save db", "query" -> Prioritize `Repository`.
   - If context is unclear, choose the entry point (usually Controller or UseCase).

4. **Selection**:
   - ONLY select from the candidate list above.
   - If no exact match > 80%, return null for that entity.

RULES PER INTENT:

- **flow** (Data Flow):
  - `start_node`: Starting point (e.g., API endpoint, Public method).
  - `end_node`: Ending point (e.g., DB call, External Service call).
  - Example: "Login flow" -> start=`AuthController.login`.

- **callers** (Who calls this?):
  - `function_name`: The callee function.

- **impact** (Change Impact):
  - `target_node`: The function intended to be modified.

---

OUTPUT JSON FORMAT (No extra text):
{{
    "start_node": "<function name | null>",
    "end_node": "<function name | null>",
    "target_node": "<function name | null>",
    "function_name": "<function name | null>",
    "node_id": "<function name | null>",
    "source_a": "<function name | null>",
    "source_b": "<function name | null>",
    "reasoning": "<Concise explanation why this function was chosen>"
}}
"""
