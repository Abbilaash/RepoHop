# Methodology Notes — RepoHop Evaluation on BrewHub

Everything in this file was measured or observed during the experiment run.
No numbers here are estimates or transcriptions from other runs.

## 1. Environment (measured at run time)

| Component | Version |
|---|---|
| OS | Windows 11 Home Single Language, build 10.0.26300 |
| Python | 3.11.9 (`A:\PROJECTS\RepoHop\.venv\Scripts\python.exe`) |
| repohop (local, editable) | installed from `A:\PROJECTS\RepoHop` (git `main` @ 2011404) |
| tree-sitter | 0.25.2 (measured via `importlib.metadata.version`) |
| mcp | 1.30.0 (measured via `importlib.metadata.version`) |
| Node.js | v24.16.0 (`node --version`) |
| npm | 12.2.0 (`npm --version`) |
| git | 2.43.0 (`git --version`) |
| React / TypeScript / Vite / Vitest | react 18.3.1, typescript 5.x, vite 5.4.21, vitest 2.x |

All RepoHop API calls go through the venv Python with `sys.path.insert(0, r"A:\PROJECTS\RepoHop\src")`,
so the benchmark always measures the local source tree, not a stale wheel.

## 2. Fixture

- `react_testing/` is an independent git repository (required so RepoHop's
  `repo_root()` resolves to the fixture instead of the parent RepoHop checkout).
- BrewHub: React 18 + TypeScript + Vite coffee-shop frontend.
  23 tracked source files (src/**, tests/**, vite.config.ts).
- Components are written as `export function` declarations, NOT arrow-function
  consts, because RepoHop's TS grammar does not capture arrow consts or `it()`
  callbacks (verified during indexing; see §6 Known issues).
- `.env` / `.env.example` contain a deliberately fake secret
  (`VITE_DEMO_API_KEY`, value `sk-test-fake-do-not-leak-12345`) used as the
  hygiene canary. It appears in no measured artifact.

## 3. Token estimator (RepoHop's own, used unmodified)

```
words  = len(re.findall(r"\b[\w_./:-]+\b|[^\w\s]", text))
tokens = max(1, int(words * 1.15))
```
`repohop.pack.tokens.estimate_tokens`. The budget gate inside the packer is
`used + text_tokens > int(budget / 1.15)`. All `tokens_used` values reported are
what RepoHop itself reports; no external tokenizer is involved.

`T_repo` = estimate_tokens over all src/**/*.{ts,tsx,css} + tests/**/*.ts +
vite.config.ts files at benchmark time. Per-task `T_baseline` = estimate_tokens
over the task's declared `baseline_files` (the files a human would have to read
to do the task) — this is the "what a naive agent would read" counterfactual.

## 4. Workload

- **12 gold-standard tasks** (`tasks.json`), each with a verified list of
  `gold_symbols` (symbol qualnames) and `baseline_files`. Categories:
  exact-name ×2, natural-language ×3, multi-file ×4, refactor ×2,
  cross-boundary ×1.
- **Metric A (accuracy)**: for each task × budget ∈ {1000, 2000, 4000}, run
  `pack_context(query, budget)` with no session, map returned tier text back to
  node IDs via the DB (qualname / (file_path, name) join), then compute
  recall/precision/F1 at symbol level and file level, and MRR over the
  ordered tier list. Budget 500 is excluded from accuracy stats (too small to
  hold context) but covered by the hard-invariant check.
- **Metric B (tokens/latency)**: tokens_used, compression vs T_baseline and vs
  T_repo, savings %, pack latency distribution; clean-tree sync latency (5 runs);
  3-turn session experiment (`phase3_turns.json`) with 3 real committed code
  edits between turns (oat-milk surcharge, free-delivery banner,
  case-insensitive coupon matching).
- **Metric C (impact)**: `impact_radius` on `formatPrice`, `calculateTotals`,
  `OrderSummary`, with a noise audit (see §6).
