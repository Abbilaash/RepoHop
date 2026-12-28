from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    max_file_bytes: int = 512 * 1024
    minified_avg_line_chars: int = 250
    token_safety: float = 1.15
    local_hops: int = 2
    max_local_nodes: int = 400
    ppr_iterations: int = 20


EDGE_WEIGHTS = {
    "explicit_ast": 1.0,
    "resolved_symbol": 0.85,
    "git_cochange": 0.55,
    "inferred_adapter": 0.50,
    "ambiguous_ast": 0.25,
}

EDGE_WEIGHTS_BY_TYPE = {
    "defines": 1.0,
    "imports": 0.90,
    "calls": 0.85,
    "inherits": 0.90,
    "implements": 0.85,
    "exposes_route": 0.80,
    "calls_route": 0.75,
    "queries_table": 0.75,
    "reads_env": 0.70,
    "tested_by": 0.80,
    "co_changed_with": 0.55,
}
