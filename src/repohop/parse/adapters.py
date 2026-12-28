from dataclasses import dataclass
from pathlib import Path
import re

from .models import Node, Edge


_SQL_TABLE_STOPWORDS = {
    "the", "a", "an", "this", "that", "self", "none", "null", "true",
    "false", "error", "request", "response", "status", "state",
}
_SQL_STATEMENT_PATTERNS = (
    re.compile(r"\bSELECT\b[\s\S]{0,500}?\bFROM\s+[`\"]?([A-Za-z_][A-Za-z0-9_$.]*)", re.I),
    re.compile(r"\bINSERT\s+INTO\s+[`\"]?([A-Za-z_][A-Za-z0-9_$.]*)", re.I),
    re.compile(r"\bUPDATE\s+[`\"]?([A-Za-z_][A-Za-z0-9_$.]*)\s+SET\b", re.I),
    re.compile(r"\bDELETE\s+FROM\s+[`\"]?([A-Za-z_][A-Za-z0-9_$.]*)", re.I),
)
_SQL_JOIN_PATTERN = re.compile(r"\bJOIN\s+[`\"]?([A-Za-z_][A-Za-z0-9_$.]*)", re.I)


@dataclass
class AdapterContext:
    root: Path
    rel: str
    file_id: str
    module_id: str
    text: str
    nodes: list
    edges: list


def _add_virtual(ctx: AdapterContext, node_id: str, node_type: str, name: str):
    if not any(n.id == node_id for n in ctx.nodes):
        ctx.nodes.append(Node(node_id, None, node_type, name, name, 1, 1, 1))


def _strip_comments(text: str) -> str:
    result: list[str] = []
    index = 0
    quote = ""
    triple = False
    while index < len(text):
        if quote:
            if text[index] == "\\" and index + 1 < len(text):
                result.extend(text[index:index + 2])
                index += 2
                continue
            closing = quote * (3 if triple else 1)
            if text.startswith(closing, index):
                result.extend(closing)
                index += len(closing)
                quote = ""
                triple = False
                continue
            result.append(text[index])
            index += 1
            continue

        if text[index] in {"'", '"', "`"}:
            quote = text[index]
            triple = quote != "`" and text.startswith(quote * 3, index)
            opening = quote * (3 if triple else 1)
            result.extend(opening)
            index += len(opening)
            continue

        comment_length = 0
        if text.startswith("/*", index):
            end = text.find("*/", index + 2)
            comment_length = (end + 2 if end >= 0 else len(text)) - index
        elif text.startswith("//", index) or text.startswith("--", index) or text[index] == "#":
            end = text.find("\n", index)
            comment_length = (end if end >= 0 else len(text)) - index
        if comment_length:
            result.extend("\n" if char == "\n" else " " for char in text[index:index + comment_length])
            index += comment_length
            continue

        result.append(text[index])
        index += 1
    return "".join(result)


def _sql_table_names(text: str) -> set[str]:
    sql_text = _strip_comments(text)
    tables: set[str] = set()
    for pattern in _SQL_STATEMENT_PATTERNS:
        tables.update(match.group(1).split(".")[-1] for match in pattern.finditer(sql_text))
    for match in _SQL_JOIN_PATTERN.finditer(sql_text):
        before_join = sql_text[max(0, match.start() - 500):match.start()]
        if re.search(r"\bSELECT\b[\s\S]{0,500}?\bFROM\b", before_join, re.I):
            tables.add(match.group(1).split(".")[-1])
    return {
        name for name in tables
        if name.lower() not in _SQL_TABLE_STOPWORDS
    }


def run_adapters(ctx: AdapterContext) -> None:
    text = ctx.text
    rel = ctx.rel.lower()

    for match in re.finditer(r"@(?:app|router)\.(get|post|put|patch|delete)\s*\(\s*[rubf]*[\"']([^\"']+)",
                             text, re.I):
        method, route = match.group(1).upper(), match.group(2)
        route_id = f"route:{method}:{route}"
        _add_virtual(ctx, route_id, "APIEndpoint", f"{method} {route}")
        ctx.edges.append(Edge(ctx.module_id, route_id, "exposes_route", "inferred_adapter", 0.50))

    for match in re.finditer(r"\b(?:app|router)\.(get|post|put|patch|delete)\s*\(\s*[\"']([^\"']+)",
                             text, re.I):
        method, route = match.group(1).upper(), match.group(2)
        route_id = f"route:{method}:{route}"
        _add_virtual(ctx, route_id, "APIEndpoint", f"{method} {route}")
        ctx.edges.append(Edge(ctx.module_id, route_id, "exposes_route", "inferred_adapter", 0.50))

    for match in re.finditer(r"\b(?:express\.Router|router)\.(get|post|put|patch|delete)\s*\(\s*[\"'`]([^\"'`]+)",
                             text, re.I):
        method, route = match.group(1).upper(), match.group(2)
        route_id = f"route:{method}:{route}"
        _add_virtual(ctx, route_id, "APIEndpoint", f"{method} {route}")
        ctx.edges.append(Edge(ctx.module_id, route_id, "exposes_route", "inferred_adapter", 0.50))

    for match in re.finditer(r"(?:fetch|axios(?:\.get|\.post|\.put|\.patch|\.delete)?)\s*\(?\s*[\"'`]([^\"'`]+)",
                             text, re.I):
        route = match.group(1)
        method = "GET"
        lower = text[match.start():match.start()+30].lower()
        if "axios.post" in lower or ".post(" in lower:
            method = "POST"
        route_id = f"route:{method}:{route}"
        _add_virtual(ctx, route_id, "APIEndpoint", f"{method} {route}")
        ctx.edges.append(Edge(ctx.module_id, route_id, "calls_route", "inferred_adapter", 0.50))

    for table in sorted(_sql_table_names(text)):
        table_id = f"table:{table}"
        _add_virtual(ctx, table_id, "DBTable", table)
        ctx.edges.append(Edge(ctx.module_id, table_id, "queries_table", "inferred_adapter", 0.50))

    for match in re.finditer(r"(?:os\.getenv\(|process\.env\.)([A-Za-z_][A-Za-z0-9_]*)",
                             text, re.I):
        name = match.group(1)
        env_id = f"env:{name}"
        _add_virtual(ctx, env_id, "EnvVar", name)
        ctx.edges.append(Edge(ctx.module_id, env_id, "reads_env", "inferred_adapter", 0.50))
    for match in re.finditer(r"os\.getenv\(\s*[\"']([A-Za-z_][A-Za-z0-9_]*)[\"']",
                             text):
        name = match.group(1)
        env_id = f"env:{name}"
        _add_virtual(ctx, env_id, "EnvVar", name)
        ctx.edges.append(Edge(ctx.module_id, env_id, "reads_env", "inferred_adapter", 0.50))

    if "test" in rel or "spec" in rel:
        for node in ctx.nodes:
            if node.node_type in {"Function", "Method", "Test"}:
                ctx.edges.append(Edge(ctx.module_id, node.id, "tested_by", "inferred_adapter", 0.50))
