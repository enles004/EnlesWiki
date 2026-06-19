from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class LanguageConfig:
    """Configuration for a language plugin.

    Attributes:
        extensions: File extensions this plugin handles
        class_types: AST node types that represent classes
        func_types: AST node types that represent functions
        import_types: AST node types that represent imports
        call_type: AST node type that represents function calls
        docstring_types: Mapping of node type to docstring extraction method
    """

    extensions: list[str]
    class_types: list[str]
    func_types: list[str]
    import_types: list[str]
    call_type: str = "call"
    arrow_function_type: str | None = None
    variable_declarator_type: str | None = None


class LanguagePlugin(ABC):
    """Base class for language-specific Tree-sitter extraction logic.

    Each language plugin defines how to extract docstrings,
    decorators, imports, and other language-specific constructs
    from AST nodes.
    """

    @property
    @abstractmethod
    def config(self) -> LanguageConfig:
        """Return language configuration."""
        pass

    @abstractmethod
    def extract_docstring(self, node, content_bytes: bytes, ext: str) -> str:
        """Extract docstring from a node.

        Args:
            node: Tree-sitter AST node
            content_bytes: Raw file content bytes
            ext: File extension

        Returns:
            Extracted docstring or empty string
        """
        pass

    def extract_decorators(self, node, content_bytes: bytes) -> list[str]:
        """Extract decorators from a node.

        Args:
            node: Tree-sitter AST node
            content_bytes: Raw file content bytes

        Returns:
            List of decorator strings
        """
        decorators = []
        for child in node.children:
            if child.type == "decorator":
                dec_text = content_bytes[child.start_byte : child.end_byte].decode(
                    "utf-8"
                )
                decorators.append(dec_text.strip())
        return decorators

    def extract_parameters(self, node, content_bytes: bytes) -> str:
        """Extract function parameters from a node.

        Args:
            node: Tree-sitter AST node
            content_bytes: Raw file content bytes

        Returns:
            Parameter string or empty string
        """
        params_node = node.child_by_field_name("parameters")
        if params_node:
            return content_bytes[params_node.start_byte : params_node.end_byte].decode(
                "utf-8"
            )
        return ""

    def extract_return_type(self, node, content_bytes: bytes) -> str:
        """Extract return type annotation from a node.

        Args:
            node: Tree-sitter AST node
            content_bytes: Raw file content bytes

        Returns:
            Return type string or empty string
        """
        return_type_node = node.child_by_field_name("return_type")
        if return_type_node:
            return content_bytes[
                return_type_node.start_byte : return_type_node.end_byte
            ].decode("utf-8")
        return ""

    def extract_imports(self, root_node, content_bytes: bytes) -> list[str]:
        """Extract import statements from the root node.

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
                imports.append(import_text.strip())
        return imports

    def resolve_name(self, node, content_bytes: bytes) -> str | None:
        """Resolve the name of a symbol node.

        Handles special cases like arrow functions assigned to variables.

        Args:
            node: Tree-sitter AST node
            content_bytes: Raw file content bytes

        Returns:
            Name string or None
        """
        name_node = node.child_by_field_name("name")

        if not name_node and node.type == self.config.arrow_function_type:
            parent = node.parent
            if parent and parent.type == self.config.variable_declarator_type:
                name_node = parent.child_by_field_name("name")

        if name_node:
            return content_bytes[name_node.start_byte : name_node.end_byte].decode(
                "utf-8"
            )
        return None

    def get_class_signature(self, class_content: str) -> str:
        """Extract class signature (up to first method definition).

        Args:
            class_content: Full class source code

        Returns:
            Signature portion of the class
        """
        lines = class_content.split("\n")
        signature_lines = []
        in_docstring = False
        docstring_char = None

        for line in lines:
            stripped = line.strip()
            if not in_docstring:
                if stripped.startswith('"""') or stripped.startswith("'''"):
                    docstring_char = stripped[:3]
                    in_docstring = True
                    signature_lines.append(line)
                    if stripped.count(docstring_char) >= 2:
                        in_docstring = False
                elif self._is_method_start(stripped):
                    break
                else:
                    signature_lines.append(line)
            else:
                signature_lines.append(line)
                if docstring_char and docstring_char in stripped:
                    in_docstring = False

        return "\n".join(signature_lines)

    def _is_method_start(self, stripped_line: str) -> bool:
        """Check if a line starts a method definition.

        Args:
            stripped_line: Stripped source line

        Returns:
            True if line starts a method
        """
        return stripped_line.startswith("def ") or stripped_line.startswith(
            "async def "
        )
