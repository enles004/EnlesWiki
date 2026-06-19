from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class RepoStatus(str, Enum):
    not_indexed = "not_indexed"
    pending = "pending"
    cloning = "cloning"
    scanning = "scanning"
    processing = "processing"
    indexing = "indexing"
    wiki_generating = "wiki_generating"
    indexed = "indexed"
    completed = "completed"
    failed = "failed"


class Role(str, Enum):
    ADMIN = "admin"
    USER = "user"


class JobStatus(str, Enum):
    pending = "pending"
    in_progress = "in_progress"
    completed = "completed"
    failed = "failed"


class JobType(str, Enum):
    clone = "clone"
    update = "update"
    reindex = "reindex"


class NodeType(str, Enum):
    """Types of nodes in the knowledge graph."""

    PROJECT = "Project"
    FILE = "File"
    CLASS = "Class"
    FUNCTION = "Function"
    METHOD = "Method"
    INTERFACE = "Interface"
    MODULE = "Module"


class RelationType(str, Enum):

    CONTAINS = "CONTAINS"
    CALLS = "CALLS"
    EXTENDS = "EXTENDS"
    IMPLEMENTS = "IMPLEMENTS"
    IMPORTS = "IMPORTS"
    DEFINED_IN = "DEFINED_IN"


@dataclass
class CodeNode:
    """Represents a node in the knowledge graph."""

    id: str
    node_type: NodeType
    name: str
    properties: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Ensure node_type is a NodeType enum."""
        if isinstance(self.node_type, str):
            self.node_type = NodeType(self.node_type)


@dataclass
class CodeRelationship:
    """Represents a relationship between nodes in the knowledge graph."""

    source_id: str
    target_id: str
    relation_type: RelationType
    properties: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Ensure relation_type is a RelationType enum."""
        if isinstance(self.relation_type, str):
            self.relation_type = RelationType(self.relation_type)


@dataclass
class CodeChunk:
    """Represents a chunk of code for embedding."""

    id: str
    code_text: str
    description: str  # Natural language description for better embedding
    file_path: str
    start_line: int
    end_line: int
    node_id: str  # Links to the corresponding node in the graph
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class GraphData:
    """Container for graph indexing data."""

    nodes: List[CodeNode] = field(default_factory=list)
    relationships: List[CodeRelationship] = field(default_factory=list)


@dataclass
class IndexResult:
    """Result of indexing a project."""

    symbols: List[Dict[str, Any]] = field(default_factory=list)
    graph_data: Optional[GraphData] = None
    code_chunks: List[CodeChunk] = field(default_factory=list)
    project_id: str = ""
    version: str = "latest"
    usage_stats: Dict[str, int] = field(default_factory=dict)


@dataclass
class SearchResult:
    """Result of a code search query."""

    code_text: str
    file_path: str
    start_line: int
    end_line: int
    node_id: str
    score: float
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __lt__(self, other: "SearchResult") -> bool:
        return self.score < other.score
