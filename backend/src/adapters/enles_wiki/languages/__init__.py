from src.app.enles_wiki.language_plugin import LanguagePlugin
from src.adapters.enles_wiki.languages.python_plugin import PythonPlugin
from src.adapters.enles_wiki.languages.js_ts_plugin import JsTsPlugin
from src.adapters.enles_wiki.languages.java_plugin import JavaPlugin
from src.adapters.enles_wiki.languages.go_plugin import GoPlugin
from src.adapters.enles_wiki.languages.csharp_plugin import CSharpPlugin
from src.adapters.enles_wiki.languages.rust_plugin import RustPlugin


PLUGIN_REGISTRY: list[LanguagePlugin] = [
    PythonPlugin(),
    JsTsPlugin(),
    JavaPlugin(),
    GoPlugin(),
    CSharpPlugin(),
    RustPlugin(),
]


def get_plugin_for_extension(ext: str) -> LanguagePlugin | None:
    """Find the plugin that handles the given file extension.

    Args:
        ext: File extension including dot (e.g. '.py')

    Returns:
        Matching LanguagePlugin or None
    """
    for plugin in PLUGIN_REGISTRY:
        if ext in plugin.config.extensions:
            return plugin
    return None


def get_all_supported_extensions() -> dict[str, LanguagePlugin]:
    """Return a mapping of extension -> plugin for all registered plugins.

    Returns:
        Dict mapping file extension to its plugin
    """
    result = {}
    for plugin in PLUGIN_REGISTRY:
        for ext in plugin.config.extensions:
            result[ext] = plugin
    return result
