"""
Master Experimental Runner for Serialization-Benchmark Research.

Executes:
  - Experiment A: 100-dataset matrix (100 datasets x up to 6 formats x 5 measured repetitions = 3,000 runs,
                  evaluated across 4 analytic network profiles = 12,000 modelled evaluations)
                  plus HTTP /data API verification (100 datasets x up to 6 formats = 600 API checks).
  - Experiment B: Workload scaling (7 tiers x up to 6 formats, 50-rep T7 and compression-level sweep).
  - Experiment C: Resource profiling (tracemalloc peak heap + wall-clock roundtrip + psutil CPU) across 3 tiers.

Outputs raw measurements, aggregated CSVs, and execution logs to:
  research-paper/research_experiment_outputs/experimental_results/
"""

import csv
import datetime
import gc
import gzip
import importlib.metadata
import json
import logging
import os
import platform
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

import msgpack
import numpy as np
import psutil

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi.testclient import TestClient

from scripts.run_phase1b_sweep import (
    SWEEP_CODEC_LEVELS,
    SWEEP_REPS,
    SWEEP_TIERS_SPEC,
    run_compression_sweep,
)
from src.api.server import app
from src.network.profiles import PROFILES
from src.serialization import HAS_ORJSON, HAS_ZSTD, get_serializer
from src.serialization.zstd_json import zstd_compress, zstd_decompress

REPO_ROOT = PROJECT_ROOT.parent
BATCHES_DIR = PROJECT_ROOT / "dataset-research" / "batches"
OUT_EXP = REPO_ROOT / "research-paper" / "research_experiment_outputs" / "experimental_results"

FORMATS = ["json", "json_gzip", "messagepack", "messagepack_gzip"]
if HAS_ORJSON:
    FORMATS.append("json_orjson")
if HAS_ZSTD:
    FORMATS.append("json_zstd")
NETWORK_NAMES = ["FAST", "MODERATE", "SLOW", "VERY_SLOW"]
REPETITIONS = 5
WARMUP_RUNS = 1


def setup_logger(log_path: Path) -> logging.Logger:
    logger = logging.getLogger("research_experiments")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    fh = logging.FileHandler(log_path, mode="w", encoding="utf-8")
    sh = logging.StreamHandler(sys.stdout)
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    fh.setFormatter(fmt)
    sh.setFormatter(fmt)
    logger.addHandler(fh)
    logger.addHandler(sh)
    return logger


def measure_format_once(fmt: str, data: list, serializer) -> dict:
    """
    Measure one repetition of serialization + deserialization,
    splitting T_s, T_c, T_dc, T_d accurately.
    """
    if fmt in ("json", "messagepack", "json_orjson"):
        t0 = time.perf_counter_ns()
        wire_bytes = serializer.serialize(data)
        t_s_ms = (time.perf_counter_ns() - t0) / 1_000_000.0
        t_c_ms = 0.0

        t0 = time.perf_counter_ns()
        decoded = serializer.deserialize(wire_bytes)
        t_d_ms = (time.perf_counter_ns() - t0) / 1_000_000.0
        t_dc_ms = 0.0

    elif fmt == "json_gzip":
        # Split T_s (JSON encode) and T_c (GZIP compress)
        t0 = time.perf_counter_ns()
        json_bytes = json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        t_s_ms = (time.perf_counter_ns() - t0) / 1_000_000.0

        t0 = time.perf_counter_ns()
        wire_bytes = gzip.compress(json_bytes, compresslevel=6)
        t_c_ms = (time.perf_counter_ns() - t0) / 1_000_000.0

        # Split T_dc (GZIP decompress) and T_d (JSON decode)
        t0 = time.perf_counter_ns()
        decomp_bytes = gzip.decompress(wire_bytes)
        t_dc_ms = (time.perf_counter_ns() - t0) / 1_000_000.0

        t0 = time.perf_counter_ns()
        decoded = json.loads(decomp_bytes.decode("utf-8"))
        t_d_ms = (time.perf_counter_ns() - t0) / 1_000_000.0

    elif fmt == "messagepack_gzip":
        t0 = time.perf_counter_ns()
        packed = msgpack.packb(data, use_bin_type=True)
        t_s_ms = (time.perf_counter_ns() - t0) / 1_000_000.0

        t0 = time.perf_counter_ns()
        wire_bytes = gzip.compress(packed, compresslevel=6)
        t_c_ms = (time.perf_counter_ns() - t0) / 1_000_000.0

        t0 = time.perf_counter_ns()
        decomp = gzip.decompress(wire_bytes)
        t_dc_ms = (time.perf_counter_ns() - t0) / 1_000_000.0

        t0 = time.perf_counter_ns()
        decoded = msgpack.unpackb(decomp, raw=False)
        t_d_ms = (time.perf_counter_ns() - t0) / 1_000_000.0

    elif fmt == "json_zstd":
        t0 = time.perf_counter_ns()
        json_bytes = json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        t_s_ms = (time.perf_counter_ns() - t0) / 1_000_000.0

        t0 = time.perf_counter_ns()
        wire_bytes = zstd_compress(json_bytes, level=3)
        t_c_ms = (time.perf_counter_ns() - t0) / 1_000_000.0

        t0 = time.perf_counter_ns()
        decomp_bytes = zstd_decompress(wire_bytes)
        t_dc_ms = (time.perf_counter_ns() - t0) / 1_000_000.0

        t0 = time.perf_counter_ns()
        decoded = json.loads(decomp_bytes.decode("utf-8"))
        t_d_ms = (time.perf_counter_ns() - t0) / 1_000_000.0
    else:
        raise ValueError(f"Unsupported format: {fmt}")

    ok = isinstance(decoded, list) and len(decoded) == len(data)
    return {
        "wire_bytes": len(wire_bytes),
        "wire_payload": wire_bytes,
        "t_s_ms": t_s_ms,
        "t_c_ms": t_c_ms,
        "t_dc_ms": t_dc_ms,
        "t_d_ms": t_d_ms,
        "verified": ok,
    }


