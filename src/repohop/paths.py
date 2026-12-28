from pathlib import Path
import os


def normalize_posix(path: str | os.PathLike[str]) -> str:
    text = str(path).replace("\\", "/")
    if text.startswith("./"):
        text = text[2:]
    return text.rstrip("/") or "."


def repo_root(path: str | os.PathLike[str] | None = None) -> Path:
    start = Path(path or os.getcwd()).resolve()
    if start.is_file():
        start = start.parent
    for candidate in (start, *start.parents):
        if (candidate / ".git").exists() or (candidate / "pyproject.toml").exists():
            return candidate
    return start


def relative_posix(root: Path, path: Path) -> str:
    try:
        rel = path.resolve().relative_to(root.resolve())
    except ValueError:
        rel = Path(normalize_posix(path))
    return normalize_posix(rel.as_posix())
