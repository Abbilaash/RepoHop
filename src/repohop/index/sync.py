import subprocess
from pathlib import Path

from ..paths import relative_posix
from ..ingest.hasher import sha256_file
from ..store.db import Database


def changed_paths(root: Path, db: Database) -> tuple[list[Path], list[str], dict[str, str]]:
    root = root.resolve()
    changed: set[Path] = set()
    deleted: set[str] = set()
    git_result = None
    try:
        git_result = subprocess.run(
            ["git", "-C", str(root), "status", "--porcelain", "--untracked-files=all"],
            capture_output=True, text=True, check=False, timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired):
        pass
    if git_result and git_result.returncode == 0:
        for line in git_result.stdout.splitlines():
            if len(line) < 4:
                continue
            status, raw = line[:2], line[3:].strip()
            if " -> " in raw:
                raw = raw.split(" -> ", 1)[1]
            path = root / raw
            if "D" in status:
                deleted.add(relative_posix(root, path))
            elif path.exists():
                changed.add(path)
    else:
        from ..ingest.walker import walk_files
        indexed = {row["path"]: row for row in db.conn.execute("SELECT * FROM files").fetchall()}
        existing_paths = set()
        for path in walk_files(root):
            existing_paths.add(relative_posix(root, path))
            rel = relative_posix(root, path)
            row = indexed.get(rel)
            if row is None or path.stat().st_mtime_ns != row["mtime_ns"] or path.stat().st_size != row["size_bytes"]:
                changed.add(path)
        indexed_paths = set(indexed)
        deleted.update(indexed_paths - existing_paths)

    dirty_hashes: dict[str, str] = {}
    candidates: list[Path] = []
    for path in sorted(changed):
        try:
            rel = relative_posix(root, path)
            sha = sha256_file(path)
            row = db.get_file(rel)
            if row is None or row["sha256"] != sha:
                candidates.append(path)
                dirty_hashes[rel] = sha
        except OSError:
            deleted.add(relative_posix(root, path))
    return candidates, sorted(deleted), dirty_hashes


def sync_index(root: Path, db: Database) -> dict:
    from ..ingest.walker import should_index
    from ..ingest.env_parser import env_keys
    from ..parse.registry import parse_file
    from ..config import Config

    root = root.resolve()
    candidates, deleted, hashes = changed_paths(root, db)
    parsed = 0
    for rel in deleted:
        db._delete_file(rel)
        parsed += 1
    for path in candidates:
        rel = relative_posix(root, path)
        if not should_index(root, path, Config()):
            db._delete_file(rel)
            continue
        stat = path.stat()
        sha = hashes.get(rel, sha256_file(path))
        if path.name.lower().startswith(".env"):
            db.replace_env_file(rel, sha, stat.st_mtime_ns, stat.st_size, env_keys(path))
        elif path.suffix.lower() in {".yaml", ".yml"}:
            db.replace_yaml_keys(rel, sha, stat.st_mtime_ns, stat.st_size, env_keys(path))
        else:
            result = parse_file(root, path)
            db.replace_file(rel, sha, stat.st_mtime_ns, stat.st_size,
                            path.suffix.lower().lstrip("."), result)
        parsed += 1
    db.conn.commit()
    return {"changed": len(candidates), "deleted": len(deleted), "parsed": parsed,
            "files": [relative_posix(root, path) for path in candidates]}
