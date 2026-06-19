import logging
import os
import asyncio

import aiofiles
import tree_sitter_javascript as ts_javascript
import tree_sitter_python as ts_python
import tree_sitter_typescript as ts_typescript
import tree_sitter_java as ts_java
import tree_sitter_go as ts_go
import tree_sitter_c_sharp as ts_csharp
import tree_sitter_rust as ts_rust
from tree_sitter import Language, Parser

from libs.result import Result, Return, Error
from src.app.enles_wiki.tree_sitter import TreeSitter
from src.app.enles_wiki.language_plugin import LanguagePlugin
from src.adapters.enles_wiki.languages import get_plugin_for_extension

logger = logging.getLogger(__name__)


class TreeSitterClient(TreeSitter):
    """Tree-sitter based code parser using dynamic language plugins.

    Instead of hardcoding language-specific logic, this client delegates
    to LanguagePlugin instances registered in the plugin registry.
    Adding a new language only requires creating a new plugin class.
    """

    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

    def __init__(self, max_file_size: int = None):
        self._lang_map = {
            ".py": ts_python,
            ".js": ts_javascript,
            ".jsx": ts_javascript,
            ".ts": ts_typescript.language_typescript,
            ".tsx": ts_typescript.language_tsx,
            ".java": ts_java,
            ".go": ts_go,
            ".cs": ts_csharp,
            ".rs": ts_rust,
        }
        self._parsers = {}
        self._max_file_size = max_file_size or self.MAX_FILE_SIZE
        self._stats = {"files_processed": 0, "files_skipped": 0, "errors": 0}

    async def get_document_symbols(
        self, file_path: str, max_chunk_chars: int = 4000
    ) -> list[dict]:
        """Parse a file and extract all code symbols using language plugins.

        Args:
            file_path: Absolute path to the source file
            max_chunk_chars: Max characters before truncating class bodies

        Returns:
            List of symbol dicts with name, type, content, etc.
        """
        try:
            file_size = os.path.getsize(file_path)
            if file_size > self._max_file_size:
                logger.warning(
                    f"File too large ({file_size / 1024 / 1024:.1f}MB > "
                    f"{self._max_file_size / 1024 / 1024:.1f}MB): {file_path}"
                )
                self._stats["files_skipped"] += 1
                return []
        except OSError as e:
            logger.error(f"Cannot check file size: {file_path}: {e}")
            self._stats["errors"] += 1
            return []

        _, ext = os.path.splitext(file_path)
        plugin = get_plugin_for_extension(ext)
        if not plugin:
            return []

        parser_result = await self._get_parser(ext)
        if parser_result.is_err():
            self._stats["errors"] += 1
            return []
        parser = parser_result.ok_value

        try:
            async with aiofiles.open(file_path, "rb") as f:
                content = await f.read()
        except OSError as e:
            logger.error(f"Cannot read file: {file_path}: {e}")
            self._stats["errors"] += 1
            return []

        self._stats["files_processed"] += 1

        def _parse_sync():
            tree = parser.parse(content)
            cfg = plugin.config
            symbols_sync = []

            file_imports_sync = plugin.extract_imports(tree.root_node, content)

            def traverse(node, current_symbol=None, parent_context=None):
                new_symbol = current_symbol
                new_parent_context = parent_context

                if node.type in cfg.class_types or node.type in cfg.func_types:
                    name = plugin.resolve_name(node, content)

                    if name:
                        raw_content = content[node.start_byte : node.end_byte].decode(
                            "utf-8"
                        )

                        docstring = plugin.extract_docstring(node, content, ext)
                        decorators = plugin.extract_decorators(node, content)
                        parameters = (
                            plugin.extract_parameters(node, content)
                            if node.type in cfg.func_types
                            else ""
                        )
                        return_type = (
                            plugin.extract_return_type(node, content)
                            if node.type in cfg.func_types
                            else ""
                        )

                        chunk_type = "class" if node.type in cfg.class_types else "function"
                        if parent_context and parent_context.get("type") in cfg.class_types:
                            chunk_type = "method"

                        symbol_info = {
                            "name": name,
                            "type": node.type,
                            "chunk_type": chunk_type,
                            "start_line": node.start_point[0] + 1,
                            "end_line": node.end_point[0] + 1,
                            "content": (
                                plugin.get_class_signature(raw_content)
                                if node.type in cfg.class_types
                                and len(raw_content) > max_chunk_chars
                                else raw_content
                            ),
                            "calls": [],
                            "is_chunk": False,
                            "docstring": docstring,
                            "decorators": decorators,
                            "parameters": parameters,
                            "return_type": return_type,
                            "imports": file_imports_sync,
                            "parent_context": (
                                parent_context.get("name") if parent_context else None
                            ),
                        }
                        if node.type in cfg.class_types:
                            symbol_info["base_classes"] = self._extract_base_classes(
                                node, content
                            )
                        else:
                            symbol_info["base_classes"] = []
                        symbols_sync.append(symbol_info)
                        new_symbol = symbol_info

                        if node.type in cfg.class_types:
                            new_parent_context = {"name": name, "type": node.type}

                if node.type == cfg.call_type and current_symbol is not None:
                    function_node = node.child_by_field_name("function")
                    if function_node:
                        call_name = content[
                            function_node.start_byte : function_node.end_byte
                        ].decode("utf-8")
                        if call_name not in current_symbol["calls"]:
                            current_symbol["calls"].append(call_name)

                for child in node.children:
                    traverse(child, new_symbol, new_parent_context)

            traverse(tree.root_node)
            return symbols_sync, file_imports_sync

        loop = asyncio.get_running_loop()
        symbols, file_imports = await loop.run_in_executor(None, _parse_sync)

        try:
            file_content_decoded = content.decode("utf-8")
            file_lines = file_content_decoded.splitlines()
            file_symbol = {
                "name": os.path.basename(file_path),
                "type": "module",
                "chunk_type": "file",
                "start_line": 1,
                "end_line": len(file_lines),
                "content": file_content_decoded[:16000],
                "calls": [],
                "is_chunk": False,
                "docstring": "",
                "decorators": [],
                "parameters": "",
                "return_type": "",
                "imports": file_imports,
                "parent_context": None,
                "base_classes": []
            }
            symbols.insert(0, file_symbol)
        except Exception as e:
            logger.warning(f"Could not create file chunk for {file_path}: {e}")

        return symbols

    async def get_references(
        self, file_path: str, line: int, character: int
    ) -> list[dict]:
        """Not implemented."""
        pass

    def get_stats(self) -> dict:
        """Return parsing statistics."""
        return self._stats.copy()

    def cleanup(self):
        """Clean up cached parsers and reset stats."""
        self._parsers.clear()
        self._stats = {"files_processed": 0, "files_skipped": 0, "errors": 0}

    def _extract_base_classes(self, node, content_bytes: bytes) -> list[str]:
        base_classes = []
        for child in node.children:
            if child.type == "argument_list":
                for arg in child.children:
                    if arg.type in ("identifier", "type_identifier", "name"):
                        name = (
                            content_bytes[arg.start_byte : arg.end_byte]
                            .decode("utf-8")
                            .strip()
                        )
                        if name:
                            base_classes.append(name)
            elif child.type in ("heritage_clause", "class_heritage"):
                for hc_child in child.children:
                    if hc_child.type in ("identifier", "type_identifier", "name"):
                        name = (
                            content_bytes[hc_child.start_byte : hc_child.end_byte]
                            .decode("utf-8")
                            .strip()
                        )
                        if name:
                            base_classes.append(name)
                    elif hc_child.type == "extends_clause":
                        for ec in hc_child.children:
                            if ec.type in (
                                "identifier",
                                "type_identifier",
                                "name",
                            ):
                                name = (
                                    content_bytes[ec.start_byte : ec.end_byte]
                                    .decode("utf-8")
                                    .strip()
                                )
                                if name:
                                    base_classes.append(name)
                    elif hc_child.type == "implements_clause":
                        for ic in hc_child.children:
                            if ic.type in (
                                "identifier",
                                "type_identifier",
                                "name",
                            ):
                                name = (
                                    content_bytes[ic.start_byte : ic.end_byte]
                                    .decode("utf-8")
                                    .strip()
                                )
                                if name:
                                    base_classes.append(name)
        return base_classes

    async def _get_parser(self, file_extension: str) -> Result[Parser, Error]:
        """Get or create a parser for the given file extension.

        Args:
            file_extension: File extension including dot

        Returns:
            Result containing Parser or Error
        """
        if file_extension not in self._parsers:
            lang_module = self._lang_map.get(file_extension)
            if not lang_module:
                return Return.err(
                    Error(
                        code="unsupported_extension",
                        message=f"Unsupported extension: {file_extension}",
                    )
                )

            if hasattr(lang_module, "language"):
                lang = Language(lang_module.language())
            elif callable(lang_module):
                lang = Language(lang_module())
            else:
                return Return.err(
                    Error(
                        code="invalid_language_module",
                        message=f"Language module for {file_extension} is not valid",
                    )
                )
            self._parsers[file_extension] = Parser(lang)
        return Return.ok(self._parsers[file_extension])

    def register_language(self, extension: str, lang_module, plugin: LanguagePlugin):
        """Register a new language dynamically at runtime.

        Args:
            extension: File extension including dot (e.g. '.go')
            lang_module: Tree-sitter language module
            plugin: LanguagePlugin instance for this language
        """
        from src.adapters.enles_wiki.languages import PLUGIN_REGISTRY

        self._lang_map[extension] = lang_module
        if plugin not in PLUGIN_REGISTRY:
            PLUGIN_REGISTRY.append(plugin)
        logger.info(f"Registered language plugin for {extension}")
