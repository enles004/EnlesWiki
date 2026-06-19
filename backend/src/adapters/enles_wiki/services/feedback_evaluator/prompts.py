COMPLETENESS_PROMPT = """\
You are evaluating how completely an answer addresses the user's query.

**Query:** {query}

**Answer:** {answer}

**Context Chunks:**
{context_chunks}

Evaluate:
1. **completeness** (0.0-1.0): Fraction of the query's information needs that the answer addresses.
2. **issues**: A list of specific issues found (e.g., "missed error handling", "did not explain the auth flow", "ignored the database layer").

Output ONLY valid JSON with keys: "completeness", "issues".\
"""

FAST_EVAL_PROMPT = """\
You are evaluating an AI answer for a code question.

**Query:** {query}

**Answer:** {answer}

**Context Chunks:**
{context_chunks}

Evaluate:
1. **faithfulness** (0.0-1.0): Fraction of claims directly supported by the context.
2. **relevance** (0.0-1.0): How well the retrieved context matches the query.
3. **issues**: A list of specific issues (e.g., "hallucinated function name", "irrelevant context retrieved").

Output ONLY valid JSON with keys: "faithfulness", "relevance", "issues".\
"""

CORRECTION_GENERATION_PROMPT = """\
You are analyzing a failed AI answer and generating a correction.

**Original Query:** {query}

**Failed Answer:** {failed_answer}

**Error Analysis:** {error_analysis}

**Available Context:**
{context_chunks}

**User Feedback:** {user_feedback}

Generate:
1. **correct_answer**: A corrected answer that properly addresses the query using the available context.
2. **error_analysis**: Why the original answer failed.
3. **failure_type**: One of: "hallucination" (answer contradicts code), "missing_context" (relevant code not retrieved), "wrong_retrieval" (irrelevant code retrieved), "incomplete" (answer misses key aspects), "irrelevant" (answer off-topic).
4. **retrieval_gaps**: List of what should have been retrieved but wasn't.

Output ONLY valid JSON with keys: "correct_answer", "error_analysis", "failure_type", "retrieval_gaps".\
"""
