# RepoHop

RepoHop is a local, CPU-only symbol graph and deterministic context packer for coding agents.

## Quickstart

```powershell
py -3.11 -m venv .venv
.\\.venv\\Scripts\\python.exe -m pip install -e .
repohop index .
repohop stats .
repohop pack "dirty file sync" --budget 2500 --json
repohop impact "pack_context" --depth 2 --json
repohop expand "pack_context" --mode body
repohop viz
repohop viz --format mermaid --target "sym:src/auth.py::login" --depth 2
repohop viz --format dot --types "Function,Method" --max-nodes 100 --out graph.dot
```

With `uv`:

```powershell
uv pip install -e .
uv run repohop index .
```

## MCP registration

Claude Code:

```text
claude mcp add repohop -- .\.venv\Scripts\repohop.exe mcp .
```

For a POSIX shell:

```bash
claude mcp add repohop -- ./.venv/bin/repohop mcp .
```

RepoHop exposes exactly three tools: `pack_context`, `impact_radius`, and `expand`.

`repohop viz` reads the existing local index without changing it. By default it writes a
self-contained dark-mode HTML graph to `.repohop/graph.html`; Mermaid and DOT are printed
to stdout unless `--out` is provided. Use `--target` to center a bounded k-hop subgraph,
`--types` to filter node types, and `--max-nodes` to cap the graph.

## Evaluation

```powershell
python -m eval.harness .
pytest -q
```

Data is stored in `.repohop/index.db`. `.env` values are never indexed; only key names are stored.
Context, expansion, and fallback output also redact common token formats, PEM private-key
blocks, Bearer credentials, and high-entropy quoted secret assignments. This is a
best-effort output filter, not a replacement for secret scanning or access controls.
