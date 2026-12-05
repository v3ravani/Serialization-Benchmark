"""
Phase 1B: Diagnose Exp B T6 vs Exp C discrepancy on the exact same 500-record payload.
Exp B T6 reported GZIP - JSON CPU gap = 12.43 ms; Exp C reported wall-clock gap = 2.37 ms.
This script tests the exact same 500-record payload both ways in one process and isolates
every possible factor: GC, warmup, loop count, tracemalloc, bytes vs str, timer placement.
"""

import gc
import gzip
import json
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.serialization import get_serializer

BATCHES_DIR = PROJECT_ROOT / "dataset-research" / "batches"


def main():
    all_500 = []
    for i in range(1, 101):
        with open(BATCHES_DIR / f"batch_{i:03d}.json", "r", encoding="utf-8") as f:
            all_500.extend(json.load(f)["records"])
    assert len(all_500) == 500

    ser_j = get_serializer("json")
    ser_g = get_serializer("json_gzip")

    # Warmup
    for _ in range(3):
        pj = ser_j.serialize(all_500)
        _ = ser_j.deserialize(pj)
        pg = ser_g.serialize(all_500)
        _ = ser_g.deserialize(pg)

    # 1. Exp B T6 style (20 individual reps, split timers, GC enabled)
    b_j, b_g = [], []
    for _ in range(20):
        t0 = time.perf_counter_ns()
        s = json.dumps(all_500, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ts_j = (time.perf_counter_ns() - t0) / 1e6
        t0 = time.perf_counter_ns()
        _ = json.loads(s.decode("utf-8"))
        td_j = (time.perf_counter_ns() - t0) / 1e6
        b_j.append(ts_j + td_j)

        t0 = time.perf_counter_ns()
        s2 = json.dumps(all_500, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ts_g = (time.perf_counter_ns() - t0) / 1e6
        t0 = time.perf_counter_ns()
        w = gzip.compress(s2, compresslevel=6)
        tc_g = (time.perf_counter_ns() - t0) / 1e6
        t0 = time.perf_counter_ns()
        dc = gzip.decompress(w)
        tdc_g = (time.perf_counter_ns() - t0) / 1e6
        t0 = time.perf_counter_ns()
        _ = json.loads(dc.decode("utf-8"))
        td_g = (time.perf_counter_ns() - t0) / 1e6
        b_g.append(ts_g + tc_g + tdc_g + td_g)

    print(f"1. Exp B style (GC on, 20 reps): JSON={statistics.mean(b_j):.3f} ms, GZIP={statistics.mean(b_g):.3f} ms, gap={statistics.mean(b_g)-statistics.mean(b_j):.3f} ms")

    # 2. Exp C style (gc.collect() before loop, 10 tight loops via ser.serialize/deserialize)
    gc.collect()
    t0 = time.perf_counter_ns()
    for _ in range(10):
        w = ser_j.serialize(all_500)
        _ = ser_j.deserialize(w)
    c_j = (time.perf_counter_ns() - t0) / 1e6 / 10.0

    gc.collect()
    t0 = time.perf_counter_ns()
    for _ in range(10):
        w = ser_g.serialize(all_500)
        _ = ser_g.deserialize(w)
    c_g = (time.perf_counter_ns() - t0) / 1e6 / 10.0
    print(f"2. Exp C style (gc.collect + 10 loops): JSON={c_j:.3f} ms, GZIP={c_g:.3f} ms, gap={c_g-c_j:.3f} ms")

    # 3. Exp C style WITH GC disabled
    gc.disable()
    t0 = time.perf_counter_ns()
    for _ in range(10):
        w = ser_j.serialize(all_500)
        _ = ser_j.deserialize(w)
    cg_j = (time.perf_counter_ns() - t0) / 1e6 / 10.0

    t0 = time.perf_counter_ns()
    for _ in range(10):
        w = ser_g.serialize(all_500)
        _ = ser_g.deserialize(w)
    cg_g = (time.perf_counter_ns() - t0) / 1e6 / 10.0
    gc.enable()
    print(f"3. Exp C style (GC OFF, 10 loops): JSON={cg_j:.3f} ms, GZIP={cg_g:.3f} ms, gap={cg_g-cg_j:.3f} ms")

    # 4. Exp B style WITH GC disabled (20 reps)
    gc.disable()
    bg_j, bg_g = [], []
    for _ in range(20):
        t0 = time.perf_counter_ns()
        w = ser_j.serialize(all_500)
        _ = ser_j.deserialize(w)
        bg_j.append((time.perf_counter_ns() - t0) / 1e6)

        t0 = time.perf_counter_ns()
        w = ser_g.serialize(all_500)
        _ = ser_g.deserialize(w)
        bg_g.append((time.perf_counter_ns() - t0) / 1e6)
    gc.enable()
    print(f"4. Exp B style (GC OFF, 20 reps): JSON={statistics.mean(bg_j):.3f} ms (med={statistics.median(bg_j):.3f}), GZIP={statistics.mean(bg_g):.3f} ms (med={statistics.median(bg_g):.3f}), gap_mean={statistics.mean(bg_g)-statistics.mean(bg_j):.3f} ms")


if __name__ == "__main__":
    main()
