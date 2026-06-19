from dataclasses import dataclass, field


@dataclass
class ProjectFingerprint:
    languages: dict[str, float] = field(default_factory=dict)
    frameworks: list[str] = field(default_factory=list)
    libraries: list[str] = field(default_factory=list)
    dev_libraries: list[str] = field(default_factory=list)
    patterns: list[str] = field(default_factory=list)
    primary_language: str = ""
    build_tools: dict[str, str] = field(default_factory=dict)
    package_managers: dict[str, str] = field(default_factory=dict)
    entry_points: list[str] = field(default_factory=list)
    scripts: dict[str, str] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)
    # Relative paths of manifest/dependency files found during detection
    # (e.g. ["pyproject.toml", "frontend/package.json"]).
    # Agents use this to know which files to read instead of guessing names.
    dependency_files: list[str] = field(default_factory=list)

    def to_context_string(self) -> str:
        parts = []
        if self.primary_language:
            parts.append(f"Primary language: {self.primary_language}")
        if self.frameworks:
            parts.append(f"Frameworks: {', '.join(self.frameworks)}")
        if self.libraries:
            parts.append(f"Libraries: {', '.join(self.libraries[:20])}")
        if self.entry_points:
            parts.append(f"Entry points: {', '.join(self.entry_points)}")
        if self.notes:
            parts.append(f"Notes: {'; '.join(self.notes)}")
        return "; ".join(parts)
