import re
from ..store.db import Database


def identifier_tokens(query: str) -> list[str]:
    raw = re.findall(r"[A-Za-z_][A-Za-z0-9_.]*", query)
    tokens = []
    for token in raw:
        token = token.strip(".")
        tokens.append(token)
        tokens.extend(re.findall(r"[A-Z]+(?=[A-Z][a-z]|\d|\b)|[A-Z]?[a-z]+|[A-Za-z]+|\d+", token))
    return list(dict.fromkeys(t.lower() for t in tokens if len(t) >= 2))


def sanitize_fts(query: str) -> str:
    tokens = re.findall(r"[A-Za-z_][A-Za-z0-9_]*", query)
    return " OR ".join(f'"{token}"' for token in tokens if token)


def find_seeds(db: Database, query: str, active_files: list[str] | None = None,
               limit: int = 20) -> tuple[list[tuple[str, float]], str]:
    active = {f.replace("\\", "/").lstrip("./") for f in (active_files or [])}
    tokens = identifier_tokens(query)
    exact: dict[str, float] = {}
    rows = db.conn.execute(
        "SELECT id,name,qualname,file_path,signature,docstring,content_hash FROM nodes"
    ).fetchall()
    qlow = query.lower()
    for row in rows:
        score = 0.0
        name = (row["name"] or "").lower()
        qual = (row["qualname"] or "").lower()
        file_path = (row["file_path"] or "").lower()
        hay = f"{name} {qual} {file_path}"
        if name == qlow or qual == qlow:
            score += 5.0
        for token in tokens:
            if token in name:
                score += 2.0
            if token in qual:
                score += 1.5
            if token in file_path:
                score += 1.0
        if row["file_path"] in active:
            score += 1.5
        if score > 0:
            exact[row["id"]] = score

    fts_query = sanitize_fts(query)
    if fts_query:
        try:
            fts_rows = db.conn.execute("""
                SELECT node_id,
                       bm25(symbols_fts, 8.0, 6.0, 3.0, 1.0, 0.5, 0.5, 0.2) AS score
                FROM symbols_fts WHERE symbols_fts MATCH ?
                ORDER BY score LIMIT ?
            """, (fts_query, limit)).fetchall()
            for row in fts_rows:
                exact[row["node_id"]] = exact.get(row["node_id"], 0.0) - float(row["score"])
        except Exception:
            pass

    ranked = sorted(exact.items(), key=lambda item: (-item[1], item[0]))[:limit]
    if not ranked:
        return [], "low"
    top = ranked[0][1]
    gap = top - (ranked[1][1] if len(ranked) > 1 else 0.0)
    coverage = sum(1 for token in tokens if any(token in str(rid).lower() for rid, _ in ranked[:5]))
    if top >= 4.0 and gap >= 1.0:
        confidence = "high"
    elif top >= 2.0 or coverage >= 1:
        confidence = "medium"
    else:
        confidence = "low"
    return ranked, confidence
