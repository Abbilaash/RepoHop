from pathlib import Path
from tree_sitter import Language, Parser
import tree_sitter_typescript
import tree_sitter_javascript

from ..paths import relative_posix
from .models import Node, Edge, ParseResult
from .adapters import AdapterContext, run_adapters


class TypeScriptParser:
    def parse(self, root: Path, path: Path) -> ParseResult:
        suffix = path.suffix.lower()
        if suffix in {".tsx", ".jsx"}:
            language = Language(tree_sitter_typescript.language_tsx())
        elif suffix in {".ts"}:
            language = Language(tree_sitter_typescript.language_typescript())
        else:
            language = Language(tree_sitter_javascript.language())
        parser = Parser(language)
        rel = relative_posix(root, path)
        source = path.read_bytes()
        text = source.decode("utf-8", errors="replace")
        tree = parser.parse(source)
        nodes: list[Node] = []
        edges: list[Edge] = []
        file_id = f"file:{rel}"
        module_id = f"sym:{rel}::<module>"
        nodes.append(Node(file_id, rel, "File", path.name, rel, 1, max(1, len(text.splitlines())),
                           1, "", "", "", "", ""))
        nodes.append(Node(module_id, rel, "Module", path.stem, f"{rel}::<module>", 1,
                           max(1, len(text.splitlines())), 1, "", "", "", "", text[:500]))
        edges.append(Edge(file_id, module_id, "defines", "explicit_ast", 1.0))

        stack = [tree.root_node]
        while stack:
            node = stack.pop()
            kind = node.type
            if kind in {"function_declaration", "method_definition", "generator_function_declaration"}:
                name_node = node.child_by_field_name("name")
                if name_node:
                    name = text[name_node.start_byte:name_node.end_byte]
                    qual = name
                    start = node.start_point[0] + 1
                    end = node.end_point[0] + 1
                    sig_end = min(end, start + 2)
                    signature = " ".join(text.splitlines()[start-1:sig_end]).strip()
                    nid = f"sym:{rel}::{qual}"
                    body = text[node.start_byte:node.end_byte]
                    nodes.append(Node(nid, rel, "Method" if kind == "method_definition" else "Function",
                                      name, qual, start, end, sig_end, signature,
                                      signature, "", "", "test" if "test" in name.lower() else None,
                                      body[:500]))
                    edges.append(Edge(module_id, nid, "defines", "explicit_ast", 1.0))
            elif kind in {"class_declaration", "class"}:
                name_node = node.child_by_field_name("name")
                if name_node:
                    name = text[name_node.start_byte:name_node.end_byte]
                    start = node.start_point[0] + 1
                    end = node.end_point[0] + 1
                    nid = f"sym:{rel}::{name}"
                    signature = text.splitlines()[start-1].strip()
                    nodes.append(Node(nid, rel, "Class", name, name, start, end, start,
                                      signature, signature, "", "", "", text[node.start_byte:node.end_byte][:500]))
                    edges.append(Edge(module_id, nid, "defines", "explicit_ast", 1.0))
            elif kind == "interface_declaration":
                name_node = node.child_by_field_name("name")
                if name_node:
                    name = text[name_node.start_byte:name_node.end_byte]
                    start = node.start_point[0] + 1
                    nid = f"sym:{rel}::{name}"
                    signature = text.splitlines()[start-1].strip()
                    nodes.append(Node(nid, rel, "Interface", name, name, start, node.end_point[0] + 1,
                                      start, signature, signature, "", "", "", ""))
                    edges.append(Edge(module_id, nid, "defines", "explicit_ast", 1.0))
            elif kind == "import_statement":
                line = text[node.start_byte:node.end_byte]
                edges.append(Edge(module_id, f"module:{line}", "imports", "explicit_ast", 1.0))
            stack.extend(node.named_children)

        ctx = AdapterContext(root=root, rel=rel, file_id=file_id, module_id=module_id,
                             text=text, nodes=nodes, edges=edges)
        run_adapters(ctx)
        status = "partial" if tree.root_node.has_error else "ok"
        return ParseResult(nodes=nodes, edges=edges, status=status)
