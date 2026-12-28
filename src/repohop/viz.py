import json
import sqlite3
from pathlib import Path

from .paths import normalize_posix


NODE_COLORS = {
    "File": "#64748b",
    "Module": "#94a3b8",
    "Class": "#a78bfa",
    "Interface": "#c4b5fd",
    "Function": "#38bdf8",
    "Method": "#22d3ee",
    "Type": "#f472b6",
    "Test": "#4ade80",
    "APIEndpoint": "#fb923c",
    "DBTable": "#facc15",
    "EnvVar": "#f87171",
    "ConfigKey": "#e879f9",
}

EDGE_COLORS = {
    "explicit_ast": "#94a3b8",
    "resolved_symbol": "#38bdf8",
    "git_cochange": "#a78bfa",
    "inferred_adapter": "#facc15",
    "ambiguous_ast": "#fb7185",
}

NODE_TYPE_ORDER = (
    "Function", "Method", "Class", "Interface", "Type", "Test",
    "APIEndpoint", "DBTable", "EnvVar", "ConfigKey", "Module", "File",
)
_NODE_TYPE_RANK = {node_type: index for index, node_type in enumerate(NODE_TYPE_ORDER)}

_HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>RepoHop graph</title>
<style>
:root{color-scheme:dark;font:14px system-ui,sans-serif;background:#0b1020;color:#e2e8f0}
*{box-sizing:border-box}body{margin:0;display:grid;grid-template-columns:270px 1fr;height:100vh}
aside{padding:18px;background:#111827;border-right:1px solid #334155;overflow:auto}
h1{font-size:18px;margin:0 0 16px}label{display:block;margin:14px 0 6px;color:#94a3b8}
input,select{width:100%;padding:9px;border:1px solid #475569;border-radius:6px;background:#0b1020;color:#e2e8f0}
#counts{color:#94a3b8;margin-top:14px}.legend{display:grid;gap:6px;margin-top:18px}
.legend div{display:flex;align-items:center;gap:8px}.dot{width:10px;height:10px;border-radius:50%;display:inline-block}
.line-swatch{width:18px;height:0;border-top:2px solid;display:inline-block}
main{position:relative;overflow:auto;background:#0b1020}
svg{display:block;width:100%;min-width:900px;min-height:100%;}.edge{stroke-width:1.5;opacity:.7}
.edge.ambiguous{stroke-dasharray:3 5}.edge.inferred{stroke-dasharray:8 5}
.edge.git{stroke-dasharray:2 4}.edge.resolved{stroke-dasharray:10 3}
.node circle{stroke:#e2e8f0;stroke-width:1.5;cursor:pointer}.node text{fill:#e2e8f0;font-size:11px;text-anchor:middle;pointer-events:none}
.node.dim,.edge.dim{opacity:.12}.node.selected circle{stroke:#fff;stroke-width:4}
#tooltip{position:fixed;display:none;z-index:5;white-space:pre-wrap;max-width:420px;padding:10px;border:1px solid #475569;border-radius:6px;background:#020617;color:#f8fafc;pointer-events:none}
.hint{color:#94a3b8;font-size:12px;line-height:1.5}
</style>
</head>
<body>
<aside>
<h1>RepoHop graph</h1>
<label for="search">Search nodes</label><input id="search" type="search" placeholder="Name, path, or symbol">
<label for="typeFilter">Node type</label><select id="typeFilter"><option value="">All types</option></select>
<div id="counts"></div>
<p class="hint">Click a node to highlight its direct neighbors. Hover for symbol details.</p>
<div id="legend" class="legend"></div>
</aside>
<main><svg id="graph" role="img" aria-label="Repository symbol graph"></svg></main>
<div id="tooltip"></div>
<script>
const graph = __GRAPH_DATA__;
const nodeColors = __NODE_COLORS__;
const edgeColors = __EDGE_COLORS__;
const ns = "http://www.w3.org/2000/svg";
const svg = document.getElementById("graph");
const search = document.getElementById("search");
const typeFilter = document.getElementById("typeFilter");
const tooltip = document.getElementById("tooltip");
const adjacency = new Map(graph.nodes.map(node => [node.id, new Set()]));
graph.edges.forEach(edge => {
  if (adjacency.has(edge.src) && adjacency.has(edge.dst)) {
    adjacency.get(edge.src).add(edge.dst);
    adjacency.get(edge.dst).add(edge.src);
  }
});
const types = [...new Set(graph.nodes.map(node => node.node_type))].sort();
types.forEach(type => {
  const option = document.createElement("option");
  option.value = type; option.textContent = type; typeFilter.appendChild(option);
  const item = document.createElement("div");
  const dot = document.createElement("span");
  dot.className = "dot"; dot.style.backgroundColor = nodeColors[type] || "#64748b";
  const label = document.createElement("span");
  label.textContent = type; item.append(dot, label);
  document.getElementById("legend").appendChild(item);
});
Object.entries(edgeColors).forEach(([provenance, color]) => {
  const item = document.createElement("div");
  const swatch = document.createElement("span");
  swatch.className = "line-swatch"; swatch.style.borderColor = color;
  const label = document.createElement("span");
  label.textContent = provenance; item.append(swatch, label);
  document.getElementById("legend").appendChild(item);
});
let selectedId = null;
function svgElement(name, attrs = {}) {
  const element = document.createElementNS(ns, name);
  Object.entries(attrs).forEach(([key, value]) => element.setAttribute(key, value));
  return element;
}
function render() {
  while (svg.firstChild) svg.removeChild(svg.firstChild);
  const term = search.value.toLowerCase();
  const selectedType = typeFilter.value;
  const visible = graph.nodes.filter(node =>
    (!selectedType || node.node_type === selectedType) &&
    (!term || (node.qualname + " " + node.name + " " + (node.file_path || "")).toLowerCase().includes(term))
  );
  const visibleIds = new Set(visible.map(node => node.id));
  const columns = Math.max(1, Math.min(10, Math.ceil(Math.sqrt(visible.length || 1))));
  const rows = Math.ceil(visible.length / columns);
  const width = Math.max(1000, columns * 170 + 60);
  const height = Math.max(700, rows * 100 + 80);
  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  svg.setAttribute("height", height);
  const positions = new Map();
  visible.forEach((node, index) => positions.set(node.id, {
    x: 85 + (index % columns) * 170,
    y: 55 + Math.floor(index / columns) * 100
  }));
  const edges = graph.edges.filter(edge => visibleIds.has(edge.src) && visibleIds.has(edge.dst));
  edges.forEach(edge => {
    const from = positions.get(edge.src), to = positions.get(edge.dst);
    const edgeClass = edge.provenance === "ambiguous_ast" ? "ambiguous" :
      edge.provenance === "inferred_adapter" ? "inferred" :
      edge.provenance === "git_cochange" ? "git" :
      edge.provenance === "resolved_symbol" ? "resolved" : "";
    const line = svgElement("line", {x1: from.x, y1: from.y, x2: to.x, y2: to.y,
      stroke: edgeColors[edge.provenance] || "#64748b", class: `edge ${edgeClass}`});
    line.dataset.src = edge.src; line.dataset.dst = edge.dst;
    const title = svgElement("title");
    title.textContent = `${edge.edge_type} (${edge.provenance})`;
    line.appendChild(title); svg.appendChild(line);
  });
  visible.forEach(node => {
    const point = positions.get(node.id);
    const group = svgElement("g", {transform: `translate(${point.x} ${point.y})`, class: "node"});
    group.dataset.id = node.id;
    const circle = svgElement("circle", {r: 22, fill: nodeColors[node.node_type] || "#64748b"});
    const label = svgElement("text", {y: 39});
    label.textContent = (node.name || node.qualname || node.id).slice(0, 24);
    group.append(circle, label);
    group.addEventListener("click", event => {
      event.stopPropagation();
      selectedId = selectedId === node.id ? null : node.id;
      render();
    });
    group.addEventListener("mouseenter", event => {
      const location = node.file_path ? `${node.file_path}:${node.start_line}-${node.end_line}` : "";
      tooltip.textContent = `${node.qualname || node.name}\\n${location}\\nrole: ${node.role_tag || ""}`;
      tooltip.style.display = "block";
      tooltip.style.left = `${Math.min(event.clientX + 12, window.innerWidth - 440)}px`;
      tooltip.style.top = `${Math.min(event.clientY + 12, window.innerHeight - 100)}px`;
    });
    group.addEventListener("mousemove", event => {
      tooltip.style.left = `${Math.min(event.clientX + 12, window.innerWidth - 440)}px`;
      tooltip.style.top = `${Math.min(event.clientY + 12, window.innerHeight - 100)}px`;
    });
    group.addEventListener("mouseleave", () => tooltip.style.display = "none");
    if (selectedId && node.id !== selectedId && !adjacency.get(selectedId)?.has(node.id)) {
      group.classList.add("dim");
    }
    if (node.id === selectedId) group.classList.add("selected");
    svg.appendChild(group);
  });
  if (selectedId) {
    svg.querySelectorAll(".edge").forEach(edge => {
      const connected = edge.dataset.src === selectedId || edge.dataset.dst === selectedId;
      if (!connected) edge.classList.add("dim");
    });
  }
  document.getElementById("counts").textContent =
    `${visible.length} / ${graph.nodes.length} nodes · ${edges.length} edges`;
}
search.addEventListener("input", render);
typeFilter.addEventListener("change", render);
svg.addEventListener("click", () => { selectedId = null; render(); });
render();
</script>
</body>
</html>
"""


def _read_only_connection(path: Path) -> sqlite3.Connection:
    if not path.is_file():
        raise FileNotFoundError(f"RepoHop index not found: {path}. Run 'repohop index' first.")
    conn = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def _resolve_centers(nodes: list[dict], target: str, root: Path) -> list[str]:
    normalized = normalize_posix(target)
    if normalized.startswith("file:"):
        normalized = normalized[5:]
    candidate = Path(normalized)
    if candidate.is_absolute():
        try:
            normalized = normalize_posix(candidate.resolve().relative_to(root).as_posix())
        except ValueError:
            normalized = ""
    matches = [
        node for node in nodes
        if node["id"] == target
        or node["qualname"] == target
        or node["name"] == target
        or node["file_path"] == normalized
    ]
    if not matches:
        raise ValueError(f"No indexed symbol or file matches target: {target}")
    return sorted(node["id"] for node in matches)


def load_graph(root: str | Path = ".", target: str | None = None, depth: int = 2,
               types: str | None = None, max_nodes: int = 150) -> dict:
    root = Path(root).resolve()
    if depth < 0:
        raise ValueError("depth must be zero or greater")
    if max_nodes < 1:
        raise ValueError("max_nodes must be at least 1")
    conn = _read_only_connection(root / ".repohop" / "index.db")
    try:
        rows = conn.execute("""
            SELECT id,node_type,name,qualname,file_path,start_line,end_line,role_tag
            FROM nodes
            ORDER BY id
        """).fetchall()
        node_map = {
            row["id"]: {
                "id": row["id"],
                "node_type": row["node_type"],
                "name": row["name"],
                "qualname": row["qualname"],
                "file_path": row["file_path"],
                "start_line": row["start_line"],
                "end_line": row["end_line"],
                "role_tag": row["role_tag"],
            }
            for row in rows
        }
        allowed_types = {
            item.strip().casefold() for item in (types or "").split(",") if item.strip()
        }
        eligible = {
            node_id for node_id, node in node_map.items()
            if not allowed_types or node["node_type"].casefold() in allowed_types
        }
        edges = [
            {"src": row["src"], "dst": row["dst"], "edge_type": row["edge_type"],
             "provenance": row["provenance"], "weight": row["weight"]}
            for row in conn.execute(
                "SELECT src,dst,edge_type,provenance,weight FROM edges "
                "ORDER BY src,dst,edge_type,provenance"
            ).fetchall()
            if row["src"] in eligible and row["dst"] in eligible
        ]
    finally:
        conn.close()

    if target:
        centers = [node_id for node_id in _resolve_centers(list(node_map.values()), target, root)
                   if node_id in eligible]
        if not centers:
            raise ValueError(f"Target does not match the requested node types: {target}")
        adjacency: dict[str, set[str]] = {node_id: set() for node_id in eligible}
        for edge in edges:
            adjacency[edge["src"]].add(edge["dst"])
            adjacency[edge["dst"]].add(edge["src"])
        selected = set(centers[:max_nodes])
        frontier = list(sorted(selected))
        for _ in range(depth):
            next_frontier: list[str] = []
            for node_id in frontier:
                for neighbor in sorted(adjacency[node_id]):
                    if neighbor not in selected:
                        selected.add(neighbor)
                        next_frontier.append(neighbor)
                        if len(selected) >= max_nodes:
                            break
                if len(selected) >= max_nodes:
                    break
            frontier = next_frontier
            if not frontier or len(selected) >= max_nodes:
                break
    else:
        ordered = sorted(
            eligible,
            key=lambda node_id: (_NODE_TYPE_RANK.get(node_map[node_id]["node_type"], 99), node_id),
        )
        selected = set(ordered[:max_nodes])

    chosen_nodes = [node_map[node_id] for node_id in sorted(selected)]
    chosen_edges = [
        edge for edge in edges
        if edge["src"] in selected and edge["dst"] in selected
    ]
    return {"nodes": chosen_nodes, "edges": chosen_edges}


def render_html(graph: dict) -> str:
    data = json.dumps(graph, ensure_ascii=True, separators=(",", ":"))
    data = data.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return (_HTML_TEMPLATE.replace("__GRAPH_DATA__", data)
            .replace("__NODE_COLORS__", json.dumps(NODE_COLORS, sort_keys=True))
            .replace("__EDGE_COLORS__", json.dumps(EDGE_COLORS, sort_keys=True)))


def _mermaid_escape(value: str) -> str:
    return value.replace("\r", " ").replace("\n", " ").replace('"', "'") \
        .replace("[", "(").replace("]", ")").replace("|", "/")


def render_mermaid(graph: dict) -> str:
    lines = ["flowchart LR"]
    ids = {node["id"]: f"n{index}" for index, node in enumerate(graph["nodes"])}
    for node in graph["nodes"]:
        label = _mermaid_escape(node["qualname"] or node["name"])
        detail = _mermaid_escape(node["node_type"])
        lines.append(f'  {ids[node["id"]]}["{label} ({detail})"]')
    for edge in graph["edges"]:
        label = _mermaid_escape(f'{edge["edge_type"]} / {edge["provenance"]}')
        lines.append(f'  {ids[edge["src"]]} -->|"{label}"| {ids[edge["dst"]]}')
    for node in graph["nodes"]:
        color = NODE_COLORS.get(node["node_type"], "#64748b")
        class_id = "type_" + "".join(char if char.isalnum() else "_" for char in node["node_type"])
        lines.append(f"  class {ids[node['id']]} {class_id}")
        lines.append(f"  classDef {class_id} fill:{color},color:#0b1020,stroke:#cbd5e1")
    return "\n".join(lines) + "\n"


def render_dot(graph: dict) -> str:
    lines = ["digraph RepoHop {", '  graph [bgcolor="#0b1020",fontcolor="#e2e8f0"];',
             '  node [style=filled,fontname="Arial",fontcolor="#0b1020"];',
             '  edge [fontname="Arial",fontsize=9];']
    ids = {node["id"]: f"n{index}" for index, node in enumerate(graph["nodes"])}
    for node in graph["nodes"]:
        label = f'{node["qualname"] or node["name"]}\\n{node["node_type"]}'
        tooltip = f'{node["qualname"]} · {node["file_path"] or ""}:{node["start_line"]}-{node["end_line"]} · {node["role_tag"] or ""}'
        color = NODE_COLORS.get(node["node_type"], "#64748b")
        lines.append(
            f"  {ids[node['id']]} [label={json.dumps(label)},tooltip={json.dumps(tooltip)},"
            f"fillcolor={json.dumps(color)}];"
        )
    for edge in graph["edges"]:
        color = EDGE_COLORS.get(edge["provenance"], "#64748b")
        style = "dashed" if edge["provenance"] in {"ambiguous_ast", "inferred_adapter", "git_cochange"} else "solid"
        label = f'{edge["edge_type"]} ({edge["provenance"]})'
        lines.append(
            f"  {ids[edge['src']]} -> {ids[edge['dst']]} "
            f"[label={json.dumps(label)},color={json.dumps(color)},style={json.dumps(style)}];"
        )
    lines.append("}")
    return "\n".join(lines) + "\n"


def render_graph(graph: dict, format: str = "html") -> str:
    if format == "html":
        return render_html(graph)
    if format == "mermaid":
        return render_mermaid(graph)
    if format == "dot":
        return render_dot(graph)
    raise ValueError("format must be one of: html, mermaid, dot")