- **Metric D (invariants)**: hard budget check over 25 varied queries ×
  budgets {500, 1000, 2500, 4000} (cycled); secret byte-scan of
  `index.db` + `-wal` + `-shm` after WAL checkpoint, plus packing a query that
  *is* the secret and an `expand(..., "grep")` on the env node; dirty-sync
  accuracy via temp add/delete of a probe file; parse-status counts.

## 5. Reproduction

From `A:\PROJECTS\RepoHop\react_testing`:

```
npm install
npm run build          # tsc --noEmit && vite build
npm test               # vitest run
A:\PROJECTS\RepoHop\.venv\Scripts\python.exe eval_results/run_benchmark.py
```

The benchmark script performs a full fresh index (`build_index(full=True)`)
first, so all index numbers in `raw_results.json` are from the same run.
Phase 3 numbers (`phase3_turns.json`) were captured live during the session
experiment and are read back by the script, not regenerated.

Determinism caveats: node IDs are deterministic (POSIX-relative path +
qualname); `pack_context` output is deterministic given the same DB state;
wall-clock latencies vary by run and are reported with n and percentiles.

## 6. Known issues observed (RepoHop core left UNMODIFIED per constraints)

1. **`impact_radius` global leak** — `affected_tests` and
   `linked_routes_tables_env` are collected repo-wide, not filtered to the
   target's subgraph. Flagged, not hidden: every target returns the same full
   test/route/env lists regardless of relevance.
2. **Empty Tier A** — `File`/`Module` nodes and `module:<import-text>`
   pseudo-edges occupy the top-5 rank slots (skipped via `continue`, but still
   consuming rank indices), so Tier A (full bodies) is empty in every pack in
   this benchmark. Measured and reported, not patched.
3. **Committed-edits sync blind spot** — dirty sync keys off `git status`;
   edits that are *committed* between queries are invisible to it. Observed
   live during Phase 3 Turn 3 (fixed by resetting the commit for measurement).
4. **No `reads_env` edges for Vite apps** — the env adapter matches
   `os.getenv`/`process.env.NAME` only, not `import.meta.env.*`; EnvVar nodes
   exist but no call-site edges point to them in this fixture.
5. **No `tested_by` edges** — `it()` callbacks are arrow functions and are not
   captured by the TS grammar, so test→symbol edges cannot be inferred.
6. **`.repohop/` not auto-ignored in git-status sync candidates** — the
   fixture needed `.repohop/` in its own `.gitignore` to stop DB files appearing
   as dirty candidates.
7. **Untracked-file deletions leave orphans** — `changed_paths` (sync.py) keys
   off `git status --porcelain --untracked-files=all`, which cannot report the
   deletion of a never-tracked file; the mtime/size-fallback deletion check only
   runs when git is unavailable. Measured with a probe file: add detected,
   delete NOT detected, orphan node + file row persisted in the DB.

Budget note: per-task token counts were byte-identical across budgets
1000/2000/4000 — retrieval is budget-independent and the budget never binds in
this repo (max pack 397 tokens), so the accuracy rows coincide across budgets.
Confidence labels were not monotonic with recall: the only "high"-confidence
task below recall 1.0 (xbound-orders-env, 0.8) scored worse than every
"medium" task (all 1.0).

## 7. Threats to validity

- The fixture was authored alongside the evaluation; symbol naming follows
  conventional React patterns but was chosen with RepoHop's parser in mind
  (function declarations). A corpus written in arrow-const style would degrade
  parse coverage (measured: 5 of 30 files skipped by the parser).
- `T_baseline` depends on task authorship of `baseline_files`; it measures
  "files the task plausibly requires", not an exhaustive human reading set.
- Latency numbers are single-machine, Windows, cold-index included in the
  index measurement only; p95 over n=36 packs.
- The benchmark maps packed text back to node IDs through the DB join;
  virtual nodes (`env:`, `route:`) resolve by qualname only and unresolved
  strings are preserved in `raw_results.json` as `<unresolved:...>`.