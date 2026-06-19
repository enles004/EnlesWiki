CONTEXT_PRECISION_PROMPT = """\
You are evaluating retrieved context for a user query.

**Query:** {query}

**Context Chunks:**
{context_chunks}

Evaluate each context chunk for relevance to the query and determine:
1. **context_precision** (0.0-1.0): Fraction of relevant chunks among retrieved chunks.
2. **context_recall** (0.0-1.0): Fraction of query information needs covered by the context.
3. **relevance_scores**: A list of floats (0.0-1.0), one per chunk, indicating relevance.
4. **coverage_gaps**: A list of strings describing information needs NOT covered by the context.

Output ONLY valid JSON with keys: "context_precision", "context_recall", "relevance_scores", "coverage_gaps".\
"""

FAITHFULNESS_PROMPT = """\
You are evaluating whether an answer is faithful to the provided context.

**Query:** {query}

**Context Chunks:**
{context_chunks}

**Answer:** {answer}

Evaluate:
1. **faithfulness** (0.0-1.0): Fraction of claims in the answer that are directly supported by the context.
2. **unsupported_claims**: A list of strings for claims in the answer NOT supported by the context.

Output ONLY valid JSON with keys: "faithfulness", "unsupported_claims".\
"""

ANSWER_RELEVANCY_PROMPT = """\
You are evaluating how relevant an answer is to the user's query.

**Query:** {query}

**Answer:** {answer}

Evaluate:
1. **answer_relevancy** (0.0-1.0): How directly and completely the answer addresses the query.

Output ONLY valid JSON with keys: "answer_relevancy".\
"""
