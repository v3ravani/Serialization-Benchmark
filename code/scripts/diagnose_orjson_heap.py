"""
Phase 1D: Diagnose orjson's Tier-500 peak heap (6,884 KiB) vs stdlib json (1,778 KiB).
Cross-checks tracemalloc traced Python heap against psutil process RSS.
"""

import gc
import json
import os
import tracemalloc
from pathlib import Path
import orjson
import psutil

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BATCHES_DIR = PROJECT_ROOT / "dataset-research" / "batches"


def measure_rss_and_tracemalloc(label, fn):
    proc = psutil.Process(os.getpid())
    gc.collect()
    rss_before = proc.memory_info().rss
    tracemalloc.start()
    res = fn()
    cur, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    rss_after = proc.memory_info().rss
    print(
        f"{label:28s}: tracemalloc peak={peak/1024:8.2f} KiB, cur={cur/1024:8.2f} KiB | "
        f"RSS delta={(rss_after-rss_before)/1024:+8.2f} KiB"
    )
    return res


def main():
    all_500 = []
    for i in range(1, 101):
        with open(BATCHES_DIR / f"batch_{i:03d}.json", "r", encoding="utf-8") as f:
            all_500.extend(json.load(f)["records"])

    raw_bytes = json.dumps(all_500, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

    # Warmup
    _ = json.loads(raw_bytes.decode("utf-8"))
    _ = orjson.loads(raw_bytes)

    measure_rss_and_tracemalloc("stdlib json.dumps", lambda: json.dumps(all_500, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
    measure_rss_and_tracemalloc("orjson.dumps", lambda: orjson.dumps(all_500))

    d1 = measure_rss_and_tracemalloc("stdlib json.loads (1st)", lambda: json.loads(raw_bytes.decode("utf-8")))
    del d1
    d2 = measure_rss_and_tracemalloc("stdlib json.loads (2nd)", lambda: json.loads(raw_bytes.decode("utf-8")))
    del d2

    o1 = measure_rss_and_tracemalloc("orjson.loads (1st)", lambda: orjson.loads(raw_bytes))
    del o1
    o2 = measure_rss_and_tracemalloc("orjson.loads (2nd)", lambda: orjson.loads(raw_bytes))
    del o2

    # Also test deserializing into a fresh isolated subprocess-like measurement for RSS peak
    import sys
    print("\nNote: comparing unique key string object counts:")
    d_std = json.loads(raw_bytes.decode("utf-8"))
    d_orj = orjson.loads(raw_bytes)
    std_key_ids = {id(k) for r in d_std for k in r.keys()}
    orj_key_ids = {id(k) for r in d_orj for k in r.keys()}
    print(f"Unique top-level key str objects across 500 records: stdlib={len(std_key_ids)}, orjson={len(orj_key_ids)}")
    std_val_ids = {id(r['department']) for r in d_std}
    orj_val_ids = {id(r['department']) for r in d_orj}
    print(f"Unique 'department' str objects across 500 records: stdlib={len(std_val_ids)}, orjson={len(orj_val_ids)}")


if __name__ == "__main__":
    main()
