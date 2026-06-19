import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.app.enles_wiki.language_plugin import LanguagePlugin, LanguageConfig
from src.adapters.enles_wiki.languages import (
    PLUGIN_REGISTRY,
    get_plugin_for_extension,
    get_all_supported_extensions,
)
from src.adapters.enles_wiki.languages.python_plugin import PythonPlugin
from src.adapters.enles_wiki.languages.js_ts_plugin import JsTsPlugin
from src.adapters.enles_wiki.languages.java_plugin import JavaPlugin
from src.adapters.enles_wiki.languages.go_plugin import GoPlugin
from src.adapters.enles_wiki.languages.csharp_plugin import CSharpPlugin
from src.adapters.enles_wiki.languages.rust_plugin import RustPlugin


class TestPluginRegistry:
    def test_all_plugins_registered(self):
        assert len(PLUGIN_REGISTRY) == 6

    def test_plugin_types(self):
        types = [type(p) for p in PLUGIN_REGISTRY]
        assert PythonPlugin in types
        assert JsTsPlugin in types
        assert JavaPlugin in types
        assert GoPlugin in types
        assert CSharpPlugin in types
        assert RustPlugin in types

    def test_get_plugin_for_extension_python(self):
        plugin = get_plugin_for_extension(".py")
        assert isinstance(plugin, PythonPlugin)

    def test_get_plugin_for_extension_js(self):
        assert isinstance(get_plugin_for_extension(".js"), JsTsPlugin)
        assert isinstance(get_plugin_for_extension(".jsx"), JsTsPlugin)
        assert isinstance(get_plugin_for_extension(".ts"), JsTsPlugin)
        assert isinstance(get_plugin_for_extension(".tsx"), JsTsPlugin)

    def test_get_plugin_for_extension_java(self):
        assert isinstance(get_plugin_for_extension(".java"), JavaPlugin)

    def test_get_plugin_for_extension_go(self):
        assert isinstance(get_plugin_for_extension(".go"), GoPlugin)

    def test_get_plugin_for_extension_csharp(self):
        assert isinstance(get_plugin_for_extension(".cs"), CSharpPlugin)

    def test_get_plugin_for_extension_rust(self):
        assert isinstance(get_plugin_for_extension(".rs"), RustPlugin)

    def test_get_plugin_for_unknown_returns_none(self):
        assert get_plugin_for_extension(".xyz") is None
        assert get_plugin_for_extension(".txt") is None

    def test_get_all_supported_extensions(self):
        ext_map = get_all_supported_extensions()
        assert ".py" in ext_map
        assert ".js" in ext_map
        assert ".ts" in ext_map
        assert ".java" in ext_map
        assert ".go" in ext_map
        assert ".cs" in ext_map
        assert ".rs" in ext_map
        assert len(ext_map) == 9  # .py + .js .jsx .ts .tsx + .java + .go + .cs + .rs


class TestPythonPlugin:
    def setup_method(self):
        self.plugin = PythonPlugin()

    def test_config_extensions(self):
        assert self.plugin.config.extensions == [".py"]

    def test_config_class_types(self):
        assert "class_definition" in self.plugin.config.class_types

    def test_config_func_types(self):
        assert "function_definition" in self.plugin.config.func_types

    def test_config_import_types(self):
        assert "import_statement" in self.plugin.config.import_types
        assert "import_from_statement" in self.plugin.config.import_types

    def test_config_call_type(self):
        assert self.plugin.config.call_type == "call"

    def test_is_method_start(self):
        assert self.plugin._is_method_start("def foo():")
        assert self.plugin._is_method_start("async def bar():")
        assert not self.plugin._is_method_start("x = 1")


class TestJsTsPlugin:
    def setup_method(self):
        self.plugin = JsTsPlugin()

    def test_config_extensions(self):
        assert set(self.plugin.config.extensions) == {".js", ".jsx", ".ts", ".tsx"}

    def test_config_func_types(self):
        assert "function_declaration" in self.plugin.config.func_types
        assert "method_definition" in self.plugin.config.func_types
        assert "arrow_function" in self.plugin.config.func_types

    def test_config_arrow_function_type(self):
        assert self.plugin.config.arrow_function_type == "arrow_function"

    def test_config_variable_declarator(self):
        assert self.plugin.config.variable_declarator_type == "variable_declarator"

    def test_is_method_start(self):
        assert self.plugin._is_method_start("function foo() {")
        assert self.plugin._is_method_start("async function bar() {")
        assert self.plugin._is_method_start("  add(a, b) {")


