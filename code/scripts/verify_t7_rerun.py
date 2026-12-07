"""
Isolated re-run of T7 (2,000 records) ONLY to capture per-repetition raw timings
with GC disabled during timed calls (since exp_b_workload_scaling.csv did not store per-rep rows).
"""
import csv
import gc
import gzip
import json
import statistics
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.network.profiles import PROFILES
from src.serialization import get_serializer

BATCHES_DIR = PROJECT_ROOT / "dataset-research" / "batches"
OUT_EXP = PROJECT_ROOT.parent / "research-paper" / "research_experiment_outputs" / "experimental_results"

all_500 = []
for bf in sorted(BATCHES_DIR.glob("batch_*.json")):
    with open(bf, "r", encoding="utf-8") as f:
        all_500.extend(json.load(f)["records"])

t7_data = all_500 * 4  # 2,000 records (4x tiled 500 unique records)
raw_bytes = len(json.dumps(t7_data, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))

FORMATS = ["json", "json_gzip", "messagepack"]
NETWORKS = ["FAST", "MODERATE", "SLOW", "VERY_SLOW"]
serializers = {f: get_serializer(f) for f in FORMATS}

def measure_once(fmt, data, ser):
    gc.collect()
    was_enabled = gc.isenabled()
    gc.disable()
    try:
        if fmt == "json":
            t0 = time.perf_counter_ns()
            w = ser.serialize(data)
            ts = (time.perf_counter_ns() - t0) / 1e6
            tc = 0.0
            t0 = time.perf_counter_ns()
            _ = ser.deserialize(w)
            td = (time.perf_counter_ns() - t0) / 1e6
            tdc = 0.0
        elif fmt == "json_gzip":
            t0 = time.perf_counter_ns()
            jb = json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
            ts = (time.perf_counter_ns() - t0) / 1e6
            t0 = time.perf_counter_ns()
            w = gzip.compress(jb, compresslevel=6)
            tc = (time.perf_counter_ns() - t0) / 1e6
            t0 = time.perf_counter_ns()
            db = gzip.decompress(w)
            tdc = (time.perf_counter_ns() - t0) / 1e6
            t0 = time.perf_counter_ns()
            _ = json.loads(db.decode("utf-8"))
            td = (time.perf_counter_ns() - t0) / 1e6
        else:
            t0 = time.perf_counter_ns()
            w = ser.serialize(data)
            ts = (time.perf_counter_ns() - t0) / 1e6
            tc = 0.0
            t0 = time.perf_counter_ns()
            _ = ser.deserialize(w)
            td = (time.perf_counter_ns() - t0) / 1e6
            tdc = 0.0
    finally:
        if was_enabled:
            gc.enable()
    return len(w), ts, tc, tdc, td

rows = []
summary = {}
for fmt in FORMATS:
    ser = serializers[fmt]
    for _ in range(3):
        measure_once(fmt, t7_data, ser)
    reps = []
    for rep in range(1, 21):
        wb, ts, tc, tdc, td = measure_once(fmt, t7_data, ser)
        cpu = ts + tc + tdc + td
        reps.append({"rep": rep, "wire_bytes": wb, "ts": ts, "tc": tc, "tdc": tdc, "td": td, "cpu": cpu})
        rows.append({"format": fmt, "rep": rep, "wire_bytes": wb, "t_s_ms": round(ts, 4), "t_c_ms": round(tc, 4), "t_dc_ms": round(tdc, 4), "t_d_ms": round(td, 4), "t_cpu_ms": round(cpu, 4)})
    cpus = [r["cpu"] for r in reps]
    q1, q3 = sorted(cpus)[4], sorted(cpus)[14]
    summary[fmt] = {
        "wire_bytes": reps[0]["wire_bytes"],
        "median_ts": statistics.median(r["ts"] for r in reps),
        "median_tc": statistics.median(r["tc"] for r in reps),
        "median_tdc": statistics.median(r["tdc"] for r in reps),
        "median_td": statistics.median(r["td"] for r in reps),
        "median_cpu": statistics.median(cpus),
        "mean_cpu": statistics.mean(cpus),
        "sd_cpu": statistics.stdev(cpus),
        "iqr_cpu": q3 - q1,
    }

OUT_EXP.mkdir(parents=True, exist_ok=True)
with open(OUT_EXP / "exp_b_t7_raw_reps.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

print("=== T7 RE-RUN (20 reps, GC disabled during timed calls) ===")
for fmt, s in summary.items():
    print(f"{fmt:12s}: wire={s['wire_bytes']} B | median_CPU={s['median_cpu']:.4f} ms (IQR={s['iqr_cpu']:.4f}) | mean_CPU={s['mean_cpu']:.4f} (SD={s['sd_cpu']:.4f}) | ts={s['median_ts']:.4f}, tc={s['median_tc']:.4f}, tdc={s['median_tdc']:.4f}, td={s['median_td']:.4f}")

print("\n=== T7 E2E (using median CPU + modelled T_t) ===")
for net in NETWORKS:
    prof = PROFILES[net]
    e2es = {}
    for fmt in FORMATS:
        tt = prof.theoretical_transfer_time_sec(summary[fmt]["wire_bytes"]) * 1000.0
        e2es[fmt] = summary[fmt]["median_cpu"] + tt
    best_fmt = min(e2es, key=e2es.get)
    gain = ((e2es["json"] - e2es[best_fmt]) / e2es["json"]) * 100.0
    print(f"{net:9s}: JSON={e2es['json']:.4f}, GZIP={e2es['json_gzip']:.4f}, MP={e2es['messagepack']:.4f} | Winner={best_fmt} (-{gain:.2f}%)")

print("\n=== T7 Break-Even (using median CPU) ===")
for name, a, b in [("json_vs_json_gzip", "json", "json_gzip"), ("messagepack_vs_json_gzip", "messagepack", "json_gzip")]:
    s_saved = summary[a]["wire_bytes"] - summary[b]["wire_bytes"]
    extra_cpu = summary[b]["median_cpu"] - summary[a]["median_cpu"]
    b_be = (s_saved * 8.0) / (extra_cpu * 1000.0) if extra_cpu > 0 else None
    b_be_str = f"{b_be:.2f} Mbps" if b_be is not None else "N/A"
    print(f"{name:26s}: s_saved={s_saved} B, extra_cpu={extra_cpu:.4f} ms, B_BE={b_be_str}")
