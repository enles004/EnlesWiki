import logging
import re

from src.app.enles_wiki.services.manifest_parser import ManifestParser
from src.domain.manifest import ManifestResult

logger = logging.getLogger(__name__)

_GO_FRAMEWORKS = {
    "github.com/gin-gonic/gin": "gin",
    "github.com/go-chi/chi": "chi",
    "github.com/labstack/echo": "echo",
    "github.com/gofiber/fiber": "fiber",
    "github.com/gorilla/mux": "gorilla-mux",
    "github.com/gin-contrib": "gin",
}


class GoModParser(ManifestParser):
    filename = "go.mod"
    language = "go"

    def parse(self, content: str) -> ManifestResult:
        module_name = ""
        go_version = None
        dependencies = []

        for line in content.splitlines():
            line = line.strip()
            if line.startswith("module "):
                module_name = line.split("module", 1)[1].strip()
            elif line.startswith("go "):
                go_version = line.split("go", 1)[1].strip()
            elif re.match(r"^\w", line) and "\t" not in line and " " in line:
                parts = line.split()
                if len(parts) >= 2:
                    dependencies.append(parts[0])

        frameworks = []
        libraries = []

        for dep in dependencies:
            if dep in _GO_FRAMEWORKS:
                if _GO_FRAMEWORKS[dep] not in frameworks:
                    frameworks.append(_GO_FRAMEWORKS[dep])
            else:
                short_name = dep.split("/")[-1] if "/" in dep else dep
                libraries.append(short_name)

        return ManifestResult(
            language=self.language,
            source_file=self.filename,
            frameworks=frameworks,
            libraries=libraries,
            version=go_version,
            build_tool="go-modules",
            package_manager="go-modules",
            metadata={"module": module_name},
        )

    def can_parse(self, filename: str) -> bool:
        basename = filename.rsplit("/", 1)[-1] if "/" in filename else filename
        return basename == self.filename
