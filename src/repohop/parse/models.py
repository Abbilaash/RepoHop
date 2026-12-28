from dataclasses import dataclass, field
from typing import Iterable


@dataclass
class SymbolSpan:
    node_id: str
    start_line: int
    end_line: int
    sig_end_line: int
    scope_header: str = ""


@dataclass
class Node:
    id: str
    file_path: str | None
    node_type: str
    name: str
    qualname: str
    start_line: int
    end_line: int
    sig_end_line: int
    scope_header: str = ""
    signature: str = ""
    docstring: str = ""
    content_hash: str = ""
    role_tag: str | None = None
    body_preview: str = ""


@dataclass
class Edge:
    src: str
    dst: str
    edge_type: str
    provenance: str
    weight: float


@dataclass
class ParseResult:
    nodes: list[Node] = field(default_factory=list)
    edges: list[Edge] = field(default_factory=list)
    status: str = "ok"
