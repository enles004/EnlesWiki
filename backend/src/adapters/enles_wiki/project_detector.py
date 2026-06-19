import logging
import os
from collections import Counter

from src.app.enles_wiki.services.manifest_parser_registry import ManifestParserRegistry
from src.domain.project_fingerprint import ProjectFingerprint
from constants.ingestion import EXTENSION_TO_LANGUAGE

logger = logging.getLogger(__name__)

_EXTENSION_WEIGHTS = {
    ".py": 1.0,
    ".js": 0.9,
    ".ts": 1.0,
    ".jsx": 0.8,
    ".tsx": 1.0,
    ".java": 1.0,
    ".go": 1.0,
    ".cs": 1.0,
    ".rs": 1.0,
    ".rb": 0.9,
    ".php": 0.9,
    ".swift": 1.0,
    ".kt": 1.0,
    ".scala": 0.9,
    ".c": 0.8,
    ".cpp": 0.8,
    ".h": 0.6,
}


class ProjectDetector:
    def __init__(self, registry: ManifestParserRegistry):
        self._registry = registry

    def detect(self, files: dict[str, str]) -> ProjectFingerprint:
        if not files:
            return ProjectFingerprint()

        manifest_results = self._registry.parse_all(files)

        all_frameworks = []
        all_libraries = []
        all_dev_libs = []
        build_tools = {}
        package_managers = {}
        entry_points = []
        scripts = {}
        lang_set = set()

        dependency_files: list[str] = []
        for r in manifest_results:
            all_frameworks.extend(r.frameworks)
            all_libraries.extend(r.libraries)
            all_dev_libs.extend(r.dev_libraries)
            lang_set.add(r.language)
            if r.build_tool:
                build_tools[r.language] = r.build_tool
            if r.package_manager:
                package_managers[r.language] = r.package_manager
            entry_points.extend(r.entry_points)
            scripts.update(r.scripts)
            if r.source_file and r.source_file not in dependency_files:
                dependency_files.append(r.source_file)

        languages = {}
        for lang in lang_set:
            languages[lang] = 1.0 / len(lang_set) if lang_set else 0.0

        primary = ""
        if languages:
            primary = max(languages, key=languages.get)

        return ProjectFingerprint(
            languages=languages,
            frameworks=list(set(all_frameworks)),
            libraries=list(set(all_libraries)),
            dev_libraries=list(set(all_dev_libs)),
            primary_language=primary,
            build_tools=build_tools,
            package_managers=package_managers,
            entry_points=list(set(entry_points)),
            scripts=scripts,
            dependency_files=dependency_files,
        )

    def _read_file_content(self, path) -> str:
        try:
            raw = path.read_bytes()
        except Exception as e:
            logger.error(f"Failed to read {path}: {e}")
            return ""

        if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
            return raw.decode("utf-16", errors="replace")
        if raw[:3] == b"\xef\xbb\xbf":
            return raw.decode("utf-8-sig", errors="replace")
        return raw.decode("utf-8", errors="replace")

    @staticmethod
    def _detect_languages_from_extensions(
        source_files: list[str],
    ) -> dict[str, float]:
        lang_counter: Counter = Counter()
        for f in source_files:
            ext = os.path.splitext(f)[1].lower()
            lang = EXTENSION_TO_LANGUAGE.get(ext)
            weight = _EXTENSION_WEIGHTS.get(ext, 0.5)
            if lang:
                lang_counter[lang] += weight

        if not lang_counter:
            return {}

        total = sum(lang_counter.values())
        return {lang: round(count / total, 3) for lang, count in lang_counter.items()}

    def detect_from_file_list(
        self,
        file_list: list[str],
        project_path: str,
        source_files: list[str] | None = None,
    ) -> ProjectFingerprint:
        files = {}
        for f in file_list:
            basename = f.rsplit("/", 1)[-1] if "/" in f else f
            if self._registry.find_parser(basename):
                try:
                    from pathlib import Path

                    full_path = Path(project_path) / f
                    if full_path.exists():
                        content = self._read_file_content(full_path)
                        if content:
                            files[f] = content
                except Exception as e:
                    logger.error(f"Failed to read {f}: {e}")

        fingerprint = self.detect(files)

        if not fingerprint.languages and source_files:
            ext_languages = self._detect_languages_from_extensions(source_files)
            if ext_languages:
                fingerprint.languages = ext_languages
                fingerprint.primary_language = max(ext_languages, key=ext_languages.get)
                logger.info(
                    f"Extension-based detection: {ext_languages}, "
                    f"primary={fingerprint.primary_language}"
                )

        if not fingerprint.languages and not source_files:
            logger.warning(
                "No manifest files found and no source files provided "
                "for extension-based detection"
            )

        return fingerprint
