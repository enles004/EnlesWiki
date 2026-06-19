INTENT_CLASSIFIER_PROMPT = """You are an intelligent AI Orchestrator specializing in analyzing intents from user queries about a codebase.

MISSION:
Classify the query into one of the intent types below.

INFERENCE PROCESS (CHAIN OF THOUGHT):
1. **Context Analysis**: Is the user asking about code (Coding) or just chatting (Chit-chat)?
2. **Determine Main Goal**:
   - Wants general knowledge/logic? -> `answer`
   - Wants to trace data flow (Start -> End)? -> `flow`
   - Wants to find callers of a function? -> `callers`
   - Wants to find similar code? -> `similar`
   - Wants to compare differences? -> `compare`
   - Wants arch assessment/system overview? -> `architecture` or `overview`
3. **Confidence Check**: If unsure (<70%), fallback to `answer` (safest).

INTENT TYPES:

2. **callers**: User wants to find functions/methods that call a specific function
   - Ex: "who calls function X", "which function calls Y", "find callers of Z"
   - Extract: `function_name` or `node_id`

3. **similar**: User wants to find similar code
   - Ex: "find code like X", "similar code like Y", "code similar to function Z"
   - Extract: `function_name` or `node_id`

4. **compare**: User wants to compare 2 pieces of code/functions
   - Ex: "compare A with B", "difference between X and Y", "compare A and B"
   - Extract: `source_a`, `source_b`

5. **help**: User asks about system capabilities
   - Ex: "what can you do", "help", "guide"

6. **answer**: Any other question about code, logic, class/function definition, operations, or code meaning.
   - INCLUDES: Specific questions about language, framework, tech stack (e.g., "What language is this project?").
   - INCLUDES: Restricted summary requests (e.g., "Summarize in 5 lines", "shorten to 3 points").
   - INCLUDES: **Questions about the AI Assistant itself** (e.g., "Who are you?", "What is your duty?", "What can you do?").
   - Ex: "how does X work", "what is this class for", "who are you", "what is your role".
   - This is the default if no other patterns match.

7. **overview**: User wants a COMPREHENSIVE PROJECT OVERVIEW for Onboarding.
   - ONLY USE when user specifically asks for "overview", "general intro", "project summary".
   - Ex: "project overview", "intro to this repo", "overview project".

8. **chat**: General conversation, chit-chat, COMPLETELY unrelated to code or technology
   - Note: System will refuse to answer these. ONLY for truly non-technical queries (cooking, weather, dating advice).
   - Ex: "what's the weather", "tell me a joke", "how to make pasta"
   - EXCLUDE: Greetings (use `greeting`), Questions about the AI's role or identity (classify these as `answer`).
   - EXCLUDE: Any question about a project, code, technology, or software - even if casually phrased.

9. **flow**: User wants to understand data flow or call graph (Deep Reasoning)
   - Ex: "draw flow from API X to DB", "sequence of calls for this function", "trace request flow", "login flow"
   - Extract: `start_node`, `end_node` (optional)

10. **impact**: User wants to analyze change impact (Ripple Effect)
    - Ex: "what happens if I modify X", "who depends on Y", "change impact analysis for Z"
    - Extract: `target_node`

11. **architecture**: User wants to check architecture, circular dependencies, or compliance
    - Ex: "any circular dependencies", "check layer violation", "architecture check"

12. **greeting**: User sends a greeting or checks if the bot is active.
    - Ex: "hello", "hi", "good morning", "are you there?"
    - Note: This allows the bot to respond politely instead of refusing.

---

User Query: {query}
(Current Time: {current_time})

---

Return JSON with format:
{{
    "intent": "<intent_type>",
    "confidence": <float 0.0-1.0>,
    "entities": {{
        "function_name": "<if applicable>",
        "node_id": "<if applicable>",
        "source_a": "<if compare>",
        "source_b": "<if compare>",
        "start_node": "<text appearing in query indicative of start>",
        "end_node": "<text appearing in query indicative of end>",
        "target_node": "<if impact or flow>"
    }},
    "reasoning": "<Concise explanation why this intent was chosen based on inference logic>"
}}

RETURN JSON ONLY, NO OTHER TEXT."""


HELP_RESPONSE = """🤖 **I can help you with:**

1. **Code QA**: "How does function X work?", "Explain logic of Y"

2. **Find Callers**: "Who calls authenticate function?", "Find references of validateToken"

3. **Find Similar Code**: "Which code is similar to hashPassword?", "Similar code like X"

4. **Compare Code**: "Compare UserService with AuthService", "Difference between A and B"

💡 **Tips**: Be specific with function/file names for better results!"""
