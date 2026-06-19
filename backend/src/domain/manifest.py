from dataclasses import dataclass, field


@dataclass
class ManifestResult:
    language: str
    source_file: str
    frameworks: list[str] = field(default_factory=list)
    libraries: list[str] = field(default_factory=list)
    dev_libraries: list[str] = field(default_factory=list)
    version: str | None = None
    build_tool: str = ""
    package_manager: str = ""
    scripts: dict[str, str] = field(default_factory=dict)
    entry_points: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
