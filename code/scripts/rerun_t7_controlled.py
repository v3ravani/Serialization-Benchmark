"""
Phase 1A: Controlled T7 (2,000 tiled records) re-collection.
- 50 measured repetitions + 5 warmups per format
- Both GC-on (matching T1-T6) and GC-off runs
- Raised process priority (HIGH_PRIORITY_CLASS on Windows)
- CPU affinity pinned to core 0
- psutil background CPU load logging
"""

import csv
import gc
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import psutil

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = PROJECT_ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.network.profiles import PROFILES
from src.serialization import get_serializer

BATCHES_DIR = PROJECT_ROOT / "dataset-research" / "batches"
OUT_EXP = REPO_ROOT / "research-paper" / "research_experiment_outputs" / "experimental_results"

FORMATS = ["json", "json_gzip", "messagepack"]
NETWORK_NAMES = ["FAST", "MODERATE", "SLOW", "VERY_SLOW"]
WARMUP = 5
REPS = 50


def measure_once(fmt: str, data, serializer) -> dict:
    if fmt == "json":
        t0 = time.perf_counter_ns()
        raw_str = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
        wire = raw_str.encode("utf-8")
        t_s_ms = (time.perf_counter_ns() - t0) / 1_000_000.0
        t_c_ms = 0.0

        t0 = time.perf_counter_ns()
        _ = json.loads(wire.decode("utf-8"))
        t_d_ms = (time.perf_counter_ns() - t0) / 1_000_000.0
        t_dc_ms = 0.0
    elif fmt == "json_gzip":
        import gzip
        t0 = time.perf_counter_ns()
        raw_bytes = json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        t_s_ms = (time.perf_counter_ns() - t0) / 1_000_000.0

        t0 = time.perf_counter_ns()
        wire = gzip.compress(raw_bytes, compresslevel=6)
        t_c_ms = (time.perf_counter_ns() - t0) / 1_000_000.0

        t0 = time.perf_counter_ns()
        decomp = gzip.decompress(wire)
        t_dc_ms = (time.perf_counter_ns() - t0) / 1_000_000.0

        t0 = time.perf_counter_ns()
        _ = json.loads(decomp.decode("utf-8"))
        t_d_ms = (time.perf_counter_ns() - t0) / 1_000_000.0
    else:
        t0 = time.perf_counter_ns()
        wire = serializer.serialize(data)
        t_s_ms = (time.perf_counter_ns() - t0) / 1_000_000.0
        t_c_ms = 0.0

        t0 = time.perf_counter_ns()
        _ = serializer.deserialize(wire)
        t_d_ms = (time.perf_counter_ns() - t0) / 1_000_000.0
        t_dc_ms = 0.0

    return {
        "wire_bytes": len(wire),
        "t_s_ms": t_s_ms,
        "t_c_ms": t_c_ms,
        "t_dc_ms": t_dc_ms,
        "t_d_ms": t_d_ms,
        "t_cpu_ms": t_s_ms + t_c_ms + t_dc_ms + t_d_ms,
    }


def bootstrap_ci(vals, n_boot=10000, seed=42):
    rng = np.random.default_rng(seed)
    arr = np.asarray(vals, dtype=float)
    meds = [np.median(rng.choice(arr, size=len(arr), replace=True)) for _ in range(n_boot)]
    return float(np.percentile(meds, 2.5)), float(np.percentile(meds, 97.5))


