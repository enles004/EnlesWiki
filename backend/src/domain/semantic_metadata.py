from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ChunkFacts:
    file_path: str
    language: str
    framework: str
    chunk_type: str
    name: str
    imports: list[str] = field(default_factory=list)
    decorators: list[str] = field(default_factory=list)
    parameters: str = ""
    return_type: str = ""
    calls: list[str] = field(default_factory=list)
    parent_context: Optional[str] = None


@dataclass
class SemanticMetadata:
    summary: str = ""
    purpose: str = ""
    domain: str = "unknown"
    layer: str = "unknown"
    responsibilities: list[str] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)
    side_effects: list[str] = field(default_factory=list)
    related_flows: list[str] = field(default_factory=list)
    confidence: float = 0.0
    search_text: str = ""

    def to_dict(self) -> dict:
        return {
            "summary": self.summary,
            "purpose": self.purpose,
            "domain": self.domain,
            "layer": self.layer,
            "responsibilities": self.responsibilities,
            "dependencies": self.dependencies,
            "side_effects": self.side_effects,
            "related_flows": self.related_flows,
            "confidence": self.confidence,
            "search_text": self.search_text,
        }
