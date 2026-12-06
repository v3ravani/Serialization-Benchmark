"""
Phase 1B: Rerun compression-level sweep (GZIP 1, 3, 6, 9 and Zstd 1, 3, 9 on T1, T4, T6)
with 50 measured reps + 5 warmups, HIGH_PRIORITY_CLASS, core 0 affinity, GC enabled.
Also verifies whether GZIP level 9 > level 6 byte size on T6 is deterministic and
independent of mtime/header bytes.
"""

import csv
import gc
import gzip
import json
import os
import statistics
import sys
import time
import zlib
from pathlib import Path

import numpy as np
import psutil

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.serialization.zstd_json import zstd_compress, zstd_decompress

REPO_ROOT = PROJECT_ROOT.parent
BATCHES_DIR = PROJECT_ROOT / "dataset-research" / "batches"
OUT_EXP = REPO_ROOT / "research-paper" / "research_experiment_outputs" / "experimental_results"

SWEEP_TIERS_SPEC = [("T1_5rec", 5), ("T4_125rec", 125), ("T6_500rec", 500)]
SWEEP_CODEC_LEVELS = [
    ("gzip", 1), ("gzip", 3), ("gzip", 6), ("gzip", 9),
    ("zstd", 1), ("zstd", 3), ("zstd", 9),
]
SWEEP_REPS = 50
SWEEP_WARMUPS = 5


def run_compression_sweep(
    out_dir: Path = OUT_EXP,
    batches_dir: Path = BATCHES_DIR,
) -> tuple[list[dict], list[dict]]:
    """Run the authoritative 50-rep (+5 warmup) GZIP/Zstd level sweep on T1, T4, T6."""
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
        with open(batches_dir / f"batch_{i:03d}.json", "r", encoding="utf-8") as f:
            all_500.extend(json.load(f)["records"])

    # 1. Verify GZIP level 6 vs 9 determinism and zlib raw size on T6
    t6_jb = json.dumps(all_500, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    g6_a = gzip.compress(t6_jb, compresslevel=6, mtime=0)
    g6_b = gzip.compress(t6_jb, compresslevel=6, mtime=0)
    g9_a = gzip.compress(t6_jb, compresslevel=9, mtime=0)
    g9_b = gzip.compress(t6_jb, compresslevel=9, mtime=0)
    z6 = zlib.compress(t6_jb, level=6)
    z9 = zlib.compress(t6_jb, level=9)
    print("=== GZIP L6 vs L9 DETERMINISM CHECK (T6) ===")
    print(f"gzip(mtime=0) L6: {len(g6_a)} B (deterministic={g6_a == g6_b}) | L9: {len(g9_a)} B (deterministic={g9_a == g9_b})")
    print(f"zlib L6: {len(z6)} B | L9: {len(z9)} B | diff(L9-L6)={len(z9)-len(z6):+d} B")

    # 2. 50-rep + 5-warmup sweep
    sweep_tiers = [(name, all_500[:count]) for name, count in SWEEP_TIERS_SPEC]
    sweep_rows = []
    gzip_rows = []
    for tier_name, tier_records in sweep_tiers:
        raw_bytes = len(json.dumps(tier_records, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
        for codec, lvl in SWEEP_CODEC_LEVELS:
            for _ in range(SWEEP_WARMUPS):
                jb = json.dumps(tier_records, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
                wb = gzip.compress(jb, compresslevel=lvl) if codec == "gzip" else zstd_compress(jb, level=lvl)
                dc = gzip.decompress(wb) if codec == "gzip" else zstd_decompress(wb)
                _ = json.loads(dc.decode("utf-8"))

            ts_l, tc_l, tdc_l, td_l, cpu_l = [], [], [], [], []
            wire_len = 0
            for _ in range(SWEEP_REPS):
                t0 = time.perf_counter_ns()
                jb = json.dumps(tier_records, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
                ts = (time.perf_counter_ns() - t0) / 1e6
                t0 = time.perf_counter_ns()
                wb = gzip.compress(jb, compresslevel=lvl) if codec == "gzip" else zstd_compress(jb, level=lvl)
                tc = (time.perf_counter_ns() - t0) / 1e6
                wire_len = len(wb)
                t0 = time.perf_counter_ns()
                dc = gzip.decompress(wb) if codec == "gzip" else zstd_decompress(wb)
                tdc = (time.perf_counter_ns() - t0) / 1e6
                t0 = time.perf_counter_ns()
                _ = json.loads(dc.decode("utf-8"))
                td = (time.perf_counter_ns() - t0) / 1e6
                ts_l.append(ts); tc_l.append(tc); tdc_l.append(tdc); td_l.append(td)
                cpu_l.append(ts + tc + tdc + td)

            q1, med_cpu, q3 = np.percentile(cpu_l, [25, 50, 75])
            row_sw = {
                "tier": tier_name,
                "record_count": len(tier_records),
                "codec": codec,
                "level": lvl,
                "raw_bytes": raw_bytes,
                "wire_bytes": wire_len,
                "reduction_pct": round((raw_bytes - wire_len) / raw_bytes * 100.0, 4),
                "median_t_s_ms": round(float(np.median(ts_l)), 6),
                "median_t_c_ms": round(float(np.median(tc_l)), 6),
                "median_t_dc_ms": round(float(np.median(tdc_l)), 6),
                "median_t_d_ms": round(float(np.median(td_l)), 6),
                "median_t_cpu_ms": round(float(med_cpu), 6),
                "iqr_t_cpu_ms": round(float(q3 - q1), 6),
            }
            sweep_rows.append(row_sw)
            print(f"  {tier_name:10s} {codec:4s} L{lvl}: wire={wire_len:6d} B ({row_sw['reduction_pct']:.2f}%), cpu_med={med_cpu:.3f} ms (IQR={q3-q1:.2f})")
            if codec == "gzip":
                gzip_rows.append({
                    "tier": tier_name,
                    "record_count": len(tier_records),
                    "gzip_level": lvl,
                    "raw_bytes": raw_bytes,
                    "wire_bytes": wire_len,
                    "reduction_pct": row_sw["reduction_pct"],
                    "mean_t_s_ms": row_sw["median_t_s_ms"],
                    "mean_t_c_ms": row_sw["median_t_c_ms"],
                    "mean_t_dc_ms": row_sw["median_t_dc_ms"],
                    "mean_t_d_ms": row_sw["median_t_d_ms"],
                    "mean_t_cpu_ms": row_sw["median_t_cpu_ms"],
                })

    with open(out_dir / "exp_b_compression_level_sweep.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(sweep_rows[0].keys()))
        w.writeheader()
        w.writerows(sweep_rows)
    with open(out_dir / "exp_b_gzip_level_sweep.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(gzip_rows[0].keys()))
        w.writeheader()
        w.writerows(gzip_rows)
    print("\nSaved 50-rep compression level sweep CSVs.")
    return sweep_rows, gzip_rows


def main():
    run_compression_sweep(OUT_EXP, BATCHES_DIR)


if __name__ == "__main__":
    main()
