from repohop.index.builder import build_index
from repohop.index.sync import sync_index
from repohop.index.resolver import resolve_edges
from repohop.store.db import Database


def test_dirty_sync_add_modify_delete(tmp_repo):
    src = tmp_repo / "src" / "main.py"
    src.write_text("def first():\n    return 1\n", encoding="utf-8")
    build_index(tmp_repo)
    src.write_text("def second():\n    return 2\n", encoding="utf-8")
    db = Database(tmp_repo)
    summary = sync_index(tmp_repo, db)
    assert summary["changed"] >= 1
    assert db.conn.execute("SELECT COUNT(*) FROM nodes WHERE name='second'").fetchone()[0] == 1
    src.unlink()
    summary = sync_index(tmp_repo, db)
    assert summary["deleted"] >= 1
    db.close()


def test_imported_alias_resolves_to_imported_same_name_symbol(tmp_repo):
    (tmp_repo / "helpers.py").write_text(
        "def validate(value):\n    return 'imported'\n", encoding="utf-8"
    )
    (tmp_repo / "unrelated.py").write_text(
        "def validate(value):\n    return 'unrelated'\n", encoding="utf-8"
    )
    (tmp_repo / "consumer.py").write_text(
        "from helpers import validate as check\n"
        "def run(value):\n"
        "    return check(value)\n",
        encoding="utf-8",
    )
    build_index(tmp_repo)
    db = Database(tmp_repo)
    resolve_edges(db)
    edges = db.conn.execute(
        "SELECT dst,provenance FROM edges WHERE src='sym:consumer.py::run' "
        "AND edge_type='calls'"
    ).fetchall()
    assert len(edges) == 1
    assert edges[0]["dst"] == "sym:helpers.py::validate"
    assert edges[0]["provenance"] == "resolved_symbol"
    db.close()


def test_same_file_symbol_resolves_before_imported_symbol(tmp_repo):
    (tmp_repo / "helpers.py").write_text(
        "def validate(value):\n    return 'imported'\n", encoding="utf-8"
    )
    (tmp_repo / "consumer.py").write_text(
        "from helpers import validate\n"
        "def validate(value):\n"
        "    return 'local'\n"
        "def run(value):\n"
        "    return validate(value)\n",
        encoding="utf-8",
    )
    build_index(tmp_repo)
    db = Database(tmp_repo)
    resolve_edges(db)
    edge = db.conn.execute(
        "SELECT dst,provenance FROM edges WHERE src='sym:consumer.py::run' "
        "AND edge_type='calls'"
    ).fetchone()
    assert edge["dst"] == "sym:consumer.py::validate"
    assert edge["provenance"] == "resolved_symbol"
    db.close()
