import hashlib
from pathlib import Path

from ..store.db import Database
from ..store.session import get_sent, mark_sent
from ..index.sync import sync_index
from ..index.resolver import resolve_edges
from ..rank.seeds import find_seeds
from ..rank.pagerank import local_pagerank
from ..pack.tokens import estimate_tokens
from ..pack.formatter import tier_a, tier_b, tier_c, redact_output, redact_secrets
from ..pack.fallback import fallback_search


def _get_node(db: Database, node_id: str):
    return db.conn.execute("SELECT * FROM nodes WHERE id=?", (node_id,)).fetchone()


def _resolve_target(db: Database, target: str):
    target = target.replace("\\", "/")
    exact = db.conn.execute(
        "SELECT id FROM nodes WHERE id=? OR qualname=? OR name=? OR file_path=?",
        (target, target, target, target),
    ).fetchall()
    if exact:
        return [r["id"] for r in exact]
    return [r["id"] for r in db.conn.execute(
        "SELECT id FROM nodes WHERE name LIKE ? OR qualname LIKE ? LIMIT 20",
        (f"%{target}%", f"%{target}%"),
    ).fetchall()]


def pack_context(root: str | Path, query: str, active_files: list[str] | None = None,
                 budget_tokens: int = 4000, session_id: str | None = None,
                 known_symbols: dict[str, str] | None = None,
                 refresh: bool = False) -> dict:
    root = Path(root).resolve()
    db = Database(root)
    sync_summary = sync_index(root, db)
    resolve_edges(db)
    seeds, confidence = find_seeds(db, query, active_files)
    seed_ids = [node_id for node_id, _ in seeds]
    ranked = local_pagerank(db, seed_ids, k=2, max_nodes=400)
    tier_a_items: list[str] = []
    tier_b_items: list[str] = []
    tier_c_items: list[str] = []
    omitted: list[dict] = []
    used = 0
    budget = max(1, budget_tokens)

    for rank_index, (node_id, score) in enumerate(ranked):
        row = _get_node(db, node_id)
        if not row or row["node_type"] in {"File", "Module"}:
            continue
        source = ""
        if row["file_path"]:
            path = root / row["file_path"]
            if path.exists():
                source = path.read_text(encoding="utf-8", errors="replace")

        if rank_index < 5:
            text = tier_a(row, source)
            tier = "A"
        elif rank_index < 20:
            text = tier_b(row)
            tier = "B"
        else:
            edge_row = db.conn.execute(
                "SELECT edge_type,provenance FROM edges WHERE src=? OR dst=? LIMIT 1",
                (node_id, node_id),
            ).fetchone()
            text = tier_c(row, edge_row["edge_type"] if edge_row else "pointer",
                          edge_row["provenance"] if edge_row else "pointer")
            tier = "C"

        safe_hash = row["content_hash"] or hashlib.sha256(text.encode()).hexdigest()
        unchanged = False
        previous_hash = None
        if session_id:
            sent = get_sent(db, session_id, node_id)
            previous_hash = sent["content_hash"] if sent else None
            unchanged = previous_hash == safe_hash and not refresh
        elif known_symbols:
            previous_hash = known_symbols.get(node_id)
            unchanged = previous_hash == safe_hash and not refresh

        if unchanged:
            text = f"[unchanged: {node_id} @ lines {row['start_line']}-{row['end_line']}]"
        elif previous_hash and not refresh:
            text = f"[modified: {node_id} @ lines {row['start_line']}-{row['end_line']}]\n{text}"

        text_tokens = estimate_tokens(text)
        if used + text_tokens > int(budget / 1.15):
            omitted.append({"src": node_id, "dst": None, "reason": "budget",
                            "edge_type": "pointer", "provenance": "budget"})
            continue
        used += text_tokens
        if tier == "A":
            tier_a_items.append(text)
        elif tier == "B":
            tier_b_items.append(text)
        else:
            tier_c_items.append(text)
        if session_id:
            mark_sent(db, session_id, node_id, safe_hash, tier)

    fallback_matches = []
    if confidence == "low":
        fallback_matches = fallback_search(db, root, query)

    db.close()
    return redact_output({
        "confidence": confidence,
        "tokens_used": used,
        "budget_tokens": budget,
        "tier_a": tier_a_items,
        "tier_b": tier_b_items,
        "tier_c": tier_c_items,
        "omitted_edges": omitted,
        "fallback_matches": fallback_matches,
        "sync_summary": sync_summary,
    })


def impact_radius(root: str | Path, targets: list[str], depth: int = 2,
                  budget_tokens: int = 3000) -> dict:
    root = Path(root).resolve()
    db = Database(root)
    sync_summary = sync_index(root, db)
    ids: list[str] = []
    for target in targets:
        ids.extend(_resolve_target(db, target))
    ids = list(dict.fromkeys(ids))
    reached = set(ids)
    frontier = set(ids)
    reverse: list[dict] = []
    for _ in range(max(1, min(depth, 5))):
        if not frontier:
            break
        placeholders = ",".join("?" for _ in frontier)
        rows = db.conn.execute(
            f"SELECT src,dst,edge_type,provenance,weight FROM edges "
            f"WHERE dst IN ({placeholders})",
            tuple(sorted(frontier)),
        ).fetchall()
        next_frontier = set()
        for row in rows:
            item = dict(row)
            reverse.append(item)
            next_frontier.add(row["src"])
        reached.update(next_frontier)
        frontier = next_frontier - reached

    rows = db.conn.execute(
        "SELECT id,node_type,name,qualname,file_path,start_line,end_line FROM nodes"
    ).fetchall()
    affected_tests = []
    linked: list[dict] = []
    for row in rows:
        if row["node_type"] == "Test" or "test" in (row["name"] or "").lower():
            affected_tests.append(row["id"])
        if row["node_type"] in {"APIEndpoint", "DBTable", "EnvVar", "ConfigKey"}:
            linked.append({"id": row["id"], "node_type": row["node_type"], "name": row["name"]})

    reverse_text = [f"{r['src']} -> {r['dst']} [{r['edge_type']}, {r['provenance']}]" for r in reverse]
    result = {
        "targets": ids,
        "reverse_callers": reverse_text,
        "affected_tests": sorted(set(affected_tests)),
        "linked_routes_tables_env": sorted(linked, key=lambda x: x["id"]),
        "provenance": sorted(set(r["provenance"] for r in reverse)),
        "sync_summary": sync_summary,
    }
    db.close()
    return result


def expand(root: str | Path, targets: list[str], mode: str = "body") -> dict:
    root = Path(root).resolve()
    db = Database(root)
    sync_summary = sync_index(root, db)
    output: list[dict] = []
    for target in targets:
        ids = _resolve_target(db, target)
        for node_id in ids[:20]:
            row = _get_node(db, node_id)
            if not row:
                continue
            path = root / row["file_path"] if row["file_path"] else None
            source = path.read_text(encoding="utf-8", errors="replace") if path and path.exists() else ""
            if mode == "grep":
                matches = fallback_search(db, root, target, 20)
                output.append({"target": target, "matches": matches})
            elif mode == "scope":
                output.append({"target": target, "scope": row["scope_header"] or "", "file": row["file_path"] or "",
                               "outline": redact_secrets(source)[:4000]})
            else:
                output.append({"target": target, "body": tier_a(row, source)})
    db.close()
    return redact_output({"mode": mode, "items": output, "sync_summary": sync_summary})
