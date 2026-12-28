import re
from pathlib import Path

from ..store.db import Database
from ..paths import relative_posix
from .formatter import redact_secrets


def fallback_search(db: Database, root: Path, query: str, limit: int = 10) -> list[str]:
    terms = [t for t in re.findall(r"[A-Za-z_][A-Za-z0-9_.]*", query) if len(t) >= 2]
    pattern = re.compile("|".join(re.escape(t) for t in terms), re.I) if terms else None
    matches: list[str] = []
    for row in db.conn.execute("SELECT path FROM files").fetchall():
        rel = row["path"]
        path = root / rel
        if not path.exists() or path.name.lower().startswith(".env"):
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        safe_lines = redact_secrets(text).splitlines()
        for idx, line in enumerate(safe_lines, 1):
            if pattern and pattern.search(line):
                matches.append(f"{rel}:{idx}: {line.strip()[:200]}")
                if len(matches) >= limit:
                    return matches
    return matches
