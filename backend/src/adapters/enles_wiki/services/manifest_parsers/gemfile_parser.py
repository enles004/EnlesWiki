import logging
import re

from src.app.enles_wiki.services.manifest_parser import ManifestParser
from src.domain.manifest import ManifestResult

logger = logging.getLogger(__name__)

_RUBY_FRAMEWORKS = {"rails", "sinatra", "hanami", "grape", "roda"}


class GemfileParser(ManifestParser):
    filename = "Gemfile"
    language = "ruby"

    def parse(self, content: str) -> ManifestResult:
        libraries: list[str] = []
        dev_libraries: list[str] = []
        frameworks: list[str] = []
        in_dev_group = False

        for line in content.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue

            # Track group blocks: group :development, :test do
            if re.match(r"^group\s+", stripped):
                groups = re.findall(r":(\w+)", stripped)
                in_dev_group = bool({"development", "test", "dev"} & set(groups))
                continue
            if stripped == "end":
                in_dev_group = False
                continue

            # gem 'name' or gem "name"
            m = re.match(r"""^gem\s+['"]([^'"]+)['"]""", stripped)
            if m:
                name = m.group(1).lower()
                if name in _RUBY_FRAMEWORKS:
                    frameworks.append(name)
                elif in_dev_group:
                    dev_libraries.append(name)
                else:
                    libraries.append(name)

        return ManifestResult(
            language=self.language,
            source_file=self.filename,
            frameworks=frameworks,
            libraries=libraries,
            dev_libraries=dev_libraries,
            package_manager="bundler",
        )
