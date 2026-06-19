from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class WikiDocSection:
    id: str
    title: str
    slug: str
    order: int
    icon: str
    source: list[str] = field(default_factory=list)
    children: list["WikiDocSection"] = field(default_factory=list)


@dataclass
class WikiDocSectionContent:
    content_markdown: str
    last_updated: datetime
    verified: bool = False
    faithfulness_score: float = 0.0
    external_sources: list[str] = field(default_factory=list)


@dataclass
class WikiDoc:
    repo_id: str
    generated_at: datetime
    commit_sha: str = ""
    toc: list[WikiDocSection] = field(default_factory=list)
    sections: dict[str, WikiDocSectionContent] = field(default_factory=dict)


@dataclass
class WikiDocVersion:
    repo_id: str
    version: int
    generated_at: datetime
    toc: list[WikiDocSection] = field(default_factory=list)
    sections: dict[str, WikiDocSectionContent] = field(default_factory=dict)
    content_hash: str = ""
