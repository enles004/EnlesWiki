import logging

try:
    import tomllib
except ImportError:
    import tomli as tomllib

from src.app.enles_wiki.services.manifest_parser import ManifestParser
from src.domain.manifest import ManifestResult

logger = logging.getLogger(__name__)

_RUST_FRAMEWORKS = {
    "actix-web": "actix-web",
    "axum": "axum",
    "rocket": "rocket",
    "warp": "warp",
    "tide": "tide",
    "gotham": "gotham",
    "salvo": "salvo",
}


class CargoTomlParser(ManifestParser):
    filename = "Cargo.toml"
    language = "rust"

    def parse(self, content: str) -> ManifestResult:
        try:
            data = tomllib.loads(content)
        except Exception:
            logger.warning("Failed to parse Cargo.toml")
            return ManifestResult(language=self.language, source_file=self.filename)

        package = data.get("package", {})
        deps = data.get("dependencies", {})
        dev_deps = data.get("dev-dependencies", {})

        frameworks = []
        libraries = []

        for dep_name in deps:
            name = dep_name.lower()
            if name in _RUST_FRAMEWORKS:
                if _RUST_FRAMEWORKS[name] not in frameworks:
                    frameworks.append(_RUST_FRAMEWORKS[name])
            else:
                libraries.append(name)

        dev_libraries = list(dev_deps.keys())

        return ManifestResult(
            language=self.language,
            source_file=self.filename,
            frameworks=frameworks,
            libraries=libraries,
            dev_libraries=dev_libraries,
            version=package.get("edition"),
            build_tool="cargo",
            package_manager="cargo",
            metadata={
                "name": package.get("name", ""),
                "version": package.get("version", ""),
            },
        )

    def can_parse(self, filename: str) -> bool:
        basename = filename.rsplit("/", 1)[-1] if "/" in filename else filename
        return basename == self.filename
