from typing import Optional

from pydantic import BaseModel, Field


class EntitySummary(BaseModel):
    id: str
    name: str
    type: str
    file_path: str
    start_line: int
    end_line: Optional[int] = None
    description: Optional[str] = None


class SemanticMetadataSchema(BaseModel):
    summary: str = ""
    purpose: str = ""
    domain: str = ""
    layer: str = ""
    responsibilities: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    side_effects: list[str] = Field(default_factory=list)
    related_flows: list[str] = Field(default_factory=list)
    confidence: float = 0.0


class EntityDetail(EntitySummary):
    source_code: str = ""
    docstring: Optional[str] = None
    parameters: Optional[str] = None
    return_type: Optional[str] = None
    decorators: list[str] = Field(default_factory=list)
    semantic_metadata: Optional[SemanticMetadataSchema] = None
    callers: list[EntitySummary] = Field(default_factory=list)
    callees: list[EntitySummary] = Field(default_factory=list)
    parent: Optional[EntitySummary] = None


class FileTreeNode(BaseModel):
    path: str
    type: str
    children: Optional[list["FileTreeNode"]] = None
    entities: Optional[list[EntitySummary]] = None


class FileTreeResponse(BaseModel):
    repo_id: str
    repo_name: str
    tree: list[FileTreeNode]


class FileEntitiesResponse(BaseModel):
    file_path: str
    entities: list[EntitySummary]


class SearchResponse(BaseModel):
    results: list[EntitySummary]
