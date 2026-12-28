import json
import sys
import time
from pathlib import Path

from repohop.pack.packer import pack_context
from repohop.index.builder import build_index
from repohop.pack.tokens import estimate_tokens


def run(root: Path, tasks_path: Path) -> dict:
    build_index(root)
    tasks = json.loads(tasks_path.read_text(encoding="utf-8"))
    recalls = []
    results = []
    started = time.perf_counter()
    for task in tasks:
        result = pack_context(root, task["query"], budget_tokens=task["budget"])
        text = "\n".join(result["tier_a"] + result["tier_b"] + result["tier_c"])
        hits = sum(1 for expected in task["expected"] if expected in text)
        recalls.append(hits / len(task["expected"]) if task["expected"] else 0.0)
        results.append({
            "query": task["query"],
            "tokens_used": result["tokens_used"],
            "latency_ms": round((time.perf_counter() - started) * 1000, 2),
        })
    elapsed = round((time.perf_counter() - started) * 1000, 2)
    return {
        "recall_at_budget": round(sum(recalls) / len(recalls), 4) if recalls else 0.0,
        "tasks": results,
        "latency_ms": elapsed,
    }


if __name__ == "__main__":
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    tasks = Path(sys.argv[2] if len(sys.argv) > 2 else "eval/sample_tasks.json").resolve()
    print(json.dumps(run(root, tasks), indent=2, sort_keys=True))
