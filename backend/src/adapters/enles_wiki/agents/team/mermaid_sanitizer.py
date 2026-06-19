"""Deterministic sanitizer for LLM-generated Mermaid diagrams.

LLMs frequently emit flowchart node labels that contain a leading filesystem
path or URL slash, e.g. ``O[/tmp/state.json]``. Mermaid reads ``[/`` as the
opening of a parallelogram shape (``[/text/]``) and, finding no closing ``/]``,
raises a lexical error that breaks the whole diagram. The fix is to wrap such a
label in double quotes so Mermaid treats it as literal text.

Scope is intentionally narrow — only the proven failure mode (a label starting
with ``/`` or ``\\`` that is not a genuine parallelogram/trapezoid shape) is
rewritten. Colons, commas and other punctuation inside ``[...]`` parse fine and
are deliberately left untouched to avoid corrupting valid diagrams.
"""

import re

# Matches `[<slash><inner>]` where inner contains no closing bracket/newline.
# The leading char is `/` or `\` — the case that collides with shape syntax.
_SLASH_LABEL = re.compile(r"\[([/\\][^\]\n]*)\]")

# Diagram types that use `[...]` node syntax. Others (sequence, class, ER,
# state) must not be touched.
_FLOWCHART_STARTS = ("flowchart", "graph")


def _quote_slash_labels(code: str) -> str:
    def repl(match: re.Match) -> str:
        inner = match.group(1)
        # Genuine shapes: parallelogram [/text/] or trapezoid [/text\] close
        # with `/]` or `\]`, so the inner text ends with `/` or `\`.
        if inner.endswith("/") or inner.endswith("\\"):
            return match.group(0)
        if '"' in inner:  # already quoted / contains quotes — leave alone
            return match.group(0)
        return f'["{inner}"]'

    return _SLASH_LABEL.sub(repl, code)


def sanitize_mermaid(code):
    """Return Mermaid code with unsafe path-like node labels quoted.

    Args:
        code: Raw Mermaid diagram source (or None).

    Returns:
        Sanitized Mermaid source. None/empty inputs are returned unchanged.
    """
    if not code:
        return code
    if code.lstrip().startswith(_FLOWCHART_STARTS):
        return _quote_slash_labels(code)
    return code
