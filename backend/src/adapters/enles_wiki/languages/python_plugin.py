import logging

from src.app.enles_wiki.language_plugin import LanguagePlugin, LanguageConfig

logger = logging.getLogger(__name__)


class PythonPlugin(LanguagePlugin):
    """Language plugin for Python files (.py)."""

    @property
    def config(self) -> LanguageConfig:
        return LanguageConfig(
            extensions=[".py"],
            class_types=["class_definition"],
            func_types=["function_definition"],
            import_types=["import_statement", "import_from_statement"],
            call_type="call",
        )

    def extract_docstring(self, node, content_bytes: bytes, ext: str) -> str:
        """Extract Python docstring from function/class body.

        Looks for the first expression statement containing a string literal
        as the body's first child.

        Args:
            node: Tree-sitter AST node
            content_bytes: Raw file content bytes
            ext: File extension

        Returns:
            Extracted docstring or empty string
        """
        body_node = node.child_by_field_name("body")
        if not body_node or body_node.child_count == 0:
            return ""

        first_stmt = body_node.children[0]
        if first_stmt.type != "expression_statement":
            return ""

        expr = first_stmt.children[0] if first_stmt.child_count > 0 else None
        if not expr or expr.type != "string":
            return ""

        raw = content_bytes[expr.start_byte : expr.end_byte].decode("utf-8").strip()
        if raw.startswith('"""') or raw.startswith("'''"):
            return raw[3:-3].strip()
        if raw.startswith('"') or raw.startswith("'"):
            return raw[1:-1].strip()

        return ""
