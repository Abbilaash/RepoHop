import time
from pathlib import Path

from ..config import Config
from ..ingest.walker import walk_files
from ..ingest.hasher import sha256_file
from ..ingest.env_parser import env_keys
from ..parse.registry import parse_file
from ..paths import relative_posix
from ..store.db import Database


def build_index(root: Path, full: bool = False, git_cochange: bool = False) -> dict:
    started = time.perf_counter()
    root = root.resolve()
    db = Database(root)
    db.set_meta("repo_root", str(root))
    if full:
        db.conn.execute("DELETE FROM symbols_fts")
        db.conn.execute("DELETE FROM edges")
        db.conn.execute("DELETE FROM nodes")
        db.conn.execute("DELETE FROM files")
        db.conn.commit()

    existing: set[str] = set()
    parsed_files = 0
    for path in walk_files(root, Config()):
        rel = relative_posix(root, path)
        existing.add(rel)
        sha = sha256_file(path)
        row = db.get_file(rel)
        stat = path.stat()
        if not full and row and row["sha256"] == sha:
            continue
        if path.name.lower().startswith(".env") or path.name.lower() == ".env":
            db.replace_env_file(rel, sha, stat.st_mtime_ns, stat.st_size, env_keys(path))
        elif path.suffix.lower() in {".yaml", ".yml"}:
            db.replace_yaml_keys(rel, sha, stat.st_mtime_ns, stat.st_size, env_keys(path))
        else:
            result = parse_file(root, path)
            db.replace_file(rel, sha, stat.st_mtime_ns, stat.st_size,
                            path.suffix.lower().lstrip("."), result)
        parsed_files += 1

    db.prune_missing(existing)
    if git_cochange:
        from .git_history import add_git_cochange
        add_git_cochange(root, db)
    elapsed = round((time.perf_counter() - started) * 1000, 2)
    db.close()
    return {"parsed_files": parsed_files, "elapsed_ms": elapsed}
