from src.adapters.enles_wiki.agents.team.mermaid_sanitizer import sanitize_mermaid


def test_quotes_leading_slash_path_label():
    """The confirmed bug: O[/tmp/...] is parsed as a parallelogram and fails.

    The leading-slash label must be wrapped in quotes so Mermaid treats it as
    literal node text.
    """
    src = "graph TD\n    O[/tmp/boss_alarm_state.json]"
    out = sanitize_mermaid(src)
    assert 'O["/tmp/boss_alarm_state.json"]' in out


def test_leaves_genuine_parallelogram_untouched():
    """[/text/] is a real shape; must not be altered."""
    src = "graph TD\n    ext[/GitHub API/]"
    assert sanitize_mermaid(src) == src


def test_leaves_plain_rectangle_untouched():
    src = "graph TD\n    A[Receive query]"
    assert sanitize_mermaid(src) == src


def test_leaves_already_quoted_label_untouched():
    src = 'graph TD\n    O["/tmp/x.json"]'
    assert sanitize_mermaid(src) == src


def test_leaves_cylinder_untouched():
    src = "graph TD\n    db[(Qdrant)]"
    assert sanitize_mermaid(src) == src


def test_colons_and_commas_are_not_touched():
    """Evidence showed colons/commas inside [] parse fine; do not over-quote."""
    src = "graph TD\n    G[Configuration: A, B, C]"
    assert sanitize_mermaid(src) == src


def test_does_not_touch_non_flowchart_diagrams():
    """Only flowchart/graph use [] node syntax; leave others alone."""
    src = "sequenceDiagram\n    A->>B: msg [/note/]"
    assert sanitize_mermaid(src) == src


def test_handles_multiple_path_labels():
    src = "graph LR\n    A[/var/log/app.log]\n    B[/etc/config.yaml]"
    out = sanitize_mermaid(src)
    assert 'A["/var/log/app.log"]' in out
    assert 'B["/etc/config.yaml"]' in out


def test_none_and_empty_safe():
    assert sanitize_mermaid("") == ""
    assert sanitize_mermaid(None) is None
