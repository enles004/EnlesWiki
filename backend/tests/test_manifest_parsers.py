from src.domain.manifest import ManifestResult


def test_manifest_result_defaults():
    r = ManifestResult(language="python", source_file="pyproject.toml")
    assert r.language == "python"
    assert r.frameworks == []
    assert r.libraries == []
    assert r.dev_libraries == []
    assert r.version is None
    assert r.build_tool == ""
    assert r.package_manager == ""
    assert r.scripts == {}
    assert r.entry_points == []
    assert r.metadata == {}
    assert r.source_file == "pyproject.toml"


def test_manifest_result_full():
    r = ManifestResult(
        language="python",
        frameworks=["fastapi"],
        libraries=["requests", "numpy"],
        dev_libraries=["pytest"],
        version="3.11",
        build_tool="poetry",
        package_manager="pip",
        scripts={"start": "uvicorn main:app"},
        entry_points=["main.py"],
        metadata={"python_requires": ">=3.10"},
        source_file="pyproject.toml",
    )
    assert r.frameworks == ["fastapi"]
    assert r.libraries == ["requests", "numpy"]
    assert r.dev_libraries == ["pytest"]
    assert r.version == "3.11"
    assert r.build_tool == "poetry"
    assert r.scripts["start"] == "uvicorn main:app"


import json
import os

from src.adapters.enles_wiki.services.manifest_parsers.package_json_parser import (
    PackageJsonParser,
)

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "fixtures")


def _read_fixture(name):
    with open(os.path.join(FIXTURES_DIR, name)) as f:
        return f.read()


class TestPackageJsonParser:
    def test_detects_nextjs(self):
        content = _read_fixture("package_next.json")
        parser = PackageJsonParser()
        result = parser.parse(content)
        assert result.language in ("javascript", "typescript")
        assert "nextjs" in result.frameworks
        assert "react" in result.frameworks
        assert "axios" in result.libraries
        assert "lodash" in result.libraries
        assert "jest" in result.dev_libraries
        assert result.build_tool == "npm"
        assert "start" in result.scripts

    def test_detects_react_only(self):
        content = _read_fixture("package_react.json")
        parser = PackageJsonParser()
        result = parser.parse(content)
        assert "react" in result.frameworks
        assert result.frameworks.count("react") == 1

    def test_can_parse(self):
        parser = PackageJsonParser()
        assert parser.can_parse("package.json")
        assert parser.can_parse("frontend/package.json")
        assert not parser.can_parse("go.mod")

    def test_empty_dependencies(self):
        content = json.dumps(
            {"name": "empty", "dependencies": {}, "devDependencies": {}}
        )
        parser = PackageJsonParser()
        result = parser.parse(content)
        assert result.frameworks == []
        assert result.libraries == []

    def test_yarn_lockfile_indicates_yarn(self):
        parser = PackageJsonParser()
        result = parser.parse('{"name": "x", "dependencies": {}}', lockfile="yarn.lock")
        assert result.package_manager == "yarn"

    def test_pnpm_lockfile(self):
        parser = PackageJsonParser()
        result = parser.parse(
            '{"name": "x", "dependencies": {}}', lockfile="pnpm-lock.yaml"
        )
        assert result.package_manager == "pnpm"


from src.adapters.enles_wiki.services.manifest_parsers.pyproject_toml_parser import (
    PyprojectTomlParser,
)


class TestPyprojectTomlParser:
    def test_detects_poetry_fastapi(self):
        content = _read_fixture("pyproject_poetry.toml")
        parser = PyprojectTomlParser()
        result = parser.parse(content)
        assert result.language == "python"
        assert "fastapi" in result.frameworks
        assert "requests" in result.libraries
        assert "numpy" in result.libraries
        assert "pytest" in result.dev_libraries
        assert result.build_tool == "poetry"
        assert "start" in result.scripts

    def test_can_parse(self):
        parser = PyprojectTomlParser()
        assert parser.can_parse("pyproject.toml")
        assert not parser.can_parse("requirements.txt")

    def test_empty_toml(self):
        parser = PyprojectTomlParser()
        result = parser.parse("")
        assert result.language == "python"
        assert result.frameworks == []


from src.adapters.enles_wiki.services.manifest_parsers.requirements_txt_parser import (
    RequirementsTxtParser,
)
from src.adapters.enles_wiki.services.manifest_parsers.go_mod_parser import GoModParser
from src.adapters.enles_wiki.services.manifest_parsers.cargo_toml_parser import (
    CargoTomlParser,
)
from src.adapters.enles_wiki.services.manifest_parsers.pom_xml_parser import (
    PomXmlParser,
)
from src.adapters.enles_wiki.services.manifest_parsers.csproj_parser import CsprojParser


class TestRequirementsTxtParser:
    def test_parse_requirements(self):
        content = _read_fixture("requirements.txt")
        parser = RequirementsTxtParser()
        result = parser.parse(content)
        assert result.language == "python"
        assert "fastapi" in result.frameworks
        assert "celery" in result.frameworks
        assert "requests" in result.libraries
        assert "numpy" in result.libraries
        assert result.package_manager == "pip"

    def test_can_parse(self):
        parser = RequirementsTxtParser()
        assert parser.can_parse("requirements.txt")
        assert not parser.can_parse("package.json")

    def test_empty(self):
        parser = RequirementsTxtParser()
        result = parser.parse("")
        assert result.frameworks == []
        assert result.libraries == []


class TestGoModParser:
    def test_parse_gomod(self):
        content = _read_fixture("go.mod")
        parser = GoModParser()
        result = parser.parse(content)
        assert result.language == "go"
        assert "gin" in result.frameworks
        assert result.version == "1.21"
        assert "gorm" in result.libraries

    def test_can_parse(self):
        parser = GoModParser()
        assert parser.can_parse("go.mod")
        assert not parser.can_parse("go.sum")

    def test_no_dependencies(self):
        parser = GoModParser()
        result = parser.parse("module example.com/test\n\ngo 1.20\n")
        assert result.language == "go"
        assert result.frameworks == []


class TestCargoTomlParser:
    def test_parse_cargo(self):
        content = _read_fixture("Cargo.toml")
        parser = CargoTomlParser()
        result = parser.parse(content)
        assert result.language == "rust"
        assert "actix-web" in result.frameworks
        assert "tokio" in result.libraries
        assert result.version == "2021"

    def test_can_parse(self):
        parser = CargoTomlParser()
        assert parser.can_parse("Cargo.toml")
        assert not parser.can_parse("Cargo.lock")


class TestPomXmlParser:
    def test_parse_pom(self):
        content = _read_fixture("pom.xml")
        parser = PomXmlParser()
        result = parser.parse(content)
        assert result.language == "java"
        assert "spring-boot" in result.frameworks
        assert "guava" in result.libraries
        assert "junit" in result.dev_libraries

    def test_can_parse(self):
        parser = PomXmlParser()
        assert parser.can_parse("pom.xml")
        assert not parser.can_parse("build.gradle")


class TestCsprojParser:
    def test_parse_csproj(self):
        content = _read_fixture("sample.csproj")
        parser = CsprojParser()
        result = parser.parse(content)
        assert result.language == "csharp"
        assert result.version == "net8.0"
        assert "microsoft.entityframeworkcore" in result.libraries

    def test_can_parse(self):
        parser = CsprojParser()
        assert parser.can_parse("MyProject.csproj")
        assert parser.can_parse("src/App.csproj")
        assert not parser.can_parse("pom.xml")
