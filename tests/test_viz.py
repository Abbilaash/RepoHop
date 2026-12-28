import re

from repohop.index.builder import build_index
from repohop.store.db import Database
from repohop.viz import load_graph, render_graph


def test_viz_formats_respect_node_limit_and_exclude_env_values(tmp_repo):
    source = tmp_repo / "src" / "main.py"
    source.write_text(
        "def alpha():\n    return beta()\n\ndef beta():\n    return 1\n"
        "\ndef gamma():\n    return 2\n",
        encoding="utf-8",
    )
    (tmp_repo / ".env").write_text(
        "SERVICE_PASSWORD=VIZ_SECRET_CANARY_abcdef0123456789\n",
        encoding="utf-8",
    )
    build_index(tmp_repo)

    for output_format in ("html", "mermaid", "dot"):
        graph = load_graph(tmp_repo, max_nodes=2)
        assert len(graph["nodes"]) == 2
        rendered = render_graph(graph, output_format)
        assert "VIZ_SECRET_CANARY_abcdef0123456789" not in rendered
        if output_format == "html":
            assert len(re.findall(r'"node_type":', rendered)) == 2
            assert "<svg" in rendered
            assert "https://" not in rendered
        elif output_format == "mermaid":
            definitions = re.findall(r'^\s+n\d+\["', rendered, re.MULTILINE)
            assert len(definitions) == 2
        else:
            declarations = re.findall(r"^\s+n\d+ \[label=", rendered, re.MULTILINE)
            assert len(declarations) == 2


def test_viz_target_depth_and_node_type_filter(tmp_repo):
    path = tmp_repo / "src" / "main.py"
    path.write_text(
        "def alpha():\n    return beta()\n\ndef beta():\n    return 1\n",
        encoding="utf-8",
    )
    build_index(tmp_repo)
    db = Database(tmp_repo)
    db.conn.execute(
        "INSERT INTO edges(src,dst,edge_type,provenance,weight) VALUES(?,?,?,?,?)",
        ("sym:src/main.py::alpha", "sym:src/main.py::beta", "calls", "resolved_symbol", 0.85),
    )
    db.conn.commit()
    db.close()
    graph = load_graph(
        tmp_repo, target="sym:src/main.py::alpha", depth=1, types="Function", max_nodes=10
    )
    assert {node["name"] for node in graph["nodes"]} == {"alpha", "beta"}
    assert all(node["node_type"] == "Function" for node in graph["nodes"])
    file_graph = load_graph(tmp_repo, target=str(path.resolve()), depth=0, max_nodes=10)
    assert all(node["file_path"] == "src/main.py" for node in file_graph["nodes"])

