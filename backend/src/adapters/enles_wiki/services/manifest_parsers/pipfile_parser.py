import logging

from src.app.enles_wiki.services.manifest_parser import ManifestParser
from src.domain.manifest import ManifestResult

logger = logging.getLogger(__name__)

try:
    import tomllib
except ImportError:
    import tomli as tomllib  # type: ignore[no-redef]


class PipfileParser(ManifestParser):
    filename = "Pipfile"
    language = "python"

    def parse(self, content: str) -> ManifestResult:
        try:
            data = tomllib.loads(content)
        except Exception:
            logger.warning("Failed to parse Pipfile")
            return ManifestResult(language=self.language, source_file=self.filename)

        libraries = list(data.get("packages", {}).keys())
        dev_libraries = list(data.get("dev-packages", {}).keys())

        python_version = (
            data.get("requires", {}).get("python_version")
            or data.get("requires", {}).get("python_full_version")
        )

        return ManifestResult(
            language=self.language,
            source_file=self.filename,
            libraries=[lib for lib in libraries if lib != "python"],
            dev_libraries=dev_libraries,
            version=python_version,
            package_manager="pipenv",
        )
