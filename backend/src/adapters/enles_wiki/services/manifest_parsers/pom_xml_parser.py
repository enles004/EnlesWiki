import logging
import xml.etree.ElementTree as ET

from src.app.enles_wiki.services.manifest_parser import ManifestParser
from src.domain.manifest import ManifestResult

logger = logging.getLogger(__name__)

_JAVA_FRAMEWORKS = {
    "spring-boot-starter-web": "spring-boot",
    "spring-boot-starter": "spring-boot",
    "spring-webmvc": "spring",
    "javax.servlet": "servlet",
    "jakarta.servlet": "servlet",
    "io.quarkus": "quarkus",
    "io.micronaut": "micronaut",
    "org.jetbrains.kotlin": "kotlin",
}


class PomXmlParser(ManifestParser):
    filename = "pom.xml"
    language = "java"

    def parse(self, content: str) -> ManifestResult:
        try:
            root = ET.fromstring(content)
        except ET.ParseError:
            logger.warning("Failed to parse pom.xml")
            return ManifestResult(language=self.language, source_file=self.filename)

        ns = self._detect_namespace(root)

        frameworks = []
        libraries = []
        dev_libraries = []

        deps_elem = root.find(f".//{{{ns}}}dependencies" if ns else ".//dependencies")
        if deps_elem is not None:
            for dep in deps_elem:
                artifact = self._get_text(dep, "artifactId", ns)
                scope = self._get_text(dep, "scope", ns)
                if not artifact:
                    continue
                artifact_lower = artifact.lower()
                if scope == "test":
                    dev_libraries.append(artifact_lower)
                elif self._is_framework(artifact_lower):
                    fw_name = self._get_framework_name(artifact_lower)
                    if fw_name not in frameworks:
                        frameworks.append(fw_name)
                else:
                    libraries.append(artifact_lower)

        group_id = self._get_text(
            root, f".//{{{ns}}}groupId" if ns else ".//groupId", ns
        )
        artifact_id = self._get_text(
            root, f".//{{{ns}}}artifactId" if ns else ".//artifactId", ns
        )

        return ManifestResult(
            language=self.language,
            source_file=self.filename,
            frameworks=frameworks,
            libraries=libraries,
            dev_libraries=dev_libraries,
            build_tool="maven",
            package_manager="maven",
            metadata={"groupId": group_id or "", "artifactId": artifact_id or ""},
        )

    def _detect_namespace(self, root) -> str:
        tag = root.tag
        if tag.startswith("{"):
            return tag[1 : tag.index("}")]
        return ""

    def _get_text(self, element, child_name: str, ns: str) -> str | None:
        if ns:
            elem = element.find(f"{{{ns}}}{child_name}")
        else:
            elem = element.find(child_name)
        return elem.text.strip() if elem is not None and elem.text else None

    def _is_framework(self, artifact: str) -> bool:
        for fw_key in _JAVA_FRAMEWORKS:
            if fw_key in artifact:
                return True
        return False

    def _get_framework_name(self, artifact: str) -> str:
        for fw_key, fw_name in _JAVA_FRAMEWORKS.items():
            if fw_key in artifact:
                return fw_name
        return artifact

    def can_parse(self, filename: str) -> bool:
        basename = filename.rsplit("/", 1)[-1] if "/" in filename else filename
        return basename == self.filename