def main():
    proc = psutil.Process(os.getpid())
    try:
        proc.nice(psutil.HIGH_PRIORITY_CLASS)
        print("Process priority set to HIGH_PRIORITY_CLASS")
    except (psutil.Error, OSError, AttributeError) as e:
        print("Could not set priority:", e)
    try:
        proc.cpu_affinity([0])
        print("CPU affinity pinned to:", proc.cpu_affinity())
    except (psutil.Error, OSError, AttributeError) as e:
        print("Could not set affinity:", e)

    all_500 = []
    for i in range(1, 101):
        with open(BATCHES_DIR / f"batch_{i:03d}.json", "r", encoding="utf-8") as f:
            all_500.extend(json.load(f)["records"])
    assert len(all_500) == 500
    t7_data = all_500 * 4
    serializers = {fmt: get_serializer(fmt) for fmt in FORMATS}

    # Prime cpu_percent
    psutil.cpu_percent(interval=None)

    raw_rows = []
    summary = {}
    for gc_mode, gc_enabled in [("gc_on", True), ("gc_off", False)]:
        summary[gc_mode] = {}
        print(f"\n=== T7 CONTROLLED RUN ({gc_mode}, {REPS} reps + {WARMUP} warmups) ===")
        for fmt in FORMATS:
            ser = serializers[fmt]
            gc.enable()
            gc.collect()
            for _ in range(WARMUP):
                _ = measure_once(fmt, t7_data, ser)

            if not gc_enabled:
                gc.disable()
            cpus = []
            bg_loads = []
            for rep in range(1, REPS + 1):
                _ = psutil.cpu_percent(interval=None)
                m = measure_once(fmt, t7_data, ser)
                bg_cpu = psutil.cpu_percent(interval=None)
                cpus.append(m["t_cpu_ms"])
                bg_loads.append(bg_cpu)
                raw_rows.append({
                    "gc_mode": gc_mode,
                    "format": fmt,
                    "rep": rep,
                    "wire_bytes": m["wire_bytes"],
                    "t_s_ms": round(m["t_s_ms"], 6),
                    "t_c_ms": round(m["t_c_ms"], 6),
                    "t_dc_ms": round(m["t_dc_ms"], 6),
                    "t_d_ms": round(m["t_d_ms"], 6),
                    "t_cpu_ms": round(m["t_cpu_ms"], 6),
                    "bg_cpu_pct": round(bg_cpu, 2),
                })
            gc.enable()
            q1, med, q3 = np.percentile(cpus, [25, 50, 75])
            ci_lo, ci_hi = bootstrap_ci(cpus)
            summary[gc_mode][fmt] = {
                "wire_bytes": raw_rows[-1]["wire_bytes"],
                "median": float(med),
                "iqr": float(q3 - q1),
                "ci": (ci_lo, ci_hi),
                "min": float(min(cpus)),
                "max": float(max(cpus)),
                "mean_bg_cpu": float(np.mean(bg_loads)),
                "cpus": cpus,
            }
            print(
                f"  {fmt:12s}: med={med:7.2f} ms, IQR={q3-q1:6.2f} ms, "
                f"CI=[{ci_lo:.2f}, {ci_hi:.2f}], min={min(cpus):.2f}, max={max(cpus):.2f}, "
                f"bg_cpu_mean={np.mean(bg_loads):.1f}%"
            )

        # Recompute E2E for all 4 profiles and paired bootstrap for MODERATE
        print(f"  -- Modelled E2E Medians ({gc_mode}) --")
        for net_name in NETWORK_NAMES:
            prof = PROFILES[net_name]
            e2es = {}
            for fmt in FORMATS:
                wb = summary[gc_mode][fmt]["wire_bytes"]
                t_t = prof.theoretical_transfer_time_sec(wb) * 1000.0
                vals = [c + t_t for c in summary[gc_mode][fmt]["cpus"]]
                lo, hi = bootstrap_ci(vals)
                e2es[fmt] = (float(np.median(vals)), lo, hi, vals)
            print(
                f"    {net_name:10s}: JSON={e2es['json'][0]:7.2f} | "
                f"GZIP={e2es['json_gzip'][0]:7.2f} [{e2es['json_gzip'][1]:.2f}, {e2es['json_gzip'][2]:.2f}] | "
                f"MP={e2es['messagepack'][0]:7.2f} [{e2es['messagepack'][1]:.2f}, {e2es['messagepack'][2]:.2f}]"
            )
            if net_name == "MODERATE":
                diff = np.array(e2es["json_gzip"][3]) - np.array(e2es["messagepack"][3])
                d_lo, d_hi = bootstrap_ci(diff)
                gzip_faster = int((diff < 0).sum())
                print(
                    f"    MODERATE paired diff (GZIP - MP): median={np.median(diff):.2f} ms, "
                    f"95% CI=[{d_lo:.2f}, {d_hi:.2f}] ms, GZIP faster in {gzip_faster}/{REPS} reps"
                )

    OUT_EXP.mkdir(parents=True, exist_ok=True)
    out_path = OUT_EXP / "exp_b_t7_50reps.csv"
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(raw_rows[0].keys()))
        w.writeheader()
        w.writerows(raw_rows)
    print(f"\nSaved {len(raw_rows)} rows to {out_path}")


if __name__ == "__main__":
    main()