def run_exp_a_dataset_format(
    *,
    ds_id: str,
    records: list,
    raw_json_bytes: int,
    fmt: str,
    ser,
    repetitions: int = REPETITIONS,
    warmups: int = WARMUP_RUNS,
    network_names: list[str] | None = None,
) -> dict:
    """Execute one Experiment A (dataset, format) combination with full/partial/zero cell accounting."""
    net_names = network_names if network_names is not None else NETWORK_NAMES
    excluded_warmups = 0
    completed_phys = 0
    failed_phys = 0
    rep_measurements: list[dict] = []
    last_wire_payload = b""
    errors: list[str] = []

    for warmup_idx in range(1, warmups + 1):
        try:
            _ = measure_format_once(fmt, records, ser)
            excluded_warmups += 1
        except Exception as exc:  # noqa: BLE001
            errors.append(f"Exp A warmup error in {ds_id}, {fmt}, warmup={warmup_idx}: {exc}")

    for rep in range(1, repetitions + 1):
        try:
            m = measure_format_once(fmt, records, ser)
            last_wire_payload = m.pop("wire_payload")
            if m["verified"]:
                completed_phys += 1
                m["repetition"] = rep
                rep_measurements.append(m)
            else:
                failed_phys += 1
                errors.append(f"Verification failed: {ds_id}, {fmt}, rep={rep}")
        except Exception as exc:  # noqa: BLE001
            failed_phys += 1
            errors.append(f"Error in {ds_id}, {fmt}, rep={rep}: {exc}")

    raw_rows: list[dict] = []
    cell_rows: list[dict] = []
    n_nets = len(net_names)

    if completed_phys == repetitions:
        cell_status = "complete"
        full_cells = n_nets
        partial_cells = 0
        zero_success_cells = 0
    elif completed_phys > 0:
        cell_status = "partial"
        full_cells = 0
        partial_cells = n_nets
        zero_success_cells = 0
    else:
        cell_status = "zero_success"
        full_cells = 0
        partial_cells = 0
        zero_success_cells = n_nets

    if rep_measurements:
        wire_bytes = rep_measurements[0]["wire_bytes"]
        cr = wire_bytes / raw_json_bytes
        reduction_pct = ((raw_json_bytes - wire_bytes) / raw_json_bytes) * 100.0

        for net_name in net_names:
            prof = PROFILES[net_name]
            t_t_ms = prof.theoretical_transfer_time_sec(wire_bytes) * 1000.0

            e2e_list: list[float] = []
            ser_total_list: list[float] = []
            deser_total_list: list[float] = []

            for m in rep_measurements:
                rep_idx = m["repetition"]
                t_ser_total = m["t_s_ms"] + m["t_c_ms"]
                t_deser_total = m["t_dc_ms"] + m["t_d_ms"]
                t_e2e = t_ser_total + t_t_ms + t_deser_total
                throughput_kbs = (raw_json_bytes / 1024.0) / (t_e2e / 1000.0) if t_e2e > 0 else 0.0

                e2e_list.append(t_e2e)
                ser_total_list.append(t_ser_total)
                deser_total_list.append(t_deser_total)

                raw_rows.append({
                    "dataset_id": ds_id,
                    "format": fmt,
                    "network_profile": net_name,
                    "repetition": rep_idx,
                    "raw_bytes": raw_json_bytes,
                    "wire_bytes": wire_bytes,
                    "compression_ratio": round(cr, 6),
                    "reduction_pct": round(reduction_pct, 4),
                    "t_s_ms": round(m["t_s_ms"], 6),
                    "t_c_ms": round(m["t_c_ms"], 6),
                    "t_t_ms": round(t_t_ms, 6),
                    "t_dc_ms": round(m["t_dc_ms"], 6),
                    "t_d_ms": round(m["t_d_ms"], 6),
                    "t_ser_total_ms": round(t_ser_total, 6),
                    "t_deser_total_ms": round(t_deser_total, 6),
                    "t_e2e_ms": round(t_e2e, 6),
                    "throughput_kb_s": round(throughput_kbs, 4),
                })

            cell_rows.append({
                "dataset_id": ds_id,
                "format": fmt,
                "network_profile": net_name,
                "bandwidth_mbps": prof.bandwidth_mbps,
                "network_latency_ms": prof.latency_ms,
                "raw_bytes": raw_json_bytes,
                "wire_bytes": wire_bytes,
                "compression_ratio": round(cr, 6),
                "reduction_pct": round(reduction_pct, 4),
                "mean_t_s_ms": round(statistics.mean(m["t_s_ms"] for m in rep_measurements), 6),
                "mean_t_c_ms": round(statistics.mean(m["t_c_ms"] for m in rep_measurements), 6),
                "t_t_ms": round(t_t_ms, 6),
                "mean_t_dc_ms": round(statistics.mean(m["t_dc_ms"] for m in rep_measurements), 6),
                "mean_t_d_ms": round(statistics.mean(m["t_d_ms"] for m in rep_measurements), 6),
                "mean_t_ser_total_ms": round(statistics.mean(ser_total_list), 6),
                "mean_t_deser_total_ms": round(statistics.mean(deser_total_list), 6),
                "mean_t_e2e_ms": round(statistics.mean(e2e_list), 6),
                "median_t_e2e_ms": round(statistics.median(e2e_list), 6),
                "std_t_e2e_ms": round(statistics.stdev(e2e_list), 6) if len(e2e_list) > 1 else 0.0,
                "mean_throughput_kb_s": round((raw_json_bytes / 1024.0) / (statistics.mean(e2e_list) / 1000.0), 4),
                "planned_reps": repetitions,
                "successful_reps": completed_phys,
                "cell_status": cell_status,
            })

    return {
        "excluded_warmups": excluded_warmups,
        "completed_phys": completed_phys,
        "failed_phys": failed_phys,
        "last_wire_payload": last_wire_payload,
        "raw_rows": raw_rows,
        "cell_rows": cell_rows,
        "full_cells": full_cells,
        "partial_cells": partial_cells,
        "zero_success_cells": zero_success_cells,
        "cell_status": cell_status,
        "errors": errors,
    }


