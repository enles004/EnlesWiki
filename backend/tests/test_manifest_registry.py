from src.adapters.enles_wiki.services.manifest_parsers.registry import (
    StandardManifestParserRegistry,
)
from src.adapters.enles_wiki.services.manifest_parsers.package_json_parser import (
    PackageJsonParser,
)
from src.adapters.enles_wiki.services.manifest_parsers.pyproject_toml_parser import (
    PyprojectTomlParser,
)
from src.adapters.enles_wiki.services.manifest_parsers.go_mod_parser import GoModParser


def _build_registry():
    registry = StandardManifestParserRegistry()
    registry.register(PackageJsonParser())
    registry.register(PyprojectTomlParser())
    registry.register(GoModParser())
    return registry


def test_parse_all_with_package_json():
    registry = _build_registry()
    results = registry.parse_all(
        {"package.json": '{"name":"x","dependencies":{"express":"^4.0.0"}}'}
    )
    assert len(results) == 1
    assert results[0].language in ("javascript", "typescript")
    assert "express" in results[0].frameworks


def test_parse_all_with_multiple_manifests():
    registry = _build_registry()
    files = {
        "package.json": '{"name":"x","dependencies":{}}',
        "go.mod": "module example.com\n\ngo 1.21\n",
    }
    results = registry.parse_all(files)
    assert len(results) == 2
    languages = {r.language for r in results}
    assert "go" in languages


def test_parse_all_ignores_unknown_files():
    registry = _build_registry()
    results = registry.parse_all({"README.md": "# Hello", "unknown.xyz": "data"})
    assert len(results) == 0


def test_register_and_find_parser():
    registry = StandardManifestParserRegistry()
    parser = PackageJsonParser()
    registry.register(parser)
    found = registry.find_parser("package.json")
    assert found is not None
    assert found.language == "javascript"
