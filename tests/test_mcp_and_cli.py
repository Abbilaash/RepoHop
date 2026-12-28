import asyncio
from repohop.mcp_server import create_server
from repohop.cli import app
from repohop.index.builder import build_index
from typer.testing import CliRunner


def test_mcp_exactly_three_tools():
    server = create_server(".")
    tools = asyncio.run(server.list_tools())
    assert {tool.name for tool in tools} == {"pack_context", "impact_radius", "expand"}


def test_cli_stats(tmp_repo):
    runner = CliRunner()
    result = runner.invoke(app, ["stats", str(tmp_repo)])
    assert result.exit_code == 0


def test_cli_viz_dot(tmp_repo, monkeypatch):
    (tmp_repo / "src" / "main.py").write_text(
        "def example():\n    return 1\n", encoding="utf-8"
    )
    build_index(tmp_repo)
    monkeypatch.chdir(tmp_repo)
    result = CliRunner().invoke(app, ["viz", "--format", "dot", "--max-nodes", "2"])
    assert result.exit_code == 0
    assert result.output.startswith("digraph RepoHop")


def test_cli_viz_defaults_to_self_contained_html(tmp_repo, monkeypatch):
    (tmp_repo / "src" / "main.py").write_text(
        "def example():\n    return 1\n", encoding="utf-8"
    )
    build_index(tmp_repo)
    monkeypatch.chdir(tmp_repo)
    result = CliRunner().invoke(app, ["viz", "--max-nodes", "2"])
    output = tmp_repo / ".repohop" / "graph.html"
    assert result.exit_code == 0
    assert output.is_file()
    assert "<!doctype html>" in output.read_text(encoding="utf-8")
    assert "https://" not in output.read_text(encoding="utf-8")
