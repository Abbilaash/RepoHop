from pathlib import Path
from tree_sitter import Language, Parser
import tree_sitter_python

from ..paths import relative_posix
from .models import Node, Edge, ParseResult
from .adapters import AdapterContext, run_adapters


class PythonParser:
    def __init__(self) -> None:
        self.parser = Parser(Language(tree_sitter_python.language()))

    def parse(self, root: Path, path: Path) -> ParseResult:
        rel = relative_posix(root, path)
        source = path.read_bytes()
        text = source.decode("utf-8", errors="replace")
        tree = self.parser.parse(source)
        nodes: list[Node] = []
        edges: list[Edge] = []
        file_id = f"file:{rel}"
        nodes.append(Node(file_id, rel, "File", path.name, rel, 1, max(1, len(text.splitlines())),
                           1, "", "", "", "", ""))

        module_id = f"sym:{rel}::<module>"
        nodes.append(Node(module_id, rel, "Module", path.stem, f"{rel}::<module>", 1,
                           max(1, len(text.splitlines())), 1, "", "", "", "", text[:500]))
        edges.append(Edge(file_id, module_id, "defines", "explicit_ast", 1.0))

        imports = []
        class_names: list[str] = []
        function_names: list[str] = []
        methods: dict[str, str] = {}

        def named(node, kinds):
            return node.type in kinds

        def add_named(parent, scope):
            for child in parent.named_children:
                if child.type == "class_definition":
                    name_node = child.child_by_field_name("name")
                    if name_node:
                        cname = text[name_node.start_byte:name_node.end_byte]
                        qual = f"{scope}.{cname}" if scope else cname
                        class_names.append(cname)
                        start = child.start_point[0] + 1
                        end = child.end_point[0] + 1
                        sig_end = min(end, start + 3)
                        header = text[child.start_byte:child.start_byte + max(0, child.start_byte and 0)].strip()
                        decor = []
                        prev = child.prev_named_sibling
                        if prev and prev.type == "decorator":
                            decor.append(text[prev.start_byte:prev.end_byte])
                        scope_header = ("\n".join(decor + [text.splitlines()[start-1][:500]])).strip()
                        nid = f"sym:{rel}::{qual}"
                        body = text[child.start_byte:child.end_byte]
                        signature = text.splitlines()[start-1].strip()
                        doc = extract_docstring(child, text)
                        nodes.append(Node(nid, rel, "Class", cname, qual, start, end, sig_end,
                                           scope_header, signature, doc, "", "", body[:500]))
                        edges.append(Edge(module_id, nid, "defines", "explicit_ast", 1.0))
                        add_named(child, qual)
                elif child.type == "function_definition":
                    name_node = child.child_by_field_name("name")
                    if name_node:
                        fname = text[name_node.start_byte:name_node.end_byte]
                        qual = f"{scope}.{fname}" if scope else fname
                        function_names.append(fname)
                        if scope:
                            methods[qual] = fname
                        start = child.start_point[0] + 1
                        end = child.end_point[0] + 1
                        sig_end = first_signature_end(text, start, end)
                        signature = extract_signature(text, start, sig_end)
                        scope_header = class_header_for_scope(text, scope, rel)
                        nid = f"sym:{rel}::{qual}"
                        body = text[child.start_byte:child.end_byte]
                        doc = extract_docstring(child, text)
                        node_type = "Method" if scope in class_names or "." in scope else "Function"
                        nodes.append(Node(nid, rel, node_type, fname, qual, start, end, sig_end,
                                           scope_header, signature, doc, "", "test" if "test" in fname.lower() else None, body[:500]))
                        edges.append(Edge(module_id, nid, "defines", "explicit_ast", 1.0))
                        for call_name in extract_calls(child, text):
                            edges.append(Edge(nid, f"call:{call_name}", "calls", "ambiguous_ast", 0.25))

        add_named(tree.root_node, "")

        for child in tree.root_node.named_children:
            if child.type == "import_statement" or child.type == "import_from_statement":
                line = text[child.start_byte:child.end_byte]
                imports.append(line)
                edges.append(Edge(module_id, f"module:{line}", "imports", "explicit_ast", 1.0))

        ctx = AdapterContext(root=root, rel=rel, file_id=file_id, module_id=module_id,
                             text=text, nodes=nodes, edges=edges)
        run_adapters(ctx)
        status = "partial" if tree.root_node.has_error else "ok"
        return ParseResult(nodes=nodes, edges=edges, status=status)


def extract_docstring(node, text: str) -> str:
    for child in node.named_children:
        if child.type == "block":
            for item in child.named_children:
                if item.type == "expression_statement":
                    for expr in item.named_children:
                        if expr.type == "string":
                            return text[expr.start_byte:expr.end_byte][:500]
    return ""


def first_signature_end(text: str, start: int, end: int) -> int:
    lines = text.splitlines()
    depth = 0
    for idx in range(start - 1, min(end, len(lines))):
        line = lines[idx]
        depth += line.count("(") - line.count(")")
        if ":" in line and depth <= 0:
            return idx + 1
    return start


def extract_signature(text: str, start: int, sig_end: int) -> str:
    lines = text.splitlines()
    return " ".join(lines[start-1:sig_end]).strip()


def extract_calls(node, text: str) -> list[str]:
    names = []
    stack = [node]
    while stack:
        cur = stack.pop()
        if cur.type == "call":
            func = cur.child_by_field_name("function")
            if func:
                name = text[func.start_byte:func.end_byte]
                if name:
                    names.append(name)
        stack.extend(cur.named_children)
    return list(dict.fromkeys(names))


def class_header_for_scope(text: str, scope: str, rel: str) -> str:
    if "." not in scope:
        return ""
    cls = scope.split(".")[0]
    for line in text.splitlines()[:200]:
        if f"class {cls}" in line:
            return line.strip()
    return ""
