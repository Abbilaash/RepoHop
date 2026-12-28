import subprocess
from pathlib import Path

from ..store.db import Database
from ..paths import relative_posix


def add_git_cochange(root: Path, db: Database) -> int:
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), "log", "-n", "100", "--name-only", "--pretty=format:%H"],
            capture_output=True, text=True, check=False, timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        return 0
    if proc.returncode != 0:
        return 0
    commits: list[list[str]] = []
    current: list[str] = []
    for line in proc.stdout.splitlines():
        if len(line) == 40 and all(c in "0123456789abcdef" for c in line.lower()):
            if current:
                commits.append(current)
            current = []
        elif line.strip():
            current.append(line.strip())
    if current:
        commits.append(current)
    added = 0
    for files in commits:
        rels = [relative_posix(root, root / f) for f in files]
        rels = [f for f in rels if f]
        for i, left in enumerate(rels):
            left_ids = [r[0] for r in db.conn.execute(
                "SELECT id FROM nodes WHERE file_path=?", (left,)
            ).fetchall()]
            for right in rels[i+1:]:
                right_ids = [r[0] for r in db.conn.execute(
                    "SELECT id FROM nodes WHERE file_path=?", (right,)
                ).fetchall()]
                for src in left_ids:
                    for dst in right_ids:
                        db.conn.execute("""
                            INSERT OR IGNORE INTO edges(src,dst,edge_type,provenance,weight)
                            VALUES(?,?,?,?,?)
                        """, (src, dst, "co_changed_with", "git_cochange", 0.55))
                        db.conn.execute("""
                            INSERT OR IGNORE INTO edges(dst,src,edge_type,provenance,weight)
                            VALUES(?,?,?,?,?)
                        """, (src, dst, "co_changed_with", "git_cochange", 0.55))
                        added += 2
    db.conn.commit()
    return added
