import sqlite3
from .db import Database


def get_sent(db: Database, session_id: str, symbol_id: str) -> sqlite3.Row | None:
    return db.conn.execute(
        "SELECT * FROM sessions WHERE session_id=? AND symbol_id=?",
        (session_id, symbol_id),
    ).fetchone()


def mark_sent(db: Database, session_id: str, symbol_id: str, content_hash: str, tier: str):
    db.conn.execute("""
        INSERT OR REPLACE INTO sessions(session_id,symbol_id,content_hash,tier,sent_at)
        VALUES(?,?,?,?,CURRENT_TIMESTAMP)
    """, (session_id, symbol_id, content_hash, tier))
    db.conn.commit()
