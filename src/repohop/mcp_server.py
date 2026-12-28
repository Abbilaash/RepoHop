from pathlib import Path

from mcp.server.fastmcp import FastMCP

from .pack.packer import pack_context as core_pack, impact_radius as core_impact, expand as core_expand
from .pack.formatter import redact_output


def create_server(root: str | Path = ".") -> FastMCP:
    repo = Path(root).resolve()
    mcp = FastMCP("RepoHop")

    @mcp.tool()
    def pack_context(query: str, active_files: list[str] = [], budget_tokens: int = 4000,
                     session_id: str | None = None,
                     known_symbols: dict[str, str] | None = None,
                     refresh: bool = False) -> dict:
        """Pack the smallest useful symbol-level context for a coding query."""
        return redact_output(
            core_pack(repo, query, active_files, budget_tokens, session_id, known_symbols, refresh)
        )

    @mcp.tool()
    def impact_radius(targets: list[str], depth: int = 2, budget_tokens: int = 3000) -> dict:
        """Find reverse callers and linked tests, routes, tables, and environment variables."""
        return redact_output(core_impact(repo, targets, depth, budget_tokens))

    @mcp.tool()
    def expand(targets: list[str], mode: str = "body") -> dict:
        """Expand symbols as bodies, scopes, or safe grep matches."""
        return redact_output(core_expand(repo, targets, mode))

    return mcp


def serve(root: str | Path = ".") -> None:
    create_server(root).run(transport="stdio")
