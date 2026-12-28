import json
from pathlib import Path

import typer

from .paths import repo_root
from .index.builder import build_index
from .store.db import Database
from .pack.packer import pack_context, impact_radius, expand
from .mcp_server import serve
from .viz import load_graph, render_graph


app = typer.Typer(add_completion=False)


@app.command("index")
def index_cmd(path: str = typer.Argument("."), full: bool = typer.Option(False, "--full"),
              git_cochange: bool = typer.Option(False, "--git-cochange")):
    root = repo_root(path)
    result = build_index(root, full=full, git_cochange=git_cochange)
    db = Database(root)
    stats = db.stats()
    db.close()
    typer.echo(json.dumps({
        "files": stats["files"], "nodes": stats["nodes"], "edges": stats["edges"],
        "elapsed_ms": result["elapsed_ms"],
    }, sort_keys=True))


@app.command("pack")
def pack_cmd(query: str, budget: int = typer.Option(4000, "--budget"),
             active: list[str] = typer.Option([], "--active"),
             path: str = typer.Option(".", "--path"),
             json_output: bool = typer.Option(False, "--json")):
    result = pack_context(repo_root(path), query, active, budget)
    if json_output:
        typer.echo(json.dumps(result, indent=2, sort_keys=True))
    else:
        typer.echo(f"confidence: {result['confidence']}")
        typer.echo(f"tokens_used: {result['tokens_used']} / {result['budget_tokens']}")
        for label, items in (("Tier A", result["tier_a"]), ("Tier B", result["tier_b"]),
                             ("Tier C", result["tier_c"])):
            if items:
                typer.echo(f"\n## {label}")
                typer.echo("\n\n".join(items))
        if result["fallback_matches"]:
            typer.echo("\n## fallback_matches")
            typer.echo("\n".join(result["fallback_matches"]))
        if result["omitted_edges"]:
            typer.echo("\n## omitted_edges")
            typer.echo(json.dumps(result["omitted_edges"], sort_keys=True))


@app.command("impact")
def impact_cmd(target: str, depth: int = typer.Option(2, "--depth"),
               budget: int = typer.Option(3000, "--budget"), path: str = typer.Option(".", "--path"),
               json_output: bool = typer.Option(False, "--json")):
    result = impact_radius(repo_root(path), [target], depth, budget)
    if json_output:
        typer.echo(json.dumps(result, indent=2, sort_keys=True))
    else:
        typer.echo(json.dumps(result, indent=2, sort_keys=True))


@app.command("expand")
def expand_cmd(target: str, mode: str = typer.Option("body", "--mode"), path: str = typer.Option(".", "--path")):
    result = expand(repo_root(path), [target], mode)
    typer.echo(json.dumps(result, indent=2, sort_keys=True))


@app.command("stats")
def stats_cmd(path: str = typer.Argument(".")):
    root = repo_root(path)
    db = Database(root)
    result = db.stats()
    db.close()
    typer.echo(json.dumps(result, indent=2, sort_keys=True))


@app.command("mcp")
def mcp_cmd(path: str = typer.Argument(".")):
    serve(repo_root(path))


@app.command("viz")
def viz_cmd(
    format: str = typer.Option("html", "--format"),
    target: str | None = typer.Option(None, "--target"),
    depth: int = typer.Option(2, "--depth"),
    types: str | None = typer.Option(None, "--types"),
    out: str | None = typer.Option(None, "--out"),
    max_nodes: int = typer.Option(150, "--max-nodes"),
):
    root = repo_root(".")
    graph = load_graph(root, target=target, depth=depth, types=types, max_nodes=max_nodes)
    rendered = render_graph(graph, format=format)
    output_path = Path(out) if out else (root / ".repohop" / "graph.html" if format == "html" else None)
    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(rendered, encoding="utf-8")
        typer.echo(f"Visualization written to {output_path.resolve()}")
    else:
        typer.echo(rendered, nl=False)


def main():
    app()


if __name__ == "__main__":
    main()
