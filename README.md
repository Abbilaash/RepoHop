# RepoHop

**Local, CPU-only symbol-level code graph & lightweight ontology engine delivered as a CLI + 3-tool MCP server for AI coding agents.**

![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB)
![SQLite + FTS5](https://img.shields.io/badge/SQLite-FTS5-003B57)
![Tree-sitter](https://img.shields.io/badge/Tree--sitter-AST_parsing-8E44AD)
![MCP](https://img.shields.io/badge/MCP-stdio_server-6E40C9)
![Local CPU only](https://img.shields.io/badge/Local-CPU--only-555555)

## Why RepoHop?

- **Deterministic indexing, zero upfront LLM cost** — tree-sitter parsing into a SQLite symbol graph; no embeddings, no API calls, no waiting.
- **3-tier token-budgeted packing** — Tier A (full bodies) / Tier B (signatures) / Tier C (pointers), packed to an explicit token budget.
- **Synchronous dirty-file sync** — every query re-syncs uncommitted changes via `git status` before packing; no watchers, no daemon.
- **Hub-dampened local k-hop PPR** — bounded Personalized PageRank seeded by FTS5 BM25 matches, with damping so high-fan-in utility hubs don't dominate.
- **Secret hygiene** — `.env` values are never indexed (key names only); outputs pass through redaction for common token formats, PEM blocks, and Bearer credentials.
- **Prompt-cache-safe tail delivery** — deterministic node IDs and stable tier ordering keep repeated context packable as a cache-friendly prefix.

## Architecture

```mermaid
flowchart LR
  R["Local Repo"] --> I["Ingest & Guardrails<br/>.gitignore · size/minified filter · .env keys-only"]
  I --> P["Tree-sitter AST + Adapters<br/>(Python, TS/TSX, env, routes, SQL)"]
  P --> S[("SQLite WAL<br/>.repohop/index.db<br/>files · nodes · edges · symbols_fts · sessions")]
  S --> Y["Synchronous Dirty-File Sync<br/>+ Hybrid FTS5 BM25 Seeding"]
  Y --> K["Local k-hop<br/>Hub-Dampened PPR"]
  K --> PK["3-Tier Packer (A/B/C)<br/>+ Secret Redaction + Session Dedup"]
  PK --> M["3-Tool MCP Server<br/>pack_context · impact_radius · expand"]
  M --> AG["Claude Code · Codex · VS Code Copilot"]
```

## Quick Start

### Install

**Windows (pip + venv):**

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
```

**macOS / Linux (pip + venv):**

```bash
python3.11 -m venv .venv
./.venv/bin/python -m pip install -e .
```

**With `uv` (any platform):**

```bash
uv pip install -e .
uv run repohop index .
```

### CLI

```bash
repohop index [path] [--full] [--git-cochange]   # build/refresh .repohop/index.db
repohop pack "<query>" [--budget 4000] [--active path] [--json]
repohop impact "<target>" [--depth 2] [--budget 3000] [--json]
repohop expand "<target>" [--mode body|scope|grep]
repohop stats [path]                              # index statistics
repohop viz [--format html|mermaid|dot] [--target <symbol>] [--depth 2] [--types Function,EnvVar] [--max-nodes 150] [--out file]
repohop mcp [path]                                # stdio MCP server for one repository
```

Notes: `viz` runs against the repository in the current working directory and writes a
self-contained interactive HTML graph to `.repohop/graph.html` by default (mermaid/dot print
to stdout unless `--out` is given). `index --full` rebuilds from scratch; `--git-cochange`
adds edges from git history.

## Agent Integration (MCP)

RepoHop exposes exactly three tools over stdio MCP. One server instance serves exactly one
repository — the repo root is the argument at server start. Index the target repo once
(`repohop index .`) before registering; dirty-file sync then keeps it current automatically.

### Claude Code

**User scope (one command):**

```powershell
claude mcp add repohop -- <PATH_TO_REPOHOP>\.venv\Scripts\repohop.exe mcp <PATH_TO_TARGET_REPO>
```

```bash
claude mcp add repohop -- <PATH_TO_REPOHOP>/.venv/bin/repohop mcp <PATH_TO_TARGET_REPO>
```

**Project scope** (writes `.mcp.json`, shareable with the team):

```powershell
claude mcp add --scope project repohop -- <PATH_TO_REPOHOP>\.venv\Scripts\repohop.exe mcp .
```

**Verify:** run `/mcp` — `repohop` should show as connected with 3 tools:
`pack_context`, `impact_radius`, `expand`.

**Recommended `CLAUDE.md` snippet:**

```markdown
## Context retrieval
Before reading files for a task, call the repohop `pack_context` MCP tool with the task
description as the query (budget_tokens 2000-4000). Use `expand` only when a Tier B/C
pointer is not enough. Before any refactor or deletion, call `impact_radius` on the
target symbols. Pass the same session_id for all tool calls within one conversation.
```

### OpenAI Codex (CLI, Desktop App & IDE Extension)

**CLI registration:**

```powershell
codex mcp add repohop -- <PATH_TO_REPOHOP>\.venv\Scripts\repohop.exe mcp <PATH_TO_TARGET_REPO>
```

**Direct TOML config** (global `~/.codex/config.toml`, or project-scoped
`.codex/config.toml` for **trusted projects only**):

```toml
# Windows
[mcp_servers.repohop]
command = "C:\\path\\to\\RepoHop\\.venv\\Scripts\\repohop.exe"
args = ["mcp", "C:\\path\\to\\target-repo"]
```

```toml
# macOS / Linux
[mcp_servers.repohop]
command = "/path/to/RepoHop/.venv/bin/repohop"
args = ["mcp", "/path/to/target-repo"]
```

**Verify:** `codex mcp list`, or `/mcp` inside a Codex session.

**Recommended `AGENTS.md` snippet:**

```markdown
## Context retrieval
Start every task by calling the repohop MCP tool `pack_context` with the task
description. Prefer its Tier B signatures and Tier C pointers over opening whole
files; call `expand` for full symbol bodies when needed, and `impact_radius`
before refactors. Reuse one session_id per conversation.
```

### VS Code (GitHub Copilot — MCP agent mode)

Create `.vscode/mcp.json` in the workspace:

```json
{
  "servers": {
    "repohop": {
      "type": "stdio",
      "command": "<PATH_TO_REPOHOP>\\.venv\\Scripts\\repohop.exe",
      "args": ["mcp", "${workspaceFolder}"]
    }
  }
}
```

If your VS Code version does not expand `${workspaceFolder}` in MCP args, substitute an
absolute path to the target repository.

**Steps:**

1. Command Palette → **MCP: List Servers** → start `repohop` (VS Code may also prompt on first chat use).
2. Open **Copilot Chat** → switch to **Agent** mode.
3. Open the tools picker and enable the `repohop` tools (`pack_context`, `impact_radius`, `expand`).

**Recommended `.github/copilot-instructions.md` snippet:**

```markdown
Use the repohop `pack_context` MCP tool as the first step for any code question or
change task; use `expand` for full symbol bodies and `impact_radius` before refactors.
Do not read whole files when pack_context output is sufficient.
```

### CLI fallback (any agent without MCP)

```bash
repohop index .
repohop pack "<task description>" --budget 3000 --json
```

Paste the JSON into the agent's context, or let the agent run the command via its shell tool.

## The 3-Tool MCP Contract

| Tool | Parameters | Returns |
|---|---|---|
| `pack_context` | `query: str`, `active_files: list[str] = []`, `budget_tokens: int = 4000`, `session_id: str? = None`, `known_symbols: dict? = None`, `refresh: bool = False` | `tier_a` (full bodies), `tier_b` (signatures), `tier_c` (pointers), `tokens_used`, `budget_tokens`, `confidence`, `fallback_matches`, `omitted_edges` — all redacted |
| `impact_radius` | `targets: list[str]`, `depth: int = 2`, `budget_tokens: int = 3000` | `reverse_callers`, `affected_tests`, `linked_routes_tables_env`, per-target breakdown |
| `expand` | `targets: list[str]`, `mode: str = "body"` (`body` \| `scope` \| `grep`) | Symbol expansions: full bodies, code scopes, or safe grep matches — redacted |

`session_id` enables cross-turn dedup: unchanged symbols arrive as `[unchanged:]` stubs,
edited ones as `[modified:]` stubs. `refresh: true` bypasses stubs for full context.

## Lightweight Ontology & Edge Provenance

**Node types:** `File`, `Module`, `Class`, `Interface`, `Function`, `Method`, `Type`,
`Test`, `APIEndpoint`, `DBTable`, `EnvVar`, `ConfigKey`.
(In the benchmark fixture, the parser produced Function, Module, File, Interface,
EnvVar, and APIEndpoint nodes; Class/Method/Test require grammars or call patterns
RepoHop does not yet extract — see Limitations.)

**Provenance weights** (used by the PPR ranker, `src/repohop/config.py`):

| Provenance | Weight | Meaning |
|---|---|---|
| `explicit_ast` | 1.0 | Direct tree-sitter edge (defines/imports/calls within a file) |
| `resolved_symbol` | 0.85 | Import resolved to a concrete cross-file symbol |
| `git_cochange` | 0.55 | Files that co-change in git history (opt-in `--git-cochange`) |
| `inferred_adapter` | 0.50 | Regex adapter edge (env reads, routes, SQL tables) |
| `ambiguous_ast` | 0.25 | Name-based match with unresolved imports — treat as weak |

## Benchmark Results (`react_testing/`)

Research-grade evaluation on **BrewHub**, a React 18 + TypeScript + Vite coffee-shop
frontend (24 source files, 1,093 LOC): 12 gold-standard tasks × budgets
{1000, 2000, 4000} = 36 measured packs, plus a 3-turn live session experiment with
3 real committed code edits. Every number below is measured at runtime — see
[`react_testing/eval_results/methodology_notes.md`](react_testing/eval_results/methodology_notes.md)
for environment, token formula, and threats to validity.

| Metric | Measured value |
|---|---|
| Index | 30 files, 96 nodes, 138 edges, 249,856 B DB, 8,654 ms full index (parse: 25 ok / 5 skipped) |
| Symbol recall | **0.9833** (11/12 tasks perfect; cross-boundary task 0.8) |
| File recall | 0.75 |
| Symbol precision / F1 | 0.0869 / 0.1589 |
| File precision / F1 | 0.2279 / 0.3449 |
| MRR | 0.3689 |
| Tokens per pack (mean) | **320.1** vs whole repo 9,882 (**96.8% saved**, 31.7×) vs naive per-task baseline mean 1,444.8 (**74.3% saved**, 4.6×) |
| Budget behavior | retrieval is budget-independent here — token counts byte-identical at 1000/2000/4000 (budget never binds on a small repo) |
| Pack latency (n=36) | mean 164.9 ms, median 141.9 ms, p95 237.5 ms; clean-tree sync 41.8 ms |
| Session dedup | Turn 1: 335 tok → Turn 2: **207 tok (−38.2%**, 23 stubs) → Turn 3 after 3 edits: 346 tok (16 unchanged + 7 modified stubs, sync caught 6 changed files) |
| Hard budget invariant | **25/25** queries ≤ budget (500–4000) |
| Security audit | planted fake secret: **0 hits** in `index.db`(+wal/shm) bytes; absent from `pack_context` output (even when the query *is* the secret) and from `expand` grep; only env var *names* indexed |
| Confidence calibration | high: n=27, mean recall 0.978 · medium: n=9, mean recall 1.0 (labels not monotonic with recall on this fixture) |
| Hub check | 8-fan-in `logger.ts` hub: appeared in some tier in 6/36 packs, in Tier A 0/36 (see Limitations) |

**Token usage per query** (RepoHop estimator, mean tokens):

```mermaid
xychart-beta
    title "Token Usage per Query (mean)"
    x-axis ["Whole Repo", "Naive Baseline (avg)", "RepoHop Pack (avg)"]
    y-axis "Tokens" 0 --> 10000
    bar [9882, 1445, 320]
```

**Retrieval metrics** (percent, 36 packs):

```mermaid
xychart-beta
    title "Retrieval Metrics (%)"
    x-axis ["Symbol Recall", "File Recall", "MRR", "File Precision", "Symbol Precision"]
    y-axis "Percent" 0 --> 100
    bar [98.3, 75.0, 36.9, 22.8, 8.7]
```

Artifacts (all reproducible via `run_benchmark.py`):
[`raw_results.json`](react_testing/eval_results/raw_results.json) ·
[`results.csv`](react_testing/eval_results/results.csv) ·
[`summary_tables.md`](react_testing/eval_results/summary_tables.md) ·
[`latex_tables.tex`](react_testing/eval_results/latex_tables.tex) ·
[`methodology_notes.md`](react_testing/eval_results/methodology_notes.md)

> **Re-running the benchmark from a fresh clone:** the fixture ships as a plain directory.
> Dirty-file-sync measurements require it to be its own git repository — run
> `git init` inside `react_testing/` first (and keep the working tree clean before
> Metric A/B runs). The recorded artifacts were produced with the fixture as an
> independent repo on Windows 11 / Python 3.11.9.

## Known Limitations & Roadmap

Measured honestly during the benchmark (details in `eval_results/`):

- **Recall-first retrieval, low symbol precision** (~8.7%): on small repos the budget never
  binds, so packs return ~34 symbols where ~3–5 are gold. Per-tier caps / relative-score
  cutoffs are the planned fix.
- **`impact_radius` over-reports**: `affected_tests` and linked virtual nodes are collected
  repo-wide instead of target-scoped (all targets return identical lists). Targeted fix planned.
- **Tier A can be empty**: `File`/`Module` nodes and `module:` pseudo-edges consume the top
  rank slots, so full-body slices were never emitted on this fixture (0/36 packs).
- **Name-based call fallback**: unresolved imports fall back to `ambiguous_ast` (weight 0.25);
  optional SCIP integration is planned for larger repos.
- **Regex adapters can false-positive** on prose/comments (SQL/route/env patterns).
- **Sync blind spots**: committed-but-unindexed edits are invisible to dirty sync; deleting
  an *untracked* file leaves orphan index rows.
- **Parser gaps on modern frontend code**: no `reads_env` edges for `import.meta.env` (Vite),
  no `tested_by` edges for arrow-function `it()` callbacks, arrow-const components not captured.
- **Non-`.env` hardcoded secrets** rely on output redaction patterns, not full secret scanning.
- **Next milestone:** benchmark on a 300–1,000+ file open-source repository to measure real
  budget pruning and multi-turn dedup wins at scale.

## Running Tests & Benchmarks

```powershell
# Unit tests (21 passing)
pytest -q

# Lightweight eval harness
python -m eval.harness .

# Full research benchmark (writes raw_results.json, results.csv, summary_tables.md, latex_tables.tex)
cd react_testing
..\\.venv\\Scripts\\python.exe eval_results/run_benchmark.py
```

Fixture app checks (Node 18+): `cd react_testing && npm install && npm run build && npm test`
(15/15 passing at benchmark time).

### Project structure

```
RepoHop/
├── pyproject.toml
├── src/repohop/
│   ├── cli.py  mcp_server.py  config.py  paths.py  viz.py
│   ├── index/    builder · sync · resolver · git_history
│   ├── ingest/   walker · env_parser · hasher
│   ├── parse/    treesitter_py · treesitter_ts · adapters · registry
│   ├── pack/     packer · formatter · confidence · fallback · tokens
│   ├── rank/     pagerank (hub-dampened k-hop PPR)
│   └── store/    SQLite WAL + FTS5 database
├── tests/        pytest suite (21 tests)
├── eval/         lightweight harness (harness.py, sample_tasks.json)
├── react_testing/          BrewHub React+TS benchmark fixture
│   ├── src/ tests/ vite.config.ts package.json .env.example
│   └── eval_results/       run_benchmark.py · run_phase3.py · tasks.json · artifacts
└── README.md
```

## License

TBD — this repository does not yet contain a `LICENSE` file. Choose and add a license
before making the repository public.