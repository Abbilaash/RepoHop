import sqlite3
from pathlib import Path


SCHEMA_VERSION = "1"


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    initialize(conn)
    return conn


def initialize(conn: sqlite3.Connection) -> None:
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS files(
        path TEXT PRIMARY KEY,
        sha256 TEXT NOT NULL,
        mtime_ns INTEGER NOT NULL,
        size_bytes INTEGER NOT NULL,
        language TEXT,
        parse_status TEXT,
        updated_at TEXT
    );
    CREATE TABLE IF NOT EXISTS nodes(
        id TEXT PRIMARY KEY,
        file_path TEXT,
        node_type TEXT NOT NULL,
        name TEXT NOT NULL,
        qualname TEXT NOT NULL,
        start_line INTEGER NOT NULL,
        end_line INTEGER NOT NULL,
        sig_end_line INTEGER NOT NULL,
        scope_header TEXT,
        signature TEXT,
        docstring TEXT,
        content_hash TEXT,
        role_tag TEXT,
        FOREIGN KEY(file_path) REFERENCES files(path) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS edges(
        src TEXT NOT NULL,
        dst TEXT NOT NULL,
        edge_type TEXT NOT NULL,
        provenance TEXT NOT NULL,
        weight REAL NOT NULL,
        PRIMARY KEY(src,dst,edge_type,provenance)
    );
    CREATE INDEX IF NOT EXISTS edges_src_idx ON edges(src);
    CREATE INDEX IF NOT EXISTS edges_dst_idx ON edges(dst);
    CREATE VIRTUAL TABLE IF NOT EXISTS symbols_fts USING fts5(
        node_id UNINDEXED,
        name,
        qualname,
        file_path,
        signature,
        docstring,
        body_preview
    );
    CREATE TABLE IF NOT EXISTS sessions(
        session_id TEXT NOT NULL,
        symbol_id TEXT NOT NULL,
        content_hash TEXT NOT NULL,
        tier TEXT NOT NULL,
        sent_at TEXT NOT NULL,
        PRIMARY KEY(session_id,symbol_id)
    );
    CREATE TABLE IF NOT EXISTS meta(
        key TEXT PRIMARY KEY,
        value TEXT
    );
    """)
    conn.execute("INSERT OR IGNORE INTO meta(key,value) VALUES('schema_version',?)", (SCHEMA_VERSION,))
    conn.commit()
