import logging

from src.app.enles_wiki.language_plugin import LanguagePlugin, LanguageConfig

logger = logging.getLogger(__name__)


class CSharpPlugin(LanguagePlugin):
    """Language plugin for C# files (.cs)."""

    @property
    def config(self) -> LanguageConfig:
        return LanguageConfig(
            extensions=[".cs"],
            class_types=[
                "class_declaration",
                "struct_declaration",
                "interface_declaration",
            ],
            func_types=["method_declaration", "constructor_declaration"],
            import_types=["using_directive"],
            call_type="invocation_expression",
        )

    def extract_docstring(self, node, content_bytes: bytes, ext: str) -> str:
        """Extract C# XML doc comment preceding a node.

        C# uses /// comments for XML documentation.

        Args:
            node: Tree-sitter AST node
            content_bytes: Raw file content bytes
            ext: File extension

        Returns:
            Extracted XML doc content or empty string
        """
        prev = node.prev_sibling
        if not prev:
            return ""

        if prev.type == "comment":
            comment_text = (
                content_bytes[prev.start_byte : prev.end_byte].decode("utf-8").strip()
            )
            if comment_text.startswith("///"):
                lines = comment_text.split("\n")
                cleaned = [l.lstrip("/").strip() for l in lines]
                return "\n".join([l for l in cleaned if l])
            elif comment_text.startswith("/**"):
                lines = comment_text[3:-2].split("\n")
                return "\n".join(
                    [l.strip().lstrip("*").strip() for l in lines if l.strip()]
                )

        return ""

    def extract_decorators(self, node, content_bytes: bytes) -> list[str]:
        """Extract C# attributes from a node.

        C# uses [Attribute] syntax for attributes.

        Args:
            node: Tree-sitter AST node
            content_bytes: Raw file content bytes

        Returns:
            List of attribute strings
        """
        attributes = []
        for child in node.children:
            if child.type == "attribute_list":
                text = content_bytes[child.start_byte : child.end_byte].decode("utf-8")
                attributes.append(text.strip())
        return attributes

    def extract_imports(self, root_node, content_bytes: bytes) -> list[str]:
        """Extract C# using directives.

        Args:
            root_node: Tree-sitter root AST node
            content_bytes: Raw file content bytes

        Returns:
            List of using directive strings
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
        """Check if a line starts a method in C#.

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
            or stripped_line.startswith("internal ")
        )
