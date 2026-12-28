import sqlite3
import hashlib
from pathlib import Path
from datetime import datetime, timezone

from .schema import connect
from ..paths import relative_posix
from ..parse.models import ParseResult, Node, Edge


class Database:
    def __init__(self, root: Path):
        self.root = root.resolve()
        self.path = self.root / ".repohop" / "index.db"
        self.conn = connect(self.path)

    def close(self):
        self.conn.close()

    def set_meta(self, key: str, value: str):
        self.conn.execute("INSERT OR REPLACE INTO meta(key,value) VALUES(?,?)", (key, value))
        self.conn.commit()

    def get_file(self, rel: str) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM files WHERE path=?", (rel,)).fetchone()

    def replace_file(self, rel: str, sha256: str, mtime_ns: int, size_bytes: int,
                     language: str, result: ParseResult):
        file_row = self.conn.execute("SELECT path FROM files WHERE path=?", (rel,)).fetchone()
        with self.conn:
            self._delete_file(rel)
            self.conn.execute("""
                INSERT INTO files(path,sha256,mtime_ns,size_bytes,language,parse_status,updated_at)
                VALUES(?,?,?,?,?,?,?)
            """, (rel, sha256, mtime_ns, size_bytes, language,
                  result.status, datetime.now(timezone.utc).isoformat()))
            for node in result.nodes:
                content_hash = node.content_hash or hashlib.sha256(
                    f"{node.signature}\n{node.docstring}\n{node.start_line}:{node.end_line}".encode()
                ).hexdigest()
                self.conn.execute("""
                    INSERT OR REPLACE INTO nodes
                    (id,file_path,node_type,name,qualname,start_line,end_line,sig_end_line,
                     scope_header,signature,docstring,content_hash,role_tag)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)
                """, (node.id, node.file_path, node.node_type, node.name, node.qualname,
                      node.start_line, node.end_line, node.sig_end_line, node.scope_header,
                      node.signature, node.docstring, content_hash, node.role_tag))
                self.conn.execute("""
                    INSERT INTO symbols_fts
                    (node_id,name,qualname,file_path,signature,docstring,body_preview)
                    VALUES(?,?,?,?,?,?,?)
                """, (node.id, node.name, node.qualname, node.file_path or "",
                      node.signature, node.docstring, node.body_preview))
            for edge in result.edges:
                self.conn.execute("""
                    INSERT OR IGNORE INTO edges(src,dst,edge_type,provenance,weight)
                    VALUES(?,?,?,?,?)
                """, (edge.src, edge.dst, edge.edge_type, edge.provenance, edge.weight))

    def replace_env_file(self, rel: str, sha256: str, mtime_ns: int, size_bytes: int, keys: list[str]):
        from ..parse.models import ParseResult, Node
        nodes = []
        for key in dict.fromkeys(keys):
            nodes.append(Node(f"env:{key}", None, "EnvVar", key, key, 1, 1, 1))
        result = ParseResult(nodes=nodes, status="ok")
        self.replace_file(rel, sha256, mtime_ns, size_bytes, "env", result)

    def replace_yaml_keys(self, rel: str, sha256: str, mtime_ns: int, size_bytes: int, keys: list[str]):
        from ..parse.models import ParseResult, Node
        nodes = [Node(f"cfg:{key}", None, "ConfigKey", key, key, 1, 1, 1) for key in dict.fromkeys(keys)]
        self.replace_file(rel, sha256, mtime_ns, size_bytes, "yaml", ParseResult(nodes=nodes, status="ok"))

    def _delete_file(self, rel: str):
        node_ids = [r[0] for r in self.conn.execute(
            "SELECT id FROM nodes WHERE file_path=?", (rel,)
        ).fetchall()]
        if node_ids:
            placeholders = ",".join("?" for _ in node_ids)
            self.conn.execute(f"DELETE FROM symbols_fts WHERE node_id IN ({placeholders})", node_ids)
            self.conn.execute(f"DELETE FROM edges WHERE src IN ({placeholders}) OR dst IN ({placeholders})",
                              node_ids + node_ids)
        self.conn.execute("DELETE FROM nodes WHERE file_path=?", (rel,))
        self.conn.execute("DELETE FROM files WHERE path=?", (rel,))

    def prune_missing(self, existing: set[str]):
        rows = self.conn.execute("SELECT path FROM files").fetchall()
        for row in rows:
            if row["path"] not in existing:
                self._delete_file(row["path"])
        self.conn.commit()

    def stats(self):
        return {
            "files": self.conn.execute("SELECT COUNT(*) FROM files").fetchone()[0],
            "nodes": self.conn.execute("SELECT COUNT(*) FROM nodes").fetchone()[0],
            "edges": self.conn.execute("SELECT COUNT(*) FROM edges").fetchone()[0],
            "db_bytes": self.path.stat().st_size if self.path.exists() else 0,
            "node_types": dict(self.conn.execute(
                "SELECT node_type, COUNT(*) FROM nodes GROUP BY node_type").fetchall()),
            "provenance": dict(self.conn.execute(
                "SELECT provenance, COUNT(*) FROM edges GROUP BY provenance").fetchall()),
            "parse_status": dict(self.conn.execute(
                "SELECT parse_status, COUNT(*) FROM files GROUP BY parse_status").fetchall()),
        }
