from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class GraphNode(BaseModel):
    id: str
    label: str
    type: str
    file_path: str = ""
    start_line: Optional[int] = None


class GraphEdge(BaseModel):
    source: str
    target: str
    type: str


class SessionGraph(BaseModel):
    session_id: str
    nodes: Dict[str, GraphNode] = Field(default_factory=dict)
    edges: Dict[str, GraphEdge] = Field(default_factory=dict)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
