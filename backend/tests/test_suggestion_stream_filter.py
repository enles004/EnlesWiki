import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.api.routes.chat.answer import (
    _SuggestionStreamFilter,
    _parse_suggested_questions,
)


def _run_through(chunks):
    f = _SuggestionStreamFilter()
    visible = ""
    for c in chunks:
        visible += f.feed(c)
    visible += f.flush()
    return visible, f.full_text


def test_suggestion_block_never_reaches_visible_stream():
    """The SUGGESTED_QUESTIONS block streamed inside the answer used to render
    in the chat bubble and then 'jump' out at done — it must be held back."""
    chunks = [
        "The `AuthService` validates tokens",
        " before checking permissions.\n\n",
        "## SUGGESTED_QUESTIONS\n",
        "1. How does `AuthService.verify_token()` handle expiry?\n",
        "2. Where is the refresh flow implemented?\n",
        "3. What happens on token reuse?\n",
    ]
    visible, full = _run_through(chunks)

    assert "SUGGESTED_QUESTIONS" not in visible
    assert "verify_token" not in visible.split("permissions.")[-1]
    assert visible.startswith("The `AuthService` validates tokens")
    # The raw text keeps the block so the route can parse the questions out.
    _, questions = _parse_suggested_questions(full)
    assert len(questions) == 3


def test_header_split_across_chunks_is_still_suppressed():
    chunks = ["Answer body.\n\n## SUGG", "ESTED_QUEST", "IONS\n1. Q one?\n2. Q two?\n"]
    visible, full = _run_through(chunks)
    assert "SUGGESTED_QUESTIONS" not in visible
    assert visible.rstrip() == "Answer body."
    _, questions = _parse_suggested_questions(full)
    assert questions == ["Q one?", "Q two?"]


def test_stream_without_suggestions_is_fully_released():
    chunks = ["Hello, ", "I can help with your ", "## Setup section questions."]
    visible, full = _run_through(chunks)
    assert visible == "Hello, I can help with your ## Setup section questions."
    assert visible == full


def test_markdown_headings_in_answer_are_not_swallowed():
    chunks = ["### 1. Summary\nBody text\n", "### 2. Deep Dive\nMore\n"]
    visible, _ = _run_through(chunks)
    assert "### 1. Summary" in visible
    assert "### 2. Deep Dive" in visible
