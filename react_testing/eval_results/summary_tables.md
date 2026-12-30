# RepoHop Benchmark — BrewHub React/TS Frontend

All numbers measured at runtime by `run_benchmark.py`. No estimates.

## Table 1: Repository & Index Statistics

| Metric | Value |
|---|---|
| Source files (src+tests+config) | 24 |
| Lines of code (source files) | 1093 |
| Files tracked in index | 30 |
| Nodes | 96 |
| Edges | 138 |
| Node types | {"APIEndpoint": 2, "EnvVar": 4, "File": 23, "Function": 36, "Interface": 8, "Module": 23} |
| Edges by provenance | {"explicit_ast": 136, "inferred_adapter": 2} |
| Parse status | {"ok": 25, "skipped": 5} |
| DB size (bytes) | 249856 |
| Full index elapsed | 8654.18 ms |

## Table 2: Retrieval Accuracy & Token Reduction by Budget

| Budget | recall@sym | precision@sym | F1@sym | recall@file | precision@file | F1@file | MRR | mean tokens_used | compression vs baseline | savings vs baseline % |
|---|---|---|---|---|---|---|---|---|---|---|
| 1000 | 0.9833 | 0.0869 | 0.1589 | 0.75 | 0.2279 | 0.3449 | 0.3689 | 320.0833 | 4.5983x | 74.32% |
| 2000 | 0.9833 | 0.0869 | 0.1589 | 0.75 | 0.2279 | 0.3449 | 0.3689 | 320.0833 | 4.5983x | 74.32% |
| 4000 | 0.9833 | 0.0869 | 0.1589 | 0.75 | 0.2279 | 0.3449 | 0.3689 | 320.0833 | 4.5983x | 74.32% |

Pack latency (n=36): mean 164.93 ms, median 141.85 ms, p95 237.48 ms. Clean-tree sync: mean 41.8 ms.

Confidence calibration (mean symbol recall by label): {"high": {"mean_recall_sym": 0.9778, "n": 27}, "medium": {"mean_recall_sym": 1.0, "n": 9}}
Note: per-task token counts are byte-identical across all three budgets — retrieval is budget-independent and the budget never binds in this repo (max pack 397 tokens at budget 4000), so accuracy/compression rows coincide. Confidence labels are NOT monotonic with recall here: the only 'high'-confidence task with recall < 1.0 (xbound-orders-env, 0.8) scored worse than every 'medium' task (all 1.0).

## Table 3: Breakdown by Query Category

| Category | recall@sym | precision@sym | F1@sym | MRR | compression vs baseline |
|---|---|---|---|---|---|
| cross-boundary | 0.8 | 0.093 | 0.1667 | 0.25 | 2.51x |
| exact | 1.0 | 0.0858 | 0.1565 | 0.625 | 3.025x |
| multi-file | 1.0 | 0.0893 | 0.1631 | 0.2977 | 6.19x |
| natural-language | 1.0 | 0.0793 | 0.146 | 0.2454 | 3.9767x |
| refactor | 1.0 | 0.0917 | 0.1681 | 0.5 | 4.965x |

## Table 4: Multi-Turn Session Deduplication

| Turn | Scenario | tokens_used | unchanged stubs | modified stubs | wall ms (incl sync) |
|---|---|---|---|---|---|
| 1 | initial pack (cold) | 335 | 0 | 0 | 324.05 |
| 2 | repeat pack, no edits | 207 | 23 | 0 | 363.13 |
| 3 | post-edit pack (dirty sync) | 346 | 16 | 7 | 534.59 |

Turn-2 dedup saving vs Turn 1: 38.2% (335 -> 207 tokens, all 23 items stubbed).

## Table 5: System Invariants & Security Audit

| Check | Result |
|---|---|
| Hard budget invariant (tokens_used <= budget) | 25/25 |
| Secret value hits in index.db/-wal/-shm bytes | 0 |
| Secret in pack_context output | False |
| Secret in expand grep output | False |
| EnvVar names indexed (keys only) | VITE_API_BASE_URL, VITE_DEMO_API_KEY, VITE_LOYALTY_ENABLED, VITE_STORE_CURRENCY |
| Temp-file add detected by sync | True |
| Temp-file delete detected by sync (UNTRACKED file) | False |
| Parse status breakdown | {"ok": 25, "skipped": 5} |
| logger.ts appearing in Tier A (all 36 runs) | 0 |
| logger.ts appearing in any tier (all 36 runs) | 6 |

## Metric C: Impact Radius Audit

- **formatPrice**: 1 reverse caller edges, 6 affected_tests entries, 6 linked virtual nodes (49.07 ms)
- **calculateTotals**: 1 reverse caller edges, 6 affected_tests entries, 6 linked virtual nodes (49.26 ms)
- **OrderSummary**: 1 reverse caller edges, 6 affected_tests entries, 6 linked virtual nodes (49.22 ms)

Noise audit: affected_tests and linked_routes_tables_env are populated from ALL nodes in the repo, not filtered to the target subgraph (known impact_radius limitation; core left unmodified per experiment constraints). Repo contains 6 test-named nodes and 6 virtual (route/env/table) nodes — all of them are returned for every target regardless of relevance.

## Known Issues Observed (flagged, core left unmodified)

1. `impact_radius` returns repo-global affected_tests and virtual nodes instead of target-scoped ones (see Metric C noise audit).
2. Tier A was empty in every pack: `File`/`Module` nodes and `module:<import-text>` pseudo-edges consume the top-5 rank slots (skipped via `continue` but still burning rank indices), so no full-body edit slices were emitted in this benchmark.
3. Sync keys off `git status`: edits that are COMMITTED between queries are invisible to the dirty check (observed live during Phase 3 Turn 3 before the measurement reset).
4. `import.meta.env` reads are not captured by the env adapter (only `os.getenv` / `process.env.NAME`), so no `reads_env` edges exist for this Vite app.
5. Deleting an UNTRACKED file leaves orphan nodes/rows in the index: `changed_paths` keys off `git status --porcelain --untracked-files=all`, which cannot report the deletion of a file that was never tracked; the mtime/size-fallback deletion check only runs when git is unavailable. Measured: probe file add detected, delete NOT detected, orphan node persisted in DB after re-sync.
