import logging

from src.app.enles_wiki.language_plugin import LanguagePlugin, LanguageConfig

logger = logging.getLogger(__name__)


class GoPlugin(LanguagePlugin):
    """Language plugin for Go files (.go)."""

    @property
    def config(self) -> LanguageConfig:
        return LanguageConfig(
            extensions=[".go"],
            class_types=["type_declaration"],
            func_types=["function_declaration", "method_declaration"],
            import_types=["import_declaration"],
            call_type="call_expression",
        )

    def extract_docstring(self, node, content_bytes: bytes, ext: str) -> str:
        """Extract Go doc comment preceding a node.

        Go doc comments are regular comments (// or /* */) placed
        directly before a declaration.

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

        if prev.type == "comment":
            comment_text = (
                content_bytes[prev.start_byte : prev.end_byte].decode("utf-8").strip()
            )
            if comment_text.startswith("//"):
                lines = comment_text.split("\n")
                cleaned = [l.lstrip("/").strip() for l in lines]
                return "\n".join([l for l in cleaned if l])
            elif comment_text.startswith("/*"):
                lines = comment_text[2:-2].split("\n")
                return "\n".join(
                    [l.strip().lstrip("*").strip() for l in lines if l.strip()]
                )

        return ""

    def extract_imports(self, root_node, content_bytes: bytes) -> list[str]:
        """Extract Go import declarations.

        Args:
            root_node: Tree-sitter root AST node
            content_bytes: Raw file content bytes

        Returns:
            List of import paths
        """
        imports = []
        for child in root_node.children:
            if child.type in self.config.import_types:
                for spec in child.children:
                    if spec.type == "import_spec":
                        for lit in spec.children:
                            if lit.type == "interpreted_string_literal":
                                imp = (
                                    content_bytes[lit.start_byte : lit.end_byte]
                                    .decode("utf-8")
                                    .strip('"')
                                )
                                imports.append(imp)
                    elif spec.type == "import_spec_list":
                        for sub in spec.children:
                            if sub.type == "import_spec":
                                for lit in sub.children:
                                    if lit.type == "interpreted_string_literal":
                                        imp = (
                                            content_bytes[lit.start_byte : lit.end_byte]
                                            .decode("utf-8")
                                            .strip('"')
                                        )
                                        imports.append(imp)
        return imports

    def resolve_name(self, node, content_bytes: bytes) -> str | None:
        """Resolve the name of a Go symbol node.

        Handles both function names and method receiver names.

        Args:
            node: Tree-sitter AST node
            content_bytes: Raw file content bytes

        Returns:
            Name string or None
        """
        name_node = node.child_by_field_name("name")
        if name_node:
            return content_bytes[name_node.start_byte : name_node.end_byte].decode(
                "utf-8"
            )

        if node.type == "type_declaration":
            for child in node.children:
                if child.type == "type_spec":
                    name_node = child.child_by_field_name("name")
                    if name_node:
                        return content_bytes[
                            name_node.start_byte : name_node.end_byte
                        ].decode("utf-8")

        return None

    def _is_method_start(self, stripped_line: str) -> bool:
        """Check if a line starts a function in Go.

        Args:
            stripped_line: Stripped source line

        Returns:
            True if line starts a function
        """
        return stripped_line.startswith("func ")
