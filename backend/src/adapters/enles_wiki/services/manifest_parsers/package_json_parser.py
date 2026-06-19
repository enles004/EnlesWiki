import json
import logging

from src.app.enles_wiki.services.manifest_parser import ManifestParser
from src.domain.manifest import ManifestResult

logger = logging.getLogger(__name__)

_JS_FRAMEWORKS = {
    "next": "nextjs",
    "react": "react",
    "react-dom": "react",
    "vue": "vue",
    "express": "express",
    "@nestjs/core": "nestjs",
    "fastify": "fastify",
    "hono": "hono",
    "@angular/core": "angular",
    "svelte": "svelte",
}

_JS_BUILD_TOOLS = {
    "vite": "vite",
    "webpack": "webpack",
    "esbuild": "esbuild",
    "turbo": "turborepo",
}


class PackageJsonParser(ManifestParser):
    filename = "package.json"
    language = "javascript"

    def parse(self, content: str, lockfile: str = "") -> ManifestResult:
        try:
            data = json.loads(content)
        except json.JSONDecodeError:
            logger.warning("Failed to parse package.json")
            return ManifestResult(language=self.language, source_file=self.filename)

        deps = data.get("dependencies", {})
        dev_deps = data.get("devDependencies", {})
        scripts = data.get("scripts", {})

        frameworks = []
        libraries = []
        dev_libraries = []

        for dep_name in deps:
            if dep_name in _JS_FRAMEWORKS:
                fw_name = _JS_FRAMEWORKS[dep_name]
                if fw_name not in frameworks:
                    frameworks.append(fw_name)
            elif dep_name in _JS_BUILD_TOOLS:
                continue
            else:
                libraries.append(dep_name)

        for dep_name in dev_deps:
            if dep_name in _JS_FRAMEWORKS:
                fw_name = _JS_FRAMEWORKS[dep_name]
                if fw_name not in frameworks:
                    frameworks.append(fw_name)
            else:
                dev_libraries.append(dep_name)

        has_typescript = "typescript" in dev_deps
        language = "typescript" if has_typescript else "javascript"

        package_manager = "npm"
        if lockfile == "yarn.lock":
            package_manager = "yarn"
        elif lockfile == "pnpm-lock.yaml":
            package_manager = "pnpm"

        entry_points = []
        if "main" in data:
            entry_points.append(data["main"])
        if "start" in scripts:
            entry_points.append(
                scripts["start"].split()[-1]
                if scripts["start"].startswith("node ")
                else ""
            )

        return ManifestResult(
            language=language,
            source_file=self.filename,
            frameworks=frameworks,
            libraries=libraries,
            dev_libraries=dev_libraries,
            build_tool="npm",
            package_manager=package_manager,
            scripts=scripts,
            entry_points=[e for e in entry_points if e],
            metadata={
                "name": data.get("name", ""),
                "version": data.get("version", ""),
            },
        )

    def can_parse(self, filename: str) -> bool:
        basename = filename.rsplit("/", 1)[-1] if "/" in filename else filename
        return basename == self.filename
