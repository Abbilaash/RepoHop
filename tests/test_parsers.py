from pathlib import Path
from repohop.parse.registry import parse_file
from repohop.paths import relative_posix


def test_broken_python_partially_parses(tmp_repo):
    path = tmp_repo / "broken.py"
    path.write_text("def good():\n    return 1\n\ndef broken(:\n", encoding="utf-8")
    result = parse_file(tmp_repo, path)
    assert result.status == "partial"
    assert any(node.node_type == "Function" and node.name == "good" for node in result.nodes)


def test_python_routes_env_and_calls(tmp_repo):
    path = tmp_repo / "route.py"
    path.write_text(
        "from fastapi import APIRouter\n"
        "router=APIRouter()\n"
        "@router.get('/users')\n"
        "def users():\n"
        "    return os.getenv('API_TOKEN')\n",
        encoding="utf-8",
    )
    result = parse_file(tmp_repo, path)
    assert any(edge.edge_type == "exposes_route" for edge in result.edges)
    assert any(edge.edge_type == "reads_env" for edge in result.edges)


def test_sql_adapter_ignores_english_prose_but_finds_sql_tables(tmp_repo):
    path = tmp_repo / "queries.py"
    path.write_text(
        "description = 'from user update status'\n"
        "query = \"SELECT u.id FROM users u JOIN accounts a ON a.id = u.account_id\"\n"
        "# SELECT * FROM hidden_table\n",
        encoding="utf-8",
    )
    result = parse_file(tmp_repo, path)
    tables = {node.name for node in result.nodes if node.node_type == "DBTable"}
    assert tables == {"users", "accounts"}
    assert not any(edge.edge_type == "queries_table" and edge.dst in {"table:user", "table:status"}
                   for edge in result.edges)
