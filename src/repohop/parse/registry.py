from pathlib import Path
from .base import Parser
from .models import ParseResult
from .treesitter_py import PythonParser
from .treesitter_ts import TypeScriptParser


PY_EXTS = {".py"}
TS_EXTS = {".ts", ".tsx", ".js", ".jsx"}


def get_parser(path: Path) -> Parser | None:
    if path.suffix.lower() in PY_EXTS:
        return PythonParser()
    if path.suffix.lower() in TS_EXTS:
        return TypeScriptParser()
    return None


def parse_file(root: Path, path: Path) -> ParseResult:
    parser = get_parser(path)
    if parser is None:
        return ParseResult(status="skipped")
    return parser.parse(root, path)
