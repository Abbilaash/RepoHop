from typing import Protocol
from pathlib import Path
from .models import ParseResult


class Parser(Protocol):
    def parse(self, root: Path, path: Path) -> ParseResult: ...
