from pathlib import Path
from repohop.paths import normalize_posix
from repohop.ingest.walker import should_index
from repohop.ingest.env_parser import env_keys
from repohop.store.db import Database
from repohop.index.builder import build_index
from repohop.pack.formatter import redact_secrets


def test_windows_path_normalization():
    assert normalize_posix(r"src\auth\login.py") == "src/auth/login.py"


def test_env_values_never_enter_database(tmp_repo):
    env = tmp_repo / ".env"
    env.write_text("DB_PASSWORD=top-secret\nAPI_KEY=other-secret\n", encoding="utf-8")
    assert env_keys(env) == ["DB_PASSWORD", "API_KEY"]
    build_index(tmp_repo)
    db = Database(tmp_repo)
    rows = db.conn.execute("SELECT name FROM nodes WHERE node_type='EnvVar'").fetchall()
    names = [row["name"] for row in rows]
    assert "DB_PASSWORD" in names
    dump = "\n".join(str(row) for row in db.conn.execute("SELECT * FROM nodes").fetchall())
    assert "top-secret" not in dump
    db.close()


def test_output_secret_redactor_covers_common_token_forms():
    values = [
        "AKIAABCDEFGHIJKLMNOP",
        "sk-proj-abcdefghijklmnopqrstuvwxyz1234567890",
        "ghp_abcdefghijklmnopqrstuvwxyz1234567890",
        "github_pat_abcdefghijklmnopqrstuvwxyz1234567890",
        "xoxb-1234567890-abcdefghijk",
        "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTYifQ.signature",
        "api_key = 'Ab3dEf6gHi9jKl2mNo5pQr8sTu1vWx4y'",
    ]
    text = "\n".join(values)
    redacted = redact_secrets(text)
    assert redacted.count("[REDACTED_SECRET]") == len(values)
    for value in values:
        assert value not in redacted

    pem = "-----BEGIN PRIVATE KEY-----\nprivate-material\n-----END PRIVATE KEY-----"
    redacted_pem = redact_secrets(pem)
    assert "[REDACTED_SECRET]" in redacted_pem
    assert redacted_pem.count("\n") == pem.count("\n")
    assert "private-material" not in redacted_pem
