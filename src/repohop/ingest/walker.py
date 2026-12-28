from pathlib import Path
from typing import Iterator
from gitignore_parser import parse_gitignore
from ..config import Config
from ..paths import relative_posix


BUILTIN_IGNORES = (
    ".git", ".repohop", "node_modules", "dist", "build",
    "__pycache__", ".venv", "venv", "target",
)
LOCK_SUFFIXES = (".lock",)


def should_index(root: Path, path: Path, config: Config = Config()) -> bool:
    rel = relative_posix(root, path)
    parts = rel.split("/")
    if any(part in BUILTIN_IGNORES for part in parts):
        return False
    if path.name in {"package-lock.json", "pnpm-lock.yaml", "yarn.lock", "uv.lock"}:
        return False
    if path.suffix.lower() in {".lock"}:
        return False
    try:
        if path.stat().st_size > config.max_file_bytes:
            return False
        data = path.read_bytes()
    except (OSError, PermissionError):
        return False
    if b"\x00" in data:
        return False
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return False
    lines = text.splitlines()
    if lines:
        avg = sum(len(line) for line in lines) / len(lines)
        if avg > config.minified_avg_line_chars:
            return False
    return True


def walk_files(root: Path, config: Config = Config()) -> Iterator[Path]:
    root = root.resolve()
    gitignore = root / ".gitignore"
    matcher = parse_gitignore(str(gitignore)) if gitignore.exists() else None
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel = relative_posix(root, path)
        if matcher and matcher(str(path)):
            continue
        if should_index(root, path, config):
            yield path
