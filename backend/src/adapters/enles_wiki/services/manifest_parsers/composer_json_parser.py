import json
import logging

from src.app.enles_wiki.services.manifest_parser import ManifestParser
from src.domain.manifest import ManifestResult

logger = logging.getLogger(__name__)

_PHP_FRAMEWORKS = {"laravel/framework", "symfony/symfony", "slim/slim", "yiisoft/yii2"}


class ComposerJsonParser(ManifestParser):
    filename = "composer.json"
    language = "php"

    def parse(self, content: str) -> ManifestResult:
        try:
            data = json.loads(content)
        except json.JSONDecodeError:
            logger.warning("Failed to parse composer.json")
            return ManifestResult(language=self.language, source_file=self.filename)

        frameworks: list[str] = []
        libraries: list[str] = []
        dev_libraries: list[str] = []

        for pkg in data.get("require", {}).keys():
            if pkg == "php":
                continue
            low = pkg.lower()
            if low in _PHP_FRAMEWORKS:
                frameworks.append(low.split("/")[0])
            else:
                libraries.append(low)

        dev_libraries = list(data.get("require-dev", {}).keys())
        php_version = data.get("require", {}).get("php", None)

        return ManifestResult(
            language=self.language,
            source_file=self.filename,
            frameworks=frameworks,
            libraries=libraries,
            dev_libraries=dev_libraries,
            version=php_version,
            package_manager="composer",
        )
