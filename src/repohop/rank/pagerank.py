from ..store.db import Database


def local_subgraph(db: Database, seeds: list[str], k: int = 2,
                  max_nodes: int = 400) -> dict[str, set[str]]:
    graph: dict[str, set[str]] = {}
    frontier = set(seeds)
    for _ in range(k + 1):
        next_frontier: set[str] = set()
        for node in frontier:
            graph.setdefault(node, set())
            rows = db.conn.execute(
                "SELECT dst FROM edges WHERE src=? UNION SELECT src FROM edges WHERE dst=?",
                (node, node),
            ).fetchall()
            neighbors = [r[0] for r in rows]
            graph[node].update(neighbors)
            next_frontier.update(neighbors)
            if len(graph) >= max_nodes:
                break
        frontier = next_frontier - set(graph)
        if len(graph) >= max_nodes:
            break
    return graph


def local_pagerank(db: Database, seeds: list[str], k: int = 2, max_nodes: int = 400,
                   damping: float = 0.85, max_iterations: int = 20) -> list[tuple[str, float]]:
    graph = local_subgraph(db, seeds, k, max_nodes)
    if not graph:
        return [(seed, 1.0) for seed in seeds]
    nodes = set(graph)
    for neighbors in graph.values():
        nodes.update(neighbors)
    nodes = set(sorted(nodes)[:max_nodes])
    ranks = {node: (1.0 / len(nodes)) for node in nodes}
    personalization = {seed: 1.0 / len(seeds) for seed in seeds if seed in nodes}
    if not personalization:
        personalization = {seed: 1.0 / len(seeds) for seed in seeds}
        for seed in seeds:
            nodes.add(seed)
            ranks[seed] = 1.0 / len(nodes)

    for _ in range(max_iterations):
        new_ranks = {node: (1.0 - damping) * personalization.get(node, 0.0) for node in nodes}
        dangling = sum(ranks[node] for node in nodes if not graph.get(node))
        for node in nodes:
            neighbors = [n for n in graph.get(node, set()) if n in nodes]
            if not neighbors:
                continue
            damped = []
            out_degree = len(neighbors)
            for neighbor in neighbors:
                incoming_degree = db.conn.execute(
                    "SELECT COUNT(*) FROM edges WHERE dst=?", (neighbor,)
                ).fetchone()[0]
                incoming_degree = max(1, incoming_degree)
                damped.append((neighbor, 1.0 / ((max(1, out_degree) ** 0.5) * (incoming_degree ** 0.5))))
            total = sum(weight for _, weight in damped)
            if total <= 0:
                continue
            for neighbor, weight in damped:
                new_ranks[neighbor] = new_ranks.get(neighbor, 0.0) + damping * ranks[node] * weight / total
        base = dangling * damping / len(nodes)
        for node in nodes:
            new_ranks[node] += base
        delta = sum(abs(new_ranks[node] - ranks[node]) for node in nodes)
        ranks = new_ranks
        if delta < 1e-5:
            break
    return sorted(ranks.items(), key=lambda item: (-item[1], item[0]))
