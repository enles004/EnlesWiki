import logging

from src.app.enles_wiki.language_plugin import LanguagePlugin, LanguageConfig

logger = logging.getLogger(__name__)


class RustPlugin(LanguagePlugin):
    """Language plugin for Rust files (.rs)."""

    @property
    def config(self) -> LanguageConfig:
        return LanguageConfig(
            extensions=[".rs"],
            class_types=["struct_item", "enum_item", "trait_item"],
            func_types=["function_item"],
            import_types=["use_declaration"],
            call_type="call_expression",
        )

    def extract_docstring(self, node, content_bytes: bytes, ext: str) -> str:
        """Extract Rust doc comment preceding a node.

        Rust uses /// for outer doc comments and //! for inner doc comments.

        Args:
            node: Tree-sitter AST node
            content_bytes: Raw file content bytes
            ext: File extension

        Returns:
            Extracted doc comment or empty string
        """
        prev = node.prev_sibling
        if not prev:
            return ""

        if prev.type == "line_comment" or prev.type == "comment":
            comment_text = (
                content_bytes[prev.start_byte : prev.end_byte].decode("utf-8").strip()
            )
            if comment_text.startswith("///"):
                lines = comment_text.split("\n")
                cleaned = [l.lstrip("/").strip() for l in lines]
                return "\n".join([l for l in cleaned if l])
            elif comment_text.startswith("//!"):
                lines = comment_text.split("\n")
                cleaned = [l.lstrip("/!").strip() for l in lines]
                return "\n".join([l for l in cleaned if l])
            elif comment_text.startswith("/*"):
                lines = comment_text[2:-2].split("\n")
                return "\n".join(
                    [l.strip().lstrip("*").strip() for l in lines if l.strip()]
                )

        return ""

    def extract_decorators(self, node, content_bytes: bytes) -> list[str]:
        """Extract Rust attributes from a node.

        Rust uses #[attribute] and #![attribute] syntax.

        Args:
            node: Tree-sitter AST node
            content_bytes: Raw file content bytes

        Returns:
            List of attribute strings
        """
        attributes = []
        for child in node.children:
            if child.type in ("attribute_item", "inner_attribute_item"):
                text = content_bytes[child.start_byte : child.end_byte].decode("utf-8")
                attributes.append(text.strip())
        return attributes

    def extract_imports(self, root_node, content_bytes: bytes) -> list[str]:
        """Extract Rust use declarations.

        Args:
            root_node: Tree-sitter root AST node
            content_bytes: Raw file content bytes

        Returns:
            List of use declaration strings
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
        """Check if a line starts a function in Rust.

        Args:
            stripped_line: Stripped source line

        Returns:
            True if line starts a function
        """
        return (
            stripped_line.startswith("fn ")
            or stripped_line.startswith("pub fn ")
            or stripped_line.startswith("pub(crate) fn ")
            or stripped_line.startswith("async fn ")
            or stripped_line.startswith("pub async fn ")
        )
