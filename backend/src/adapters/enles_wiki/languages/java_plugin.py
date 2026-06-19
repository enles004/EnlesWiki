import logging

from src.app.enles_wiki.language_plugin import LanguagePlugin, LanguageConfig

logger = logging.getLogger(__name__)


class JavaPlugin(LanguagePlugin):
    """Language plugin for Java files (.java)."""

    @property
    def config(self) -> LanguageConfig:
        return LanguageConfig(
            extensions=[".java"],
            class_types=["class_declaration"],
            func_types=["method_declaration"],
            import_types=["import_declaration"],
            call_type="method_invocation",
        )

    def extract_docstring(self, node, content_bytes: bytes, ext: str) -> str:
        """Extract Javadoc comment preceding a node.

        Args:
            node: Tree-sitter AST node
            content_bytes: Raw file content bytes
            ext: File extension

        Returns:
            Extracted Javadoc content or empty string
        """
        prev = node.prev_sibling
        if not prev or prev.type != "block_comment":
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

    def extract_decorators(self, node, content_bytes: bytes) -> list[str]:
        """Extract Java annotations from modifiers.

        Args:
            node: Tree-sitter AST node
            content_bytes: Raw file content bytes

        Returns:
            List of annotation strings
        """
        annotations = []
        for child in node.children:
            if child.type == "modifiers":
                for mod_child in child.children:
                    if mod_child.type in ("marker_annotation", "annotation"):
                        text = content_bytes[
                            mod_child.start_byte : mod_child.end_byte
                        ].decode("utf-8")
                        annotations.append(text.strip())
        return annotations

    def extract_imports(self, root_node, content_bytes: bytes) -> list[str]:
        """Extract Java import declarations.

        Args:
            root_node: Tree-sitter root AST node
            content_bytes: Raw file content bytes

        Returns:
            List of import statement strings
        """
        imports = []
        for child in root_node.children:
            if child.type in self.config.import_types:
                import_text = content_bytes[child.start_byte : child.end_byte].decode(
                    "utf-8"
                )
                imports.append(import_text.rstrip(";").strip())
        return imports

    def _is_method_start(self, stripped_line: str) -> bool:
        """Check if a line starts a method definition in Java.

        Args:
            stripped_line: Stripped source line

        Returns:
            True if line starts a method
        """
        return (
            "void " in stripped_line
            or stripped_line.startswith("public ")
            or stripped_line.startswith("private ")
            or stripped_line.startswith("protected ")
        )
