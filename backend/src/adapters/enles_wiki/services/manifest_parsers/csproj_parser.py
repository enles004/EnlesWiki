import logging
import xml.etree.ElementTree as ET

from src.app.enles_wiki.services.manifest_parser import ManifestParser
from src.domain.manifest import ManifestResult

logger = logging.getLogger(__name__)


class CsprojParser(ManifestParser):
    filename = ".csproj"
    language = "csharp"

    def parse(self, content: str) -> ManifestResult:
        try:
            root = ET.fromstring(content)
        except ET.ParseError:
            logger.warning("Failed to parse .csproj file")
            return ManifestResult(language=self.language, source_file=self.filename)

        target_framework = ""
        pkg_groups = root.findall(".//PackageReference")
        libraries = []
        dev_libraries = []

        tf_elem = root.find(".//TargetFramework")
        if tf_elem is not None and tf_elem.text:
            target_framework = tf_elem.text.strip()

        for pkg in pkg_groups:
            include = pkg.get("Include", "").lower()
            if not include:
                continue
            if "xunit" in include or "nunit" in include or "mstest" in include:
                dev_libraries.append(include)
            else:
                libraries.append(include)

        return ManifestResult(
            language=self.language,
            source_file=self.filename,
            libraries=libraries,
            dev_libraries=dev_libraries,
            version=target_framework,
            build_tool="msbuild",
            package_manager="nuget",
        )

    def can_parse(self, filename: str) -> bool:
        basename = filename.rsplit("/", 1)[-1] if "/" in filename else filename
        return basename.endswith(".csproj")
