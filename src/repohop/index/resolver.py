import re
from pathlib import PurePosixPath

from ..store.db import Database


_FROM_IMPORT = re.compile(
    r"^\s*from\s+(\.*[A-Za-z_][A-Za-z0-9_.]*)\s+import\s+(.+?)\s*$"
)
_IMPORT = re.compile(r"^\s*import\s+(.+?)\s*$")
_AS_NAME = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)(?:\s+as\s+([A-Za-z_][A-Za-z0-9_]*))?$")


def _module_files(module: str, importer_path: str, file_paths: set[str],
                  relative_level: int = 0) -> list[str]:
    module_path = module.replace(".", "/").strip("/")
    if relative_level:
        parent = list(PurePosixPath(importer_path).parent.parts)
        trim = max(0, relative_level - 1)
        if trim:
            parent = parent[:-trim]
        base = "/".join(parent + ([module_path] if module_path else []))
        candidates = [f"{base}.py", f"{base}/__init__.py"]
    else:
        importer_dir = str(PurePosixPath(importer_path).parent)
        if importer_dir == ".":
            importer_dir = ""
        local_module = f"{importer_dir}/{module_path}".lstrip("/")
        local_candidates = [f"{local_module}.py", f"{local_module}/__init__.py"]
        for candidate in local_candidates:
            if candidate in file_paths:
                return [candidate]
        candidates = [
            f"{module_path}.py",
            f"{module_path}/__init__.py",
        ]
        candidates.extend(path for path in sorted(file_paths)
                          if path.endswith(f"/{module_path}.py")
                          or path.endswith(f"/{module_path}/__init__.py"))
    return list(dict.fromkeys(path for path in candidates if path in file_paths))


def _import_bindings(import_lines: list[str], importer_path: str,
                     file_paths: set[str]) -> tuple[dict[str, tuple[str, str]], dict[str, str]]:
    symbols: dict[str, tuple[str, str]] = {}
    modules: dict[str, str] = {}
    for line in import_lines:
        source = line.removeprefix("module:").strip()
        from_match = _FROM_IMPORT.match(source)
        if from_match:
            module_spec, imported_names = from_match.groups()
            relative_level = len(module_spec) - len(module_spec.lstrip("."))
            module = module_spec[relative_level:]
            resolved_files = _module_files(module, importer_path, file_paths, relative_level)
            if len(resolved_files) != 1:
                continue
            target_file = resolved_files[0]
            for item in imported_names.strip("() ").split(","):
                item_match = _AS_NAME.match(item.strip())
                if item_match:
                    original, alias = item_match.groups()
                    symbols[alias or original] = (target_file, original)
            continue

        import_match = _IMPORT.match(source)
        if not import_match:
            continue
        for item in import_match.group(1).split(","):
            item_match = _AS_NAME.match(item.strip())
            if not item_match:
                continue
            module, alias = item_match.groups()
            resolved_files = _module_files(module, importer_path, file_paths)
            if len(resolved_files) == 1:
                modules[alias or module.split(".")[0]] = resolved_files[0]
    return symbols, modules


def resolve_edges(db: Database) -> int:
    node_rows = db.conn.execute(
        "SELECT id,name,node_type,file_path FROM nodes"
    ).fetchall()
    nodes_by_id = {row["id"]: row for row in node_rows}
    file_paths = {row["path"] for row in db.conn.execute("SELECT path FROM files").fetchall()}
    symbols_by_file: dict[str, dict[str, list[str]]] = {}
    symbols_by_name: dict[str, list[str]] = {}
    for row in node_rows:
        if row["node_type"] not in {"Function", "Method", "Class"}:
            continue
        symbols_by_name.setdefault(row["name"], []).append(row["id"])
        if row["file_path"]:
            symbols_by_file.setdefault(row["file_path"], {}).setdefault(row["name"], []).append(row["id"])

    imports_by_file: dict[str, list[str]] = {}
    module_rows = db.conn.execute(
        "SELECT e.src,e.dst,n.file_path FROM edges e "
        "JOIN nodes n ON n.id=e.src WHERE e.edge_type='imports'"
    ).fetchall()
    for row in module_rows:
        if row["file_path"]:
            imports_by_file.setdefault(row["file_path"], []).append(row["dst"])

    unresolved = db.conn.execute(
        "SELECT src,dst,provenance FROM edges WHERE edge_type='calls' AND dst LIKE 'call:%'"
    ).fetchall()
    count = 0
    for edge in unresolved:
        caller = nodes_by_id.get(edge["src"])
        if not caller:
            continue
        call_name = edge["dst"][5:]
        leaf_name = call_name.rsplit(".", 1)[-1]
        caller_file = caller["file_path"]
        same_file = symbols_by_file.get(caller_file or "", {}).get(leaf_name, [])

        target_id = same_file[0] if len(same_file) == 1 else None
        provenance = "resolved_symbol"
        if target_id is None:
            imported_symbols, imported_modules = _import_bindings(
                imports_by_file.get(caller_file or "", []), caller_file or "", file_paths
            )
            binding = imported_symbols.get(call_name) or imported_symbols.get(leaf_name)
            if binding is None and "." in call_name:
                receiver = call_name.rsplit(".", 1)[0]
                target_file = imported_modules.get(receiver)
                if target_file:
                    binding = (target_file, leaf_name)
            if binding:
                target_file, target_name = binding
                imported_matches = symbols_by_file.get(target_file, {}).get(target_name, [])
                if len(imported_matches) == 1:
                    target_id = imported_matches[0]

        if target_id:
            db.conn.execute(
                "UPDATE edges SET dst=?,provenance='resolved_symbol',weight=0.85 "
                "WHERE src=? AND dst=? AND edge_type='calls' AND provenance=?",
                (target_id, edge["src"], edge["dst"], edge["provenance"]),
            )
            count += 1
            continue

        candidates = sorted(symbols_by_name.get(leaf_name, []))
        if candidates:
            for candidate in candidates:
                db.conn.execute(
                    "INSERT OR IGNORE INTO edges(src,dst,edge_type,provenance,weight) "
                    "VALUES(?,?,'calls','ambiguous_ast',0.25)",
                    (edge["src"], candidate),
                )
            db.conn.execute(
                "DELETE FROM edges WHERE src=? AND dst=? AND edge_type='calls' AND provenance=?",
                (edge["src"], edge["dst"], edge["provenance"]),
            )
            count += 1

    db.conn.commit()
    return count
