import configparser
import logging
import re

from src.app.enles_wiki.services.manifest_parser import ManifestParser
from src.domain.manifest import ManifestResult

logger = logging.getLogger(__name__)


class SetupCfgParser(ManifestParser):
    filename = "setup.cfg"
    language = "python"

    def parse(self, content: str) -> ManifestResult:
        cfg = configparser.ConfigParser()
        try:
            cfg.read_string(content)
        except Exception:
            logger.warning("Failed to parse setup.cfg")
            return ManifestResult(language=self.language, source_file=self.filename)

        libraries: list[str] = []
        dev_libraries: list[str] = []

        raw_deps = cfg.get("options", "install_requires", fallback="")
        for line in raw_deps.strip().splitlines():
            name = re.split(r"[=<>!~\[;\s]", line.strip())[0].strip().lower()
            if name:
                libraries.append(name)

        for section in cfg.sections():
            if section.startswith("options.extras_require"):
                raw = cfg.get(section, "", fallback="") or "\n".join(
                    f"{k} = {v}" for k, v in cfg.items(section)
                )
                for line in raw.strip().splitlines():
                    name = re.split(r"[=<>!~\[;\s]", line.strip())[0].strip().lower()
                    if name and "=" not in name:
                        dev_libraries.append(name)

        return ManifestResult(
            language=self.language,
            source_file=self.filename,
            libraries=libraries,
            dev_libraries=dev_libraries,
            package_manager="pip",
        )