class TestJavaPlugin:
    def setup_method(self):
        self.plugin = JavaPlugin()

    def test_config_extensions(self):
        assert self.plugin.config.extensions == [".java"]

    def test_config_class_types(self):
        assert "class_declaration" in self.plugin.config.class_types

    def test_config_func_types(self):
        assert "method_declaration" in self.plugin.config.func_types

    def test_config_call_type(self):
        assert self.plugin.config.call_type == "method_invocation"

    def test_is_method_start(self):
        assert self.plugin._is_method_start("public void doSomething() {")
        assert self.plugin._is_method_start("private String name;")
        assert not self.plugin._is_method_start("int x = 1;")


class TestGoPlugin:
    def setup_method(self):
        self.plugin = GoPlugin()

    def test_config_extensions(self):
        assert self.plugin.config.extensions == [".go"]

    def test_config_class_types(self):
        assert "type_declaration" in self.plugin.config.class_types

    def test_config_func_types(self):
        assert "function_declaration" in self.plugin.config.func_types
        assert "method_declaration" in self.plugin.config.func_types

    def test_is_method_start(self):
        assert self.plugin._is_method_start("func main() {")
        assert not self.plugin._is_method_start("var x int")


class TestCSharpPlugin:
    def setup_method(self):
        self.plugin = CSharpPlugin()

    def test_config_extensions(self):
        assert self.plugin.config.extensions == [".cs"]

    def test_config_class_types(self):
        assert "class_declaration" in self.plugin.config.class_types
        assert "struct_declaration" in self.plugin.config.class_types
        assert "interface_declaration" in self.plugin.config.class_types

    def test_config_func_types(self):
        assert "method_declaration" in self.plugin.config.func_types
        assert "constructor_declaration" in self.plugin.config.func_types

    def test_config_call_type(self):
        assert self.plugin.config.call_type == "invocation_expression"

    def test_config_import_types(self):
        assert "using_directive" in self.plugin.config.import_types

    def test_is_method_start(self):
        assert self.plugin._is_method_start("public void DoWork() {")
        assert self.plugin._is_method_start("private int count;")
        assert self.plugin._is_method_start("internal bool IsValid() {")
        assert not self.plugin._is_method_start("var x = 1;")


class TestRustPlugin:
    def setup_method(self):
        self.plugin = RustPlugin()

    def test_config_extensions(self):
        assert self.plugin.config.extensions == [".rs"]

    def test_config_class_types(self):
        assert "struct_item" in self.plugin.config.class_types
        assert "enum_item" in self.plugin.config.class_types
        assert "trait_item" in self.plugin.config.class_types

    def test_config_func_types(self):
        assert "function_item" in self.plugin.config.func_types

    def test_config_import_types(self):
        assert "use_declaration" in self.plugin.config.import_types

    def test_is_method_start(self):
        assert self.plugin._is_method_start("fn main() {")
        assert self.plugin._is_method_start("pub fn new() {")
        assert self.plugin._is_method_start("async fn fetch() {")
        assert self.plugin._is_method_start("pub async fn get() {")
        assert not self.plugin._is_method_start("let x = 1;")


class TestLanguageConfigDataclass:
    def test_defaults(self):
        config = LanguageConfig(
            extensions=[".py"],
            class_types=["class"],
            func_types=["func"],
            import_types=["import"],
        )
        assert config.call_type == "call"
        assert config.arrow_function_type is None
        assert config.variable_declarator_type is None

    def test_custom_values(self):
        config = LanguageConfig(
            extensions=[".java"],
            class_types=["class_declaration"],
            func_types=["method_declaration"],
            import_types=["import_declaration"],
            call_type="method_invocation",
        )
        assert config.call_type == "method_invocation"
