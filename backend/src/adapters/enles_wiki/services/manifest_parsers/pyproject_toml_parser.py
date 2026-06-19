import logging

try:
    import tomllib
except ImportError:
    import tomli as tomllib

from src.app.enles_wiki.services.manifest_parser import ManifestParser
from src.domain.manifest import ManifestResult

logger = logging.getLogger(__name__)

_PYTHON_FRAMEWORKS = {
    "fastapi": "fastapi",
    "flask": "flask",
    "django": "django",
    "celery": "celery",
    "starlette": "starlette",
    "sanic": "sanic",
    "aiohttp": "aiohttp",
    "tornado": "tornado",
    "pyramid": "pyramid",
}


class PyprojectTomlParser(ManifestParser):
    filename = "pyproject.toml"
    language = "python"

    def parse(self, content: str) -> ManifestResult:
        try:
            data = tomllib.loads(content)
        except Exception:
            logger.warning("Failed to parse pyproject.toml")
            return ManifestResult(language=self.language, source_file=self.filename)

        frameworks = []
        libraries = []
        dev_libraries = []

        deps = self._extract_dependencies(data)
        dev_deps = self._extract_dev_dependencies(data)

        for dep_name in deps:
            name = (
                dep_name.lower()
                .split("[")[0]
                .split("==")[0]
                .split(">=")[0]
                .split("<")[0]
                .strip()
            )
            if name in _PYTHON_FRAMEWORKS:
                if _PYTHON_FRAMEWORKS[name] not in frameworks:
                    frameworks.append(_PYTHON_FRAMEWORKS[name])
            else:
                libraries.append(name)

        for dep_name in dev_deps:
            name = dep_name.lower().split("[")[0].split("==")[0].strip()
            dev_libraries.append(name)

        build_tool = self._detect_build_tool(data)
        scripts = self._extract_scripts(data)
        python_version = self._extract_python_version(data, deps)

        return ManifestResult(
            language=self.language,
            source_file=self.filename,
            frameworks=frameworks,
            libraries=libraries,
            dev_libraries=dev_libraries,
            version=python_version,
            build_tool=build_tool,
            package_manager="pip",
            scripts=scripts,
            metadata={"name": self._get_project_name(data)},
        )

    def _extract_dependencies(self, data: dict) -> list[str]:
        poetry_deps = data.get("tool", {}).get("poetry", {}).get("dependencies", {})
        if poetry_deps:
            return list(poetry_deps.keys())
        pep_deps = data.get("project", {}).get("dependencies", [])
        if pep_deps:
            return pep_deps
        return []

    def _extract_dev_dependencies(self, data: dict) -> list[str]:
        poetry_dev = (
            data.get("tool", {})
            .get("poetry", {})
            .get("group", {})
            .get("dev", {})
            .get("dependencies", {})
        )
        if poetry_dev:
            return list(poetry_dev.keys())
        poetry_dev_old = (
            data.get("tool", {}).get("poetry", {}).get("dev-dependencies", {})
        )
        if poetry_dev_old:
            return list(poetry_dev_old.keys())
        pep_optional = (
            data.get("project", {}).get("optional-dependencies", {}).get("dev", [])
        )
        if pep_optional:
            return pep_optional
        return []

    def _detect_build_tool(self, data: dict) -> str:
        build_system = data.get("build-system", {}).get("build-backend", "")
        if "poetry" in build_system:
            return "poetry"
        if "setuptools" in build_system:
            return "setuptools"
        if "flit" in build_system:
            return "flit"
        if "hatch" in build_system:
            return "hatch"
        if data.get("tool", {}).get("poetry"):
            return "poetry"
        if data.get("project"):
            return "setuptools"
        return "unknown"

    def _extract_scripts(self, data: dict) -> dict[str, str]:
        poetry_scripts = data.get("tool", {}).get("poetry", {}).get("scripts", {})
        if poetry_scripts:
            return poetry_scripts
        pep_scripts = data.get("project", {}).get("scripts", {})
        if pep_scripts:
            return pep_scripts
        return {}

    def _extract_python_version(self, data: dict, deps: list[str]) -> str | None:
        poetry_py = (
            data.get("tool", {})
            .get("poetry", {})
            .get("dependencies", {})
            .get("python", "")
        )
        if poetry_py:
            return poetry_py.replace("^", "").replace("~", "").replace(">=", "").strip()
        for d in deps:
            if "python" in d.lower():
                return None
        return None

    def _get_project_name(self, data: dict) -> str:
        poetry_name = data.get("tool", {}).get("poetry", {}).get("name", "")
        if poetry_name:
            return poetry_name
        return data.get("project", {}).get("name", "")

    def can_parse(self, filename: str) -> bool:
        basename = filename.rsplit("/", 1)[-1] if "/" in filename else filename
        return basename == self.filename
