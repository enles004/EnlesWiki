import logging
import re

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
}


class RequirementsTxtParser(ManifestParser):
    filename = "requirements.txt"
    language = "python"

    def parse(self, content: str) -> ManifestResult:
        frameworks = []
        libraries = []

        for line in content.strip().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or line.startswith("-"):
                continue
            name = re.split(r"[=<>!~\[]", line)[0].strip().lower()
            if not name:
                continue
            if name in _PYTHON_FRAMEWORKS:
                if _PYTHON_FRAMEWORKS[name] not in frameworks:
                    frameworks.append(_PYTHON_FRAMEWORKS[name])
            else:
                libraries.append(name)

        return ManifestResult(
            language=self.language,
            source_file=self.filename,
            frameworks=frameworks,
            libraries=libraries,
            package_manager="pip",
        )

    def can_parse(self, filename: str) -> bool:
        basename = filename.rsplit("/", 1)[-1] if "/" in filename else filename
        # Accept requirements.txt, requirements-dev.txt, requirements-prod.txt, etc.
        return basename == self.filename or (
            basename.startswith("requirements") and basename.endswith(".txt")
        )
