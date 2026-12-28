from repohop.index.builder import build_index
from repohop.store.db import Database
from repohop.rank.seeds import sanitize_fts, find_seeds
from repohop.pack.packer import pack_context, impact_radius


def test_fts_sanitization_and_budget(tmp_repo):
    (tmp_repo / "src" / "auth.py").write_text(
        "def verify_token(foo):\n    return foo\n", encoding="utf-8"
    )
    build_index(tmp_repo)
    db = Database(tmp_repo)
    assert sanitize_fts("auth.py::foo-bar()") == '"auth" OR "py" OR "foo" OR "bar"'
    seeds, confidence = find_seeds(db, "verify_token")
    assert seeds
    db.close()
    packed = pack_context(tmp_repo, "verify_token", budget_tokens=200)
    assert packed["tokens_used"] <= 200


def test_low_confidence_fallback(tmp_repo):
    (tmp_repo / "src" / "main.py").write_text("def unusual_search_target():\n    pass\n", encoding="utf-8")
    build_index(tmp_repo)
    packed = pack_context(tmp_repo, "totally absent marker", budget_tokens=1000)
    assert packed["confidence"] in {"low", "medium"}


def test_session_dedup_and_refresh(tmp_repo):
    (tmp_repo / "src" / "sync.py").write_text("def dirty_file_sync():\n    pass\n", encoding="utf-8")
    build_index(tmp_repo)
    first = pack_context(tmp_repo, "dirty_file_sync", budget_tokens=2000, session_id="s1")
    assert first["tokens_used"] <= 2000
    second = pack_context(tmp_repo, "dirty_file_sync", budget_tokens=2000, session_id="s1")
    assert any("[unchanged:" in item for item in second["tier_a"])
    third = pack_context(tmp_repo, "dirty_file_sync", budget_tokens=2000, session_id="s1", refresh=True)
    assert not any("[unchanged:" in item for item in third["tier_a"])


def test_pack_redacts_secrets_in_python_typescript_and_yaml(tmp_repo):
    python_path = tmp_repo / "src" / "secrets.py"
    python_path.write_text(
        "def expose_secret():\n"
        "    return 'ghp_abcdefghijklmnopqrstuvwxyz1234567890'\n",
        encoding="utf-8",
    )
    ts_path = tmp_repo / "src" / "client.ts"
    ts_path.write_text(
        "export function reveal_token() {\n"
        "  return 'sk-ant-abcdefghijklmnopqrstuvwxyz1234567890';\n"
        "}\n",
        encoding="utf-8",
    )
    yaml_path = tmp_repo / "src" / "settings.yaml"
    yaml_path.write_text(
        'description: "fallback_marker api_key: \'Ab3dEf6gHi9jKl2mNo5pQr8sTu1vWx4y\'"\n',
        encoding="utf-8",
    )
    build_index(tmp_repo)

    py_output = pack_context(tmp_repo, "expose_secret", budget_tokens=1000)
    ts_output = pack_context(tmp_repo, "reveal_token", budget_tokens=1000)
    yaml_output = pack_context(tmp_repo, "fallback_marker", budget_tokens=1000)
    assert "[REDACTED_SECRET]" in str(py_output)
    assert "ghp_abcdefghijklmnopqrstuvwxyz1234567890" not in str(py_output)
    assert "[REDACTED_SECRET]" in str(ts_output)
    assert "sk-ant-abcdefghijklmnopqrstuvwxyz1234567890" not in str(ts_output)
    assert "[REDACTED_SECRET]" in str(yaml_output)
    assert "Ab3dEf6gHi9jKl2mNo5pQr8sTu1vWx4y" not in str(yaml_output)


def test_impact_radius(tmp_repo):
    (tmp_repo / "src" / "api.py").write_text(
        "def caller():\n    return worker()\n\ndef worker():\n    pass\n", encoding="utf-8"
    )
    build_index(tmp_repo)
    result = impact_radius(tmp_repo, ["worker"], depth=2, budget_tokens=1000)
    assert "targets" in result
