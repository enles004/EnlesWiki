from typing import Optional

from pydantic import BaseModel, Field


class GraphNode(BaseModel):
    id: str
    label: str
    type: str
    file_path: str
    start_line: Optional[int] = None
    end_line: Optional[int] = None


class GraphEdge(BaseModel):
    source: str
    target: str
    type: str


class GraphStats(BaseModel):
    total_nodes: int
    total_edges: int
    by_type: dict[str, int] = Field(default_factory=dict)
    by_file: dict[str, int] = Field(default_factory=dict)


class GraphResponse(BaseModel):
    nodes: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)
    stats: GraphStats


class PathResponse(BaseModel):
    path: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)


class ImpactNode(GraphNode):
    distance: int = 0


class ImpactResponse(BaseModel):
    nodes: list[ImpactNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)


class CircularDependency(BaseModel):
    cycle: list[str] = Field(default_factory=list)
    files: list[str] = Field(default_factory=list)


class CircularResponse(BaseModel):
    cycles: list[CircularDependency] = Field(default_factory=list)
