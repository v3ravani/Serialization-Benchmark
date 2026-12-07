"""
Controlled Level Sweep & Main Exp B Rerun Script (Task 3 / Item 11).

Runs GZIP (levels 1, 3, 6, 9) and Zstd (levels 1, 3, 9) on T1, T4, and T6
within the same process as the main Exp B scaling tiers, interleaving/randomizing
codec order on each repetition under HIGH_PRIORITY_CLASS and core-0 affinity, and
compares gzip.compress(mtime=0) vs zlib.compress at levels 6 and 9 on T6.
"""

import csv
import gzip
import json
import os
import random
import statistics
import sys
import time
import zlib
from pathlib import Path

import psutil

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = PROJECT_ROOT.parent
BATCHES_DIR = PROJECT_ROOT / "dataset-research" / "batches"
OUT_EXP = REPO_ROOT / "research-paper" / "research_experiment_outputs" / "experimental_results"

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.serialization.registry import SerializerRegistry
from src.serialization.zstd_json import zstd_compress, zstd_decompress


def set_controlled_env() -> None:
    proc = psutil.Process(os.getpid())
    try:
        proc.nice(psutil.HIGH_PRIORITY_CLASS)
    except (psutil.Error, OSError, AttributeError):
        pass
    try:
        proc.cpu_affinity([0])
    except (psutil.Error, OSError, AttributeError):
        pass


def main() -> None:
    set_controlled_env()
    rng = random.Random(20261127)

    all_500 = []
    for i in range(1, 101):
        with open(BATCHES_DIR / f"batch_{i:03d}.json", "r", encoding="utf-8") as f:
            all_500.extend(json.load(f)["records"])

    tiers = {
        "T1_5rec": all_500[:5],
        "T4_125rec": all_500[:125],
        "T6_500rec": all_500[:500],
    }

    # 1. Check GZIP level 9 vs level 6 against raw zlib on T6
    t6_json = json.dumps(tiers["T6_500rec"], separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    g6 = gzip.compress(t6_json, compresslevel=6, mtime=0)
    g9 = gzip.compress(t6_json, compresslevel=9, mtime=0)
    z6 = zlib.compress(t6_json, level=6)
    z9 = zlib.compress(t6_json, level=9)
    print(f"T6 gzip(mtime=0) L6={len(g6)} B, L9={len(g9)} B (diff={len(g9)-len(g6):+d} B)")
    print(f"T6 zlib.compress L6={len(z6)} B, L9={len(z9)} B (diff={len(z9)-len(z6):+d} B)")

    # 2. Main Exp B baseline formats + interleaved level sweep in one run
    reg = SerializerRegistry()
    codec_specs = [
        ("gzip", 1), ("gzip", 3), ("gzip", 6), ("gzip", 9),
        ("zstd", 1), ("zstd", 3), ("zstd", 9),
    ]
    rows = []
    for tier_name, tier_data in tiers.items():
        raw_bytes = json.dumps(tier_data, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        # Interleaved warmups (5 per codec)
        for _ in range(5):
            order = list(codec_specs)
            rng.shuffle(order)
            for codec, lvl in order:
                if codec == "gzip":
                    c = gzip.compress(reg.get("json").serialize(tier_data), compresslevel=lvl, mtime=0)
                    _ = reg.get("json").deserialize(gzip.decompress(c))
                else:
                    c = zstd_compress(reg.get("json").serialize(tier_data), level=lvl)
                    _ = reg.get("json").deserialize(zstd_decompress(c))

        timings = {spec: [] for spec in codec_specs}
        wire_sizes = {}
        for _ in range(50):
            order = list(codec_specs)
            rng.shuffle(order)
            for codec, lvl in order:
                t0 = time.perf_counter_ns()
                jb = reg.get("json").serialize(tier_data)
                if codec == "gzip":
                    c = gzip.compress(jb, compresslevel=lvl, mtime=0)
                    d = gzip.decompress(c)
                else:
                    c = zstd_compress(jb, level=lvl)
                    d = zstd_decompress(c)
                _ = reg.get("json").deserialize(d)
                elapsed_ms = (time.perf_counter_ns() - t0) / 1_000_000.0
                timings[(codec, lvl)].append(elapsed_ms)
                wire_sizes[(codec, lvl)] = len(c)

        for spec in codec_specs:
            codec, lvl = spec
            wb = wire_sizes[spec]
            rows.append({
                "tier": tier_name,
                "record_count": len(tier_data),
                "codec": codec,
                "level": lvl,
                "raw_bytes": len(raw_bytes),
                "wire_bytes": wb,
                "reduction_pct": round((1.0 - wb / len(raw_bytes)) * 100.0, 2),
                "median_t_cpu_ms": round(statistics.median(timings[spec]), 4),
            })

    OUT_EXP.mkdir(parents=True, exist_ok=True)
    out_path = OUT_EXP / "exp_b_level_sweep_interleaved_preview.csv"
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {out_path}")


if __name__ == "__main__":
    main()
