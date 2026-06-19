from src.adapters.enles_wiki.project_detector import ProjectDetector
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


def test_detect_python_fastapi():
    registry = _build_registry()
    detector = ProjectDetector(registry=registry)
    files = {
        "pyproject.toml": '[tool.poetry]\nname="x"\n[tool.poetry.dependencies]\nfastapi="^0.104"\nrequests="^2.31"\n',
    }
    fp = detector.detect(files)
    assert fp.primary_language == "python"
    assert "fastapi" in fp.frameworks


def test_detect_multi_language():
    registry = _build_registry()
    detector = ProjectDetector(registry=registry)
    files = {
        "package.json": '{"name":"x","dependencies":{"express":"^4.0"}}',
        "go.mod": "module example.com\n\ngo 1.21\n",
    }
    fp = detector.detect(files)
    assert "go" in fp.languages
    assert "express" in fp.frameworks


def test_detect_empty():
    registry = _build_registry()
    detector = ProjectDetector(registry=registry)
    fp = detector.detect({})
    assert fp.primary_language == ""


def test_to_context_string():
    registry = _build_registry()
    detector = ProjectDetector(registry=registry)
    files = {
        "pyproject.toml": '[tool.poetry]\nname="x"\n[tool.poetry.dependencies]\nfastapi="^0.104"\n',
    }
    fp = detector.detect(files)
    ctx = fp.to_context_string()
    assert "python" in ctx
    assert "fastapi" in ctx