def run_exp_c_profile(
    *,
    tier_label: str,
    tier_data: list,
    cpu_loops: int,
    fmt: str,
    ser,
    proc,
    warmups: int = 3,
) -> dict:
    """Execute one Experiment C resource profile with per-iteration loop accounting."""
    raw_bytes = len(json.dumps(tier_data, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
    excluded_warmups = 0
    completed_loops = 0
    try:
        for _ in range(warmups):
            p = ser.serialize(tier_data)
            _ = ser.deserialize(p)
            excluded_warmups += 1

        gc.collect()
        tracemalloc.start()
        wire_p = ser.serialize(tier_data)
        _, ser_peak_b = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        gc.collect()
        tracemalloc.start()
        dec_obj = ser.deserialize(wire_p)
        _, deser_peak_b = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        del dec_obj

        gc.collect()
        ct_start = proc.cpu_times()
        wall_start = time.perf_counter_ns()
        for _ in range(cpu_loops):
            w = ser.serialize(tier_data)
            _ = ser.deserialize(w)
            completed_loops += 1
        wall_ms = (time.perf_counter_ns() - wall_start) / 1_000_000.0
        ct_end = proc.cpu_times()
        rss_after = proc.memory_info().rss

        cpu_total_ms = ((ct_end.user + ct_end.system) - (ct_start.user + ct_start.system)) * 1000.0
        cpu_per_op_ms = cpu_total_ms / cpu_loops
        wall_per_op_ms = wall_ms / cpu_loops
        cpu_util_pct = min(100.0, (cpu_total_ms / wall_ms) * 100.0) if wall_ms > 0 else 0.0

        return {
            "row": {
                "workload_tier": tier_label,
                "record_count": len(tier_data),
                "raw_kb": round(raw_bytes / 1024.0, 2),
                "format": fmt,
                "wire_bytes": len(wire_p),
                "ser_peak_heap_kb": round(ser_peak_b / 1024.0, 2),
                "deser_peak_heap_kb": round(deser_peak_b / 1024.0, 2),
                "max_peak_heap_kb": round(max(ser_peak_b, deser_peak_b) / 1024.0, 2),
                "process_rss_mb": round(rss_after / (1024 * 1024), 2),
                "cpu_loops": cpu_loops,
                "cpu_time_per_roundtrip_ms": round(cpu_per_op_ms, 4),
                "wall_time_per_roundtrip_ms": round(wall_per_op_ms, 4),
                "cpu_utilization_pct": round(cpu_util_pct, 2),
            },
            "profile_completed": True,
            "completed_loops": completed_loops,
            "failed_loops": 0,
            "excluded_warmups": excluded_warmups,
            "error": None,
        }
    except Exception as exc:  # noqa: BLE001
        if tracemalloc.is_tracing():
            tracemalloc.stop()
        return {
            "row": None,
            "profile_completed": False,
            "completed_loops": completed_loops,
            "failed_loops": cpu_loops - completed_loops,
            "excluded_warmups": excluded_warmups,
            "error": f"Exp C error in {tier_label}/{fmt}: {exc}",
        }


def build_execution_summary(
    *,
    elapsed_total: float,
    datasets_processed: int,
    exp_a_planned_phys: int,
    exp_a_completed_phys: int,
    exp_a_failed_phys: int,
    exp_a_excluded_warmups: int,
    exp_a_raw_csv_rows: int,
    exp_a_cell_summaries: int,
    exp_a_planned_cells: int | None = None,
    exp_a_completed_cells: int | None = None,
    exp_a_partial_cells: int = 0,
    exp_a_zero_success_cells: int = 0,
    exp_a_http_planned: int,
    exp_a_http_passed: int,
    exp_a_http_failed: int,
    exp_b_planned_phys: int = 0,
    exp_b_completed_phys: int = 0,
    exp_b_failed_phys: int = 0,
    exp_b_excluded_warmups: int = 0,
    exp_b_modelled_evals: int = 0,
    exp_b_raw_csv_rows: int = 0,
    exp_b_planned_cells: int = 0,
    exp_b_scaling_cells: int = 0,
    exp_b_partial_cells: int = 0,
    exp_b_zero_rep_cells: int = 0,
    exp_b_scaling_csv_rows: int | None = None,
    exp_b_sweep_planned_runs: int = 0,
    exp_b_sweep_completed_runs: int = 0,
    exp_b_sweep_failed_runs: int = 0,
    exp_b_sweep_excluded_warmups: int = 0,
    exp_b_sweep_planned_cells: int = 0,
    exp_b_sweep_cells: int = 0,
    exp_b_sweep_partial_cells: int = 0,
    exp_b_sweep_zero_rep_cells: int = 0,
    exp_b_sweep_csv_rows: int = 0,
    exp_c_planned_profiles: int = 0,
    exp_c_completed_profiles: int = 0,
    exp_c_failed_profiles: int = 0,
    exp_c_planned_loops: int = 0,
    exp_c_completed_loops: int = 0,
    exp_c_failed_loops: int = 0,
    exp_c_excluded_warmups: int = 0,
    exp_c_rows: list[dict] | None = None,
    errors: list[str] | None = None,
) -> dict:
    """Build execution_summary.json distinguishing planned, completed, partial, failed, and modelled counts."""
    exp_c_rows = exp_c_rows or []
    errors = errors or []
    if exp_b_scaling_csv_rows is None:
        exp_b_scaling_csv_rows = exp_b_scaling_cells + exp_b_partial_cells
    if exp_a_planned_cells is None:
        exp_a_planned_cells = exp_a_http_planned * len(NETWORK_NAMES)
    if exp_a_completed_cells is None:
        exp_a_completed_cells = (
            exp_a_cell_summaries
            if (exp_a_partial_cells == 0 and exp_a_zero_success_cells == 0)
            else max(0, exp_a_cell_summaries - exp_a_partial_cells)
        )
    exp_a_planned_model = exp_a_planned_phys * len(NETWORK_NAMES)
    exp_b_planned_model = exp_b_planned_phys * len(NETWORK_NAMES)

    reconciliation = {
        "exp_a_runs_reconciled": exp_a_planned_phys > 0 and (exp_a_completed_phys + exp_a_failed_phys == exp_a_planned_phys),
        "exp_a_http_reconciled": exp_a_http_planned > 0 and (exp_a_http_passed + exp_a_http_failed == exp_a_http_planned),
        "exp_a_cells_reconciled": exp_a_planned_cells > 0 and (exp_a_completed_cells + exp_a_partial_cells + exp_a_zero_success_cells == exp_a_planned_cells),
        "exp_b_runs_reconciled": exp_b_planned_phys > 0 and (exp_b_completed_phys + exp_b_failed_phys == exp_b_planned_phys),
        "exp_b_cells_reconciled": exp_b_planned_cells > 0 and (exp_b_scaling_cells + exp_b_partial_cells + exp_b_zero_rep_cells == exp_b_planned_cells),
        "sweep_runs_reconciled": exp_b_sweep_planned_runs > 0 and (exp_b_sweep_completed_runs + exp_b_sweep_failed_runs == exp_b_sweep_planned_runs),
        "sweep_cells_reconciled": exp_b_sweep_planned_cells > 0 and (exp_b_sweep_cells + exp_b_sweep_partial_cells + exp_b_sweep_zero_rep_cells == exp_b_sweep_planned_cells),
        "exp_c_profiles_reconciled": exp_c_planned_profiles > 0 and (exp_c_completed_profiles + exp_c_failed_profiles == exp_c_planned_profiles),
        "exp_c_loops_reconciled": exp_c_planned_loops > 0 and (exp_c_completed_loops + exp_c_failed_loops == exp_c_planned_loops),
    }
    all_reconciled = all(reconciliation.values())
    no_failures = (
        exp_a_failed_phys == 0
        and exp_a_partial_cells == 0
        and exp_a_zero_success_cells == 0
        and exp_a_http_failed == 0
        and exp_b_failed_phys == 0
        and exp_b_partial_cells == 0
        and exp_b_zero_rep_cells == 0
        and exp_b_sweep_failed_runs == 0
        and exp_b_sweep_partial_cells == 0
        and exp_b_sweep_zero_rep_cells == 0
        and exp_c_failed_profiles == 0
        and exp_c_failed_loops == 0
        and len(errors) == 0
    )
    all_ok = all_reconciled and no_failures
    return {
        "status": "complete" if all_ok else "partial_with_errors",
        "completed_at_utc": datetime.datetime.now(datetime.UTC).isoformat(),
        "total_duration_seconds": round(elapsed_total, 2),
        "datasets_processed": datasets_processed,
        "exp_a_planned_physical_runs": exp_a_planned_phys,
        "exp_a_completed_physical_runs": exp_a_completed_phys,
        "exp_a_failed_physical_runs": exp_a_failed_phys,
        "exp_a_excluded_warmups": exp_a_excluded_warmups,
        "exp_a_modelled_network_evaluations": exp_a_raw_csv_rows,
        "exp_a_raw_csv_rows": exp_a_raw_csv_rows,
        "exp_a_cell_summaries": exp_a_cell_summaries,
        "exp_a_planned_cells": exp_a_planned_cells,
        "exp_a_completed_cells": exp_a_completed_cells,
        "exp_a_partial_cells": exp_a_partial_cells,
        "exp_a_zero_success_cells": exp_a_zero_success_cells,
        "exp_a_http_api_planned": exp_a_http_planned,
        "exp_a_http_api_passed": exp_a_http_passed,
        "exp_a_http_api_failed": exp_a_http_failed,
        "exp_b_planned_physical_runs": exp_b_planned_phys,
        "exp_b_completed_physical_runs": exp_b_completed_phys,
        "exp_b_failed_physical_runs": exp_b_failed_phys,
        "exp_b_excluded_warmups": exp_b_excluded_warmups,
        "exp_b_modelled_network_evaluations": exp_b_modelled_evals,
        "exp_b_raw_csv_rows": exp_b_raw_csv_rows,
        "exp_b_planned_cells": exp_b_planned_cells,
        "exp_b_scaling_cells": exp_b_scaling_cells,
        "exp_b_partial_cells": exp_b_partial_cells,
        "exp_b_zero_rep_cells": exp_b_zero_rep_cells,
        "exp_b_scaling_csv_rows": exp_b_scaling_csv_rows,
        "exp_b_sweep_planned_cells": exp_b_sweep_planned_cells,
        "exp_b_sweep_cells": exp_b_sweep_cells,
        "exp_b_sweep_partial_cells": exp_b_sweep_partial_cells,
        "exp_b_sweep_zero_rep_cells": exp_b_sweep_zero_rep_cells,
        "exp_b_sweep_planned_runs": exp_b_sweep_planned_runs,
        "exp_b_sweep_completed_runs": exp_b_sweep_completed_runs,
        "exp_b_sweep_failed_runs": exp_b_sweep_failed_runs,
        "exp_b_sweep_excluded_warmups": exp_b_sweep_excluded_warmups,
        "exp_b_sweep_csv_rows": exp_b_sweep_csv_rows,
        "exp_c_planned_profiles": exp_c_planned_profiles,
        "exp_c_completed_profiles": exp_c_completed_profiles,
        "exp_c_failed_profiles": exp_c_failed_profiles,
        "exp_c_resource_profiles": len(exp_c_rows),
        "exp_c_planned_roundtrip_loops": exp_c_planned_loops,
        "exp_c_measured_roundtrip_loops": exp_c_completed_loops,
        "exp_c_failed_roundtrip_loops": exp_c_failed_loops,
        "exp_c_excluded_warmups": exp_c_excluded_warmups,
        "reconciliation": {**reconciliation, "all_reconciled": all_reconciled},
        "experiments": {
            "exp_a": {
                "planned_physical_runs": exp_a_planned_phys,
                "completed_physical_runs": exp_a_completed_phys,
                "failed_physical_runs": exp_a_failed_phys,
                "excluded_warmups": exp_a_excluded_warmups,
                "planned_modelled_network_evaluations": exp_a_planned_model,
                "modelled_network_evaluations": exp_a_raw_csv_rows,
                "generated_csv_rows": exp_a_raw_csv_rows,
                "planned_cells": exp_a_planned_cells,
                "completed_cells": exp_a_completed_cells,
                "partial_cells": exp_a_partial_cells,
                "zero_success_cells": exp_a_zero_success_cells,
                "generated_cell_csv_rows": exp_a_cell_summaries,
                "http_api_planned": exp_a_http_planned,
                "http_api_passed": exp_a_http_passed,
                "http_api_failed": exp_a_http_failed,
            },
            "exp_b": {
                "planned_physical_runs": exp_b_planned_phys,
                "completed_physical_runs": exp_b_completed_phys,
                "failed_physical_runs": exp_b_failed_phys,
                "excluded_warmups": exp_b_excluded_warmups,
                "planned_modelled_network_evaluations": exp_b_planned_model,
                "modelled_network_evaluations": exp_b_modelled_evals,
                "generated_csv_rows": exp_b_raw_csv_rows,
                "scaling_csv_rows": exp_b_scaling_csv_rows,
                "planned_cells": exp_b_planned_cells,
                "completed_cells": exp_b_scaling_cells,
                "partial_cells": exp_b_partial_cells,
                "zero_rep_cells": exp_b_zero_rep_cells,
            },
            "compression_sweep": {
                "planned_physical_runs": exp_b_sweep_planned_runs,
                "completed_physical_runs": exp_b_sweep_completed_runs,
                "failed_physical_runs": exp_b_sweep_failed_runs,
                "excluded_warmups": exp_b_sweep_excluded_warmups,
                "generated_csv_rows": exp_b_sweep_csv_rows,
                "planned_cells": exp_b_sweep_planned_cells,
                "completed_cells": exp_b_sweep_cells,
                "partial_cells": exp_b_sweep_partial_cells,
                "zero_rep_cells": exp_b_sweep_zero_rep_cells,
            },
            "exp_c": {
                "planned_profiles": exp_c_planned_profiles,
                "completed_profiles": exp_c_completed_profiles,
                "failed_profiles": exp_c_failed_profiles,
                "excluded_warmups": exp_c_excluded_warmups,
                "planned_measured_loops": exp_c_planned_loops,
                "completed_measured_loops": exp_c_completed_loops,
                "failed_measured_loops": exp_c_failed_loops,
                "generated_csv_rows": len(exp_c_rows),
            },
        },
        "errors_count": len(errors),
        "errors": errors,
    }


def _pkg_version(dist_name: str) -> str | None:
    """Return installed distribution version or None if unavailable."""
    try:
        return importlib.metadata.version(dist_name)
    except importlib.metadata.PackageNotFoundError:
        return None


def run_experiments():
    OUT_EXP.mkdir(parents=True, exist_ok=True)
    logger = setup_logger(OUT_EXP / "experiment_execution.log")

    t_global_start = time.time()
    logger.info("=== Starting Research Experiments (PDF Methodology) ===")

    # Record environment metadata
    env_info = {
        "timestamp_utc": datetime.datetime.now(datetime.UTC).isoformat(),
        "os": platform.platform(),
        "python_version": sys.version.split()[0],
        "cpu": platform.processor(),
        "cpu_cores": os.cpu_count(),
        "ram_total_gb": round(psutil.virtual_memory().total / (1024 ** 3), 2),
        "packages": {
            "fastapi": _pkg_version("fastapi"),
            "uvicorn": _pkg_version("uvicorn"),
            "starlette": _pkg_version("starlette"),
            "httpx": _pkg_version("httpx"),
            "msgpack": msgpack.__version__,
            "orjson": _pkg_version("orjson") if HAS_ORJSON else None,
            "zstd": "compression.zstd (stdlib)" if sys.version_info >= (3, 14) else (_pkg_version("zstandard") if HAS_ZSTD else None),
            "numpy": _pkg_version("numpy"),
            "scipy": _pkg_version("scipy"),
            "pandas": _pkg_version("pandas"),
            "matplotlib": _pkg_version("matplotlib"),
            "reportlab": _pkg_version("reportlab"),
            "pyyaml": _pkg_version("PyYAML"),
            "requests": _pkg_version("requests"),
            "tabulate": _pkg_version("tabulate"),
            "psutil": psutil.__version__,
        },
        "repetitions": REPETITIONS,
        "warmup_runs": WARMUP_RUNS,
        "formats": FORMATS,
        "network_profiles": {
            name: {
                "bandwidth_mbps": PROFILES[name].bandwidth_mbps,
                "latency_ms": PROFILES[name].latency_ms,
                "description": PROFILES[name].description,
            }
            for name in NETWORK_NAMES
        },
    }
    with open(OUT_EXP / "environment_parameters.json", "w", encoding="utf-8") as f:
        json.dump(env_info, f, indent=2)

    # Load all 100 datasets
    batch_files = sorted(BATCHES_DIR.glob("batch_*.json"))
    assert len(batch_files) == 100, f"Expected 100 datasets, found {len(batch_files)}"
    datasets = []
    for bf in batch_files:
        with open(bf, "r", encoding="utf-8") as f:
            content = json.load(f)
        datasets.append((content["batch_id"], content["records"]))

    serializers = {fmt: get_serializer(fmt) for fmt in FORMATS}
    client = TestClient(app)

    def write_csv(path: Path, rows: list):
        if not rows:
            return
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

    errors: list[str] = []
    exp_a_raw_rows: list[dict] = []
    exp_a_cell_rows: list[dict] = []
    api_verify_rows: list[dict] = []
    planned_phys = len(datasets) * len(FORMATS) * REPETITIONS
    planned_model = planned_phys * len(NETWORK_NAMES)
    planned_http = len(datasets) * len(FORMATS)
    exp_a_planned_cells = planned_http * len(NETWORK_NAMES)
    exp_a_completed_phys = 0
    exp_a_failed_phys = 0
    exp_a_excluded_warmups = 0
    exp_a_full_cells = 0
    exp_a_partial_cells = 0
    exp_a_zero_success_cells = 0
    exp_a_http_passed = 0
    exp_a_http_failed = 0

    exp_b_rows: list[dict] = []
    all_tiers_50_rows: list[dict] = []
    t7_50_rows: list[dict] = []
    exp_b_planned_phys = 0
    exp_b_completed_phys = 0
    exp_b_failed_phys = 0
    exp_b_excluded_warmups = 0
    exp_b_modelled_evals = 0
    exp_b_planned_cells = 0
    exp_b_full_cells = 0
    exp_b_partial_cells = 0
    exp_b_zero_rep_cells = 0

    sweep_stats: dict = {
        "planned_cells": len(SWEEP_TIERS_SPEC) * len(SWEEP_CODEC_LEVELS),
        "completed_cells": 0,
        "partial_cells": 0,
        "zero_rep_cells": 0,
        "planned_physical_runs": len(SWEEP_TIERS_SPEC) * len(SWEEP_CODEC_LEVELS) * SWEEP_REPS,
        "completed_physical_runs": 0,
        "failed_physical_runs": 0,
        "excluded_warmups": 0,
        "sweep_csv_rows": 0,
        "errors": [],
    }

    exp_c_rows: list[dict] = []
    exp_c_planned_profiles = 0
    exp_c_completed_profiles = 0
    exp_c_failed_profiles = 0
    exp_c_excluded_warmups = 0
    exp_c_planned_loops = 0
    exp_c_completed_loops = 0
    exp_c_failed_loops = 0

    try:
        # ─────────────────────────────────────────────────────────────────────
        # EXPERIMENT A: 100-Dataset Benchmark Matrix + HTTP /data API Verification
        # ─────────────────────────────────────────────────────────────────────
        logger.info(
            f"[Exp A] Running {len(datasets)} datasets x {len(FORMATS)} formats x {REPETITIONS} reps "
            f"({planned_phys} measured runs; {planned_model} modelled evaluations) + {planned_http} HTTP /data checks..."
        )
        try:
            for ds_idx, (ds_id, records) in enumerate(datasets, start=1):
                raw_json_bytes = len(json.dumps(records, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))

                for fmt in FORMATS:
                    ser = serializers[fmt]
                    cell_res = run_exp_a_dataset_format(
                        ds_id=ds_id,
                        records=records,
                        raw_json_bytes=raw_json_bytes,
                        fmt=fmt,
                        ser=ser,
                        repetitions=REPETITIONS,
                        warmups=WARMUP_RUNS,
                    )
                    exp_a_excluded_warmups += cell_res["excluded_warmups"]
                    exp_a_completed_phys += cell_res["completed_phys"]
                    exp_a_failed_phys += cell_res["failed_phys"]
                    exp_a_full_cells += cell_res["full_cells"]
                    exp_a_partial_cells += cell_res["partial_cells"]
                    exp_a_zero_success_cells += cell_res["zero_success_cells"]
                    exp_a_raw_rows.extend(cell_res["raw_rows"])
                    exp_a_cell_rows.extend(cell_res["cell_rows"])
                    errors.extend(cell_res["errors"])
                    last_wire_payload = cell_res["last_wire_payload"]

                    # Verify HTTP POST /data ingestion once per (dataset, format)
                    if last_wire_payload:
                        try:
                            t_http_0 = time.perf_counter_ns()
                            resp = client.post(
                                "/data",
                                headers={
                                    "X-Serializer-Format": fmt,
                                    "X-Run-Index": str(ds_idx),
                                    "Content-Type": "application/octet-stream",
                                },
                                content=last_wire_payload,
                            )
                            t_http_ms = (time.perf_counter_ns() - t_http_0) / 1_000_000.0
                            resp_json = resp.json()
                            api_verify_rows.append({
                                "dataset_id": ds_id,
                                "format": fmt,
                                "http_status": resp.status_code,
                                "server_status": resp_json.get("status"),
                                "payload_bytes": resp_json.get("payload_bytes"),
                                "server_t_decomp_ms": resp_json.get("t_decomp_ms"),
                                "server_t_deser_ms": resp_json.get("t_deser_ms"),
                                "http_roundtrip_ms": round(t_http_ms, 4),
                                "data_keys": resp_json.get("data_keys"),
                            })
                            if resp.status_code == 200 and resp_json.get("status") == "ok":
                                exp_a_http_passed += 1
                            else:
                                exp_a_http_failed += 1
                                errors.append(f"API /data error for {ds_id}/{fmt}: {resp.text}")
                        except Exception as e:  # noqa: BLE001
                            exp_a_http_failed += 1
                            errors.append(f"API /data exception for {ds_id}/{fmt}: {e}")
                    else:
                        exp_a_http_failed += 1
                        errors.append(f"API /data skipped for {ds_id}/{fmt}: no verified payload")

                if ds_idx % 25 == 0:
                    logger.info(f"  [Exp A] Processed {ds_idx}/100 datasets...")

            write_csv(OUT_EXP / "exp_a_100_datasets_all_runs.csv", exp_a_raw_rows)
            write_csv(OUT_EXP / "exp_a_100_datasets_cell_means.csv", exp_a_cell_rows)
            write_csv(OUT_EXP / "exp_a_http_api_verification.csv", api_verify_rows)
            logger.info(
                f"[Exp A] Complete: {exp_a_completed_phys}/{planned_phys} physical measured runs completed "
                f"({exp_a_failed_phys} failed, {exp_a_excluded_warmups} warmups excluded), "
                f"{len(exp_a_raw_rows)} modelled evaluation rows, "
                f"{exp_a_full_cells}/{exp_a_planned_cells} full cells "
                f"({exp_a_partial_cells} partial, {exp_a_zero_success_cells} zero-success), "
                f"{exp_a_http_passed}/{planned_http} HTTP API checks passed."
            )
        except Exception as exc:
            errors.append(f"Exp A stage error: {exc}")
            logger.exception("[Exp A] Stage failed")

        # ─────────────────────────────────────────────────────────────────────
        # EXPERIMENT B: Workload Size Scaling (5 to 2000 records)
        # ─────────────────────────────────────────────────────────────────────
        logger.info("[Exp B] Running Workload Size Scaling across 7 tiers (5 to 2,000 records)...")
        all_500_records = [rec for _, recs in datasets for rec in recs]
        scaling_tiers = [
            ("T1_5rec", all_500_records[:5]),
            ("T2_25rec", all_500_records[:25]),
            ("T3_50rec", all_500_records[:50]),
            ("T4_125rec", all_500_records[:125]),
            ("T5_250rec", all_500_records[:250]),
            ("T6_500rec", all_500_records[:500]),
            ("T7_2000rec", all_500_records * 4),
        ]

        proc = psutil.Process(os.getpid())
        try:
            proc.nice(psutil.HIGH_PRIORITY_CLASS)
        except (psutil.Error, OSError, AttributeError):
            pass
        try:
            proc.cpu_affinity([0])
        except (psutil.Error, OSError, AttributeError):
            pass

        EXP_B_WARMUP = 5
        EXP_B_REPS = 50
        exp_b_planned_phys = len(scaling_tiers) * len(FORMATS) * EXP_B_REPS
        exp_b_planned_cells = len(scaling_tiers) * len(FORMATS) * len(NETWORK_NAMES)
        rng_boot = np.random.default_rng(42)

        try:
            for tier_name, tier_records in scaling_tiers:
                raw_bytes = len(json.dumps(tier_records, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
                for fmt in FORMATS:
                    ser = serializers[fmt]
                    for _ in range(EXP_B_WARMUP):
                        _ = measure_format_once(fmt, tier_records, ser)
                        exp_b_excluded_warmups += 1

                    reps = []
                    for rep_idx in range(1, EXP_B_REPS + 1):
                        try:
                            _ = psutil.cpu_percent(interval=None)
                            m = measure_format_once(fmt, tier_records, ser)
                            m.pop("wire_payload")
                            bg_cpu = psutil.cpu_percent(interval=None)
                            if m["verified"]:
                                exp_b_completed_phys += 1
                                reps.append(m)
                                row_raw = {
                                    "tier": tier_name,
                                    "gc_mode": "gc_on",
                                    "format": fmt,
                                    "rep": rep_idx,
                                    "wire_bytes": m["wire_bytes"],
                                    "t_s_ms": round(m["t_s_ms"], 6),
                                    "t_c_ms": round(m["t_c_ms"], 6),
                                    "t_dc_ms": round(m["t_dc_ms"], 6),
                                    "t_d_ms": round(m["t_d_ms"], 6),
                                    "t_cpu_ms": round(m["t_s_ms"] + m["t_c_ms"] + m["t_dc_ms"] + m["t_d_ms"], 6),
                                    "bg_cpu_pct": round(bg_cpu, 2),
                                }
                                all_tiers_50_rows.append(row_raw)
                                if tier_name == "T7_2000rec":
                                    t7_50_rows.append(row_raw)
                            else:
                                exp_b_failed_phys += 1
                                errors.append(f"Exp B verification failed: {tier_name}, {fmt}, rep={rep_idx}")
                        except Exception as e:  # noqa: BLE001
                            exp_b_failed_phys += 1
                            errors.append(f"Exp B error in {tier_name}, {fmt}, rep={rep_idx}: {e}")

                    if len(reps) == EXP_B_REPS:
                        exp_b_full_cells += len(NETWORK_NAMES)
                    elif len(reps) > 0:
                        exp_b_partial_cells += len(NETWORK_NAMES)
                    else:
                        exp_b_zero_rep_cells += len(NETWORK_NAMES)

                    if not reps:
                        continue

                    wire_bytes = reps[0]["wire_bytes"]
                    cr = wire_bytes / raw_bytes
                    red_pct = ((raw_bytes - wire_bytes) / raw_bytes) * 100.0
                    med_ts = statistics.median(r["t_s_ms"] for r in reps)
                    med_tc = statistics.median(r["t_c_ms"] for r in reps)
                    med_tdc = statistics.median(r["t_dc_ms"] for r in reps)
                    med_td = statistics.median(r["t_d_ms"] for r in reps)
                    cpu_vals = np.array([r["t_s_ms"] + r["t_c_ms"] + r["t_dc_ms"] + r["t_d_ms"] for r in reps], dtype=float)
                    med_cpu = float(np.median(cpu_vals))
                    q1_c, q3_c = np.percentile(cpu_vals, [25, 75])
                    iqr_cpu = float(q3_c - q1_c)

                    for net_name in NETWORK_NAMES:
                        prof = PROFILES[net_name]
                        t_t_ms = prof.theoretical_transfer_time_sec(wire_bytes) * 1000.0
                        e2e_vals = np.array([c + t_t_ms for c in cpu_vals], dtype=float)
                        exp_b_modelled_evals += len(e2e_vals)
                        med_e2e = float(np.median(e2e_vals))
                        q1_e, q3_e = np.percentile(e2e_vals, [25, 75])
                        boot_meds = [np.median(rng_boot.choice(e2e_vals, size=len(e2e_vals), replace=True)) for _ in range(10000)]
                        ci_lo, ci_hi = np.percentile(boot_meds, [2.5, 97.5])
                        exp_b_rows.append({
                            "tier": tier_name,
                            "record_count": len(tier_records),
                            "format": fmt,
                            "network_profile": net_name,
                            "bandwidth_mbps": prof.bandwidth_mbps,
                            "network_latency_ms": prof.latency_ms,
                            "raw_bytes": raw_bytes,
                            "raw_kb": round(raw_bytes / 1024.0, 2),
                            "wire_bytes": wire_bytes,
                            "wire_kb": round(wire_bytes / 1024.0, 2),
                            "compression_ratio": round(cr, 6),
                            "reduction_pct": round(red_pct, 4),
                            "mean_t_s_ms": round(med_ts, 6),
                            "mean_t_c_ms": round(med_tc, 6),
                            "mean_t_ser_total_ms": round(med_ts + med_tc, 6),
                            "t_t_ms": round(t_t_ms, 6),
                            "mean_t_dc_ms": round(med_tdc, 6),
                            "mean_t_d_ms": round(med_td, 6),
                            "mean_t_deser_total_ms": round(med_tdc + med_td, 6),
                            "mean_t_e2e_ms": round(med_e2e, 6),
                            "std_t_e2e_ms": round(float(np.std(e2e_vals, ddof=1)), 6),
                            "iqr_t_e2e_ms": round(float(q3_e - q1_e), 6),
                            "ci95_lo_ms": round(float(ci_lo), 6),
                            "ci95_hi_ms": round(float(ci_hi), 6),
                            "median_t_cpu_ms": round(med_cpu, 6),
                            "iqr_t_cpu_ms": round(iqr_cpu, 6),
                            "throughput_kb_s": round((raw_bytes / 1024.0) / (med_e2e / 1000.0), 4),
                            "throughput_records_s": round(len(tier_records) / (med_e2e / 1000.0), 2),
                        })

            write_csv(OUT_EXP / "exp_b_workload_scaling.csv", exp_b_rows)
            write_csv(OUT_EXP / "exp_b_all_tiers_50reps.csv", all_tiers_50_rows)
            write_csv(OUT_EXP / "exp_b_t7_all_formats_50reps.csv", t7_50_rows)
            logger.info(
                f"[Exp B] Complete: {exp_b_completed_phys}/{exp_b_planned_phys} physical runs "
                f"({exp_b_failed_phys} failed, {exp_b_excluded_warmups} warmups excluded), "
                f"{len(exp_b_rows)}/{exp_b_planned_cells} scaling cells recorded."
            )
        except Exception as exc:
            errors.append(f"Exp B stage error: {exc}")
            logger.exception("[Exp B] Stage failed")

        # Authoritative 50-rep (+5 warmup) compression-level sweep (1,050 measured runs, 105 warmups)
        try:
            _sweep_rows, _gzip_sweep_rows = run_compression_sweep(
                out_dir=OUT_EXP,
                batches_dir=BATCHES_DIR,
                stats_out=sweep_stats,
            )
            errors.extend(sweep_stats.get("errors", []))
            logger.info(
                f"[Exp B-Sweep] Complete: {sweep_stats['completed_cells']}/{sweep_stats['planned_cells']} sweep cells "
                f"({sweep_stats['completed_physical_runs']}/{sweep_stats['planned_physical_runs']} measured runs, "
                f"{sweep_stats['excluded_warmups']} warmups)."
            )
        except Exception as exc:
            errors.extend(sweep_stats.get("errors", []))
            errors.append(f"Compression sweep stage error: {exc}")
            logger.exception("[Exp B-Sweep] Stage failed")

        # ─────────────────────────────────────────────────────────────────────
        # EXPERIMENT C: CPU & Memory Resource Profiling (RQ6)
        # ─────────────────────────────────────────────────────────────────────
        logger.info("[Exp C] Running CPU Time & Peak Heap Memory Profiling across Small/Medium/Large tiers...")
        resource_tiers = [
            ("Small (5 records)", all_500_records[:5], 200),
            ("Medium (125 records)", all_500_records[:125], 50),
            ("Large (500 records)", all_500_records[:500], 30),
        ]
        EXP_C_WARMUPS = 3
        exp_c_planned_profiles = len(resource_tiers) * len(FORMATS)
        exp_c_planned_loops = sum(loops for _, _, loops in resource_tiers) * len(FORMATS)

        try:
            for tier_label, tier_data, cpu_loops in resource_tiers:
                for fmt in FORMATS:
                    res = run_exp_c_profile(
                        tier_label=tier_label,
                        tier_data=tier_data,
                        cpu_loops=cpu_loops,
                        fmt=fmt,
                        ser=serializers[fmt],
                        proc=proc,
                        warmups=EXP_C_WARMUPS,
                    )
                    exp_c_excluded_warmups += res["excluded_warmups"]
                    exp_c_completed_loops += res["completed_loops"]
                    exp_c_failed_loops += res["failed_loops"]
                    if res["profile_completed"] and res["row"] is not None:
                        exp_c_rows.append(res["row"])
                        exp_c_completed_profiles += 1
                    else:
                        exp_c_failed_profiles += 1
                        if res["error"]:
                            errors.append(res["error"])

            write_csv(OUT_EXP / "exp_c_resource_profiling.csv", exp_c_rows)
            logger.info(f"[Exp C] Complete: {exp_c_completed_profiles}/{exp_c_planned_profiles} resource profiles recorded.")
        except Exception as exc:
            errors.append(f"Exp C stage error: {exc}")
            logger.exception("[Exp C] Stage failed")
    finally:
        elapsed_total = time.time() - t_global_start
        exec_summary = build_execution_summary(
            elapsed_total=elapsed_total,
            datasets_processed=len(datasets),
            exp_a_planned_phys=planned_phys,
            exp_a_completed_phys=exp_a_completed_phys,
            exp_a_failed_phys=exp_a_failed_phys,
            exp_a_excluded_warmups=exp_a_excluded_warmups,
            exp_a_raw_csv_rows=len(exp_a_raw_rows),
            exp_a_cell_summaries=len(exp_a_cell_rows),
            exp_a_planned_cells=exp_a_planned_cells,
            exp_a_completed_cells=exp_a_full_cells,
            exp_a_partial_cells=exp_a_partial_cells,
            exp_a_zero_success_cells=exp_a_zero_success_cells,
            exp_a_http_planned=planned_http,
            exp_a_http_passed=exp_a_http_passed,
            exp_a_http_failed=exp_a_http_failed,
            exp_b_planned_phys=exp_b_planned_phys,
            exp_b_completed_phys=exp_b_completed_phys,
            exp_b_failed_phys=exp_b_failed_phys,
            exp_b_excluded_warmups=exp_b_excluded_warmups,
            exp_b_modelled_evals=exp_b_modelled_evals,
            exp_b_raw_csv_rows=len(all_tiers_50_rows),
            exp_b_planned_cells=exp_b_planned_cells,
            exp_b_scaling_cells=exp_b_full_cells,
            exp_b_partial_cells=exp_b_partial_cells,
            exp_b_zero_rep_cells=exp_b_zero_rep_cells,
            exp_b_scaling_csv_rows=len(exp_b_rows),
            exp_b_sweep_planned_runs=sweep_stats["planned_physical_runs"],
            exp_b_sweep_completed_runs=sweep_stats["completed_physical_runs"],
            exp_b_sweep_failed_runs=sweep_stats["failed_physical_runs"],
            exp_b_sweep_excluded_warmups=sweep_stats["excluded_warmups"],
            exp_b_sweep_planned_cells=sweep_stats["planned_cells"],
            exp_b_sweep_cells=sweep_stats["completed_cells"],
            exp_b_sweep_partial_cells=sweep_stats["partial_cells"],
            exp_b_sweep_zero_rep_cells=sweep_stats["zero_rep_cells"],
            exp_b_sweep_csv_rows=sweep_stats["sweep_csv_rows"],
            exp_c_planned_profiles=exp_c_planned_profiles,
            exp_c_completed_profiles=exp_c_completed_profiles,
            exp_c_failed_profiles=exp_c_failed_profiles,
            exp_c_planned_loops=exp_c_planned_loops,
            exp_c_completed_loops=exp_c_completed_loops,
            exp_c_failed_loops=exp_c_failed_loops,
            exp_c_excluded_warmups=exp_c_excluded_warmups,
            exp_c_rows=exp_c_rows,
            errors=errors,
        )
        with open(OUT_EXP / "execution_summary.json", "w", encoding="utf-8") as f:
            json.dump(exec_summary, f, indent=2)

        logger.info(f"=== All Experiments Complete in {elapsed_total:.2f}s | Status: {exec_summary['status']} | Errors: {len(errors)} ===")


if __name__ == "__main__":
    run_experiments()
