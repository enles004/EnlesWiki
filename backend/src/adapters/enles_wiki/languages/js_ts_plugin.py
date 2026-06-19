import logging

from src.app.enles_wiki.language_plugin import LanguagePlugin, LanguageConfig

logger = logging.getLogger(__name__)


class JsTsPlugin(LanguagePlugin):
    """Language plugin for JavaScript and TypeScript files (.js, .jsx, .ts, .tsx)."""

    @property
    def config(self) -> LanguageConfig:
        return LanguageConfig(
            extensions=[".js", ".jsx", ".ts", ".tsx"],
            class_types=["class_declaration"],
            func_types=[
                "function_declaration",
                "method_definition",
                "arrow_function",
            ],
            import_types=["import_statement"],
            call_type="call",
            arrow_function_type="arrow_function",
            variable_declarator_type="variable_declarator",
        )

    def extract_docstring(self, node, content_bytes: bytes, ext: str) -> str:
        """Extract JSDoc comment preceding a node.

        Looks for a comment node immediately before the current node
        that starts with '/**'.

        Args:
            node: Tree-sitter AST node
            content_bytes: Raw file content bytes
            ext: File extension

        Returns:
            Extracted JSDoc content or empty string
        """
        prev = node.prev_sibling
        if not prev or prev.type != "comment":
            return ""

        comment_text = (
            content_bytes[prev.start_byte : prev.end_byte].decode("utf-8").strip()
        )
        if not comment_text.startswith("/**"):
            return ""

        lines = [
            line.strip().lstrip("*").strip() for line in comment_text[3:-2].split("\n")
        ]
        return "\n".join([l for l in lines if l])

    def _is_method_start(self, stripped_line: str) -> bool:
        """Check if a line starts a method definition in JS/TS.

        Args:
            stripped_line: Stripped source line

        Returns:
            True if line starts a method
        """
        return (
            stripped_line.startswith("function ")
            or stripped_line.startswith("async function ")
            or "(" in stripped_line
        )
