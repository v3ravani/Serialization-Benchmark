"""
Phase 1A: Isolate the T6 (500-record) GZIP-JSON minus JSON CPU gap discrepancy:
- (a) median vs mean (50 reps)
- (b) SerializerRegistry dispatch overhead vs direct calls
- (c) GC on vs GC off
- (d) split Ts/Tc/Tdc/Td timers vs single roundtrip timer
- (e) freshly produced buffer vs reused buffer
- (f) 30-loop mean (Exp C) vs 50-rep per-call median (Exp B)
"""

import gc
import gzip
import json
import os
import statistics
import sys
import time
from pathlib import Path

import numpy as np
import psutil

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.serialization import get_serializer

BATCHES_DIR = PROJECT_ROOT / "dataset-research" / "batches"


def main():
    proc = psutil.Process(os.getpid())
    try:
        proc.nice(psutil.HIGH_PRIORITY_CLASS)
    except Exception:
        pass
    try:
        proc.cpu_affinity([0])
    except Exception:
        pass

    all_500 = []
    for i in range(1, 101):
        with open(BATCHES_DIR / f"batch_{i:03d}.json", "r", encoding="utf-8") as f:
            all_500.extend(json.load(f)["records"])

    ser_j = get_serializer("json")
    ser_g = get_serializer("json_gzip")

    # Warmup
    for _ in range(5):
        pj = ser_j.serialize(all_500)
        _ = ser_j.deserialize(pj)
        pg = ser_g.serialize(all_500)
        _ = ser_g.deserialize(pg)

    def run_per_call_split(gc_on: bool, n=50):
        if not gc_on:
            gc.disable()
        else:
            gc.enable()
        j_vals, g_vals = [], []
        for _ in range(n):
            t0 = time.perf_counter_ns()
            jb = ser_j.serialize(all_500)
            ts = (time.perf_counter_ns() - t0) / 1e6
            t0 = time.perf_counter_ns()
            _ = ser_j.deserialize(jb)
            td = (time.perf_counter_ns() - t0) / 1e6
            j_vals.append(ts + td)

            t0 = time.perf_counter_ns()
            jb2 = json.dumps(all_500, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
            ts_g = (time.perf_counter_ns() - t0) / 1e6
            t0 = time.perf_counter_ns()
            gb = gzip.compress(jb2, compresslevel=6)
            tc_g = (time.perf_counter_ns() - t0) / 1e6
            t0 = time.perf_counter_ns()
            dc = gzip.decompress(gb)
            tdc_g = (time.perf_counter_ns() - t0) / 1e6
            t0 = time.perf_counter_ns()
            _ = json.loads(dc.decode("utf-8"))
            td_g = (time.perf_counter_ns() - t0) / 1e6
            g_vals.append(ts_g + tc_g + tdc_g + td_g)
        gc.enable()
        return j_vals, g_vals

    def run_per_call_single_timer(use_registry: bool, gc_on: bool, n=50):
        if not gc_on:
            gc.disable()
        else:
            gc.enable()
        j_vals, g_vals = [], []
        for _ in range(n):
            t0 = time.perf_counter_ns()
            if use_registry:
                jb = ser_j.serialize(all_500)
                _ = ser_j.deserialize(jb)
            else:
                jb = json.dumps(all_500, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
                _ = json.loads(jb.decode("utf-8"))
            j_vals.append((time.perf_counter_ns() - t0) / 1e6)

            t0 = time.perf_counter_ns()
            if use_registry:
                gb = ser_g.serialize(all_500)
                _ = ser_g.deserialize(gb)
            else:
                jb2 = json.dumps(all_500, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
                gb = gzip.compress(jb2, compresslevel=6)
                dc = gzip.decompress(gb)
                _ = json.loads(dc.decode("utf-8"))
            g_vals.append((time.perf_counter_ns() - t0) / 1e6)
        gc.enable()
        return j_vals, g_vals

    def run_loop(use_registry: bool, gc_on: bool, loops=30):
        if not gc_on:
            gc.disable()
        else:
            gc.enable()
        t0 = time.perf_counter_ns()
        for _ in range(loops):
            if use_registry:
                w = ser_j.serialize(all_500)
                _ = ser_j.deserialize(w)
            else:
                w = json.dumps(all_500, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
                _ = json.loads(w.decode("utf-8"))
        j_mean = (time.perf_counter_ns() - t0) / 1e6 / loops

        t0 = time.perf_counter_ns()
        for _ in range(loops):
            if use_registry:
                w = ser_g.serialize(all_500)
                _ = ser_g.deserialize(w)
            else:
                jb2 = json.dumps(all_500, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
                gb = gzip.compress(jb2, compresslevel=6)
                dc = gzip.decompress(gb)
                _ = json.loads(dc.decode("utf-8"))
        g_mean = (time.perf_counter_ns() - t0) / 1e6 / loops
        gc.enable()
        return j_mean, g_mean

    # Reused buffer vs fresh buffer gzip.compress
    pre_jb = json.dumps(all_500, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    reused_tc = []
    fresh_tc = []
    for _ in range(50):
        t0 = time.perf_counter_ns()
        _ = gzip.compress(pre_jb, compresslevel=6)
        reused_tc.append((time.perf_counter_ns() - t0) / 1e6)
        jb_new = json.dumps(all_500, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        t0 = time.perf_counter_ns()
        _ = gzip.compress(jb_new, compresslevel=6)
        fresh_tc.append((time.perf_counter_ns() - t0) / 1e6)

    def summarize(label, jv, gv):
        print(
            f"{label:42s}: JSON med={np.median(jv):6.3f} mean={np.mean(jv):6.3f} | "
            f"GZIP med={np.median(gv):6.3f} mean={np.mean(gv):6.3f} | "
            f"gap_med={np.median(gv)-np.median(jv):6.3f} gap_mean={np.mean(gv)-np.mean(jv):6.3f}"
        )

    jv, gv = run_per_call_split(gc_on=True)
    summarize("1. Per-call split timers (GC on)", jv, gv)
    jv, gv = run_per_call_split(gc_on=False)
    summarize("2. Per-call split timers (GC off)", jv, gv)
    jv, gv = run_per_call_single_timer(use_registry=False, gc_on=True)
    summarize("3. Per-call single timer direct (GC on)", jv, gv)
    jv, gv = run_per_call_single_timer(use_registry=True, gc_on=True)
    summarize("4. Per-call single timer registry (GC on)", jv, gv)
    jm, gm = run_loop(use_registry=True, gc_on=True, loops=30)
    print(f"{'5. 30-loop mean registry (GC on, Exp C)':42s}: JSON mean={jm:6.3f} | GZIP mean={gm:6.3f} | gap={gm-jm:6.3f}")
    jm, gm = run_loop(use_registry=False, gc_on=True, loops=30)
    print(f"{'6. 30-loop mean direct (GC on)':42s}: JSON mean={jm:6.3f} | GZIP mean={gm:6.3f} | gap={gm-jm:6.3f}")
    jm, gm = run_loop(use_registry=True, gc_on=False, loops=30)
    print(f"{'7. 30-loop mean registry (GC off)':42s}: JSON mean={jm:6.3f} | GZIP mean={gm:6.3f} | gap={gm-jm:6.3f}")
    print(
        f"{'8. gzip.compress reused vs fresh buffer':42s}: reused med={np.median(reused_tc):6.3f} ms | "
        f"fresh med={np.median(fresh_tc):6.3f} ms | diff={np.median(fresh_tc)-np.median(reused_tc):+6.3f} ms"
    )


if __name__ == "__main__":
    main()
