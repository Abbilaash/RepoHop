"""Phase 3 driver: runs one turn of the 3-turn session experiment.

Usage:  python run_phase3.py <turn:1|2|3>
Appends the measured turn record to phase3_turns.json next to this script.
"""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, r"A:\PROJECTS\RepoHop\src")

from repohop.pack.packer import pack_context  # noqa: E402

QUERY = "add oat milk surcharge and update cart totals"
SESSION = "exp_session_1"
BUDGET = 2500


def main() -> None:
    turn = int(sys.argv[1])
    t0 = time.perf_counter()
    result = pack_context(ROOT, QUERY, None, BUDGET, SESSION, None, False)
    wall_ms = round((time.perf_counter() - t0) * 1000, 2)

    all_items = result["tier_a"] + result["tier_b"] + result["tier_c"]
    unchanged = [i for i in all_items if i.startswith("[unchanged:")]
    modified = [i for i in all_items if i.startswith("[modified:")]

    record = {
        "turn": turn,
        "query": QUERY,
        "session_id": SESSION,
        "budget_tokens": BUDGET,
        "wall_ms_incl_sync": wall_ms,
        "confidence": result["confidence"],
        "tokens_used": result["tokens_used"],
        "tier_counts": {
            "a": len(result["tier_a"]),
            "b": len(result["tier_b"]),
            "c": len(result["tier_c"]),
        },
        "unchanged_stubs": len(unchanged),
        "modified_stubs": len(modified),
        "omitted_count": len(result["omitted_edges"]),
        "sync_summary": result["sync_summary"],
        "symbols_in_tier_a": [i.split("\n", 1)[0] for i in result["tier_a"]],
    }

    out_path = HERE / "phase3_turns.json"
    turns = json.loads(out_path.read_text()) if out_path.exists() else []
    turns = [t for t in turns if t["turn"] != turn]
    turns.append(record)
    turns.sort(key=lambda t: t["turn"])
    out_path.write_text(json.dumps(turns, indent=2))
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()