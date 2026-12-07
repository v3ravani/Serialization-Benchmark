"""
memory_profile.py — Memory footprint and heap allocation profiler using tracemalloc and psutil.

Measures:
  - Python heap peak allocation and allocation counts via tracemalloc.
  - OS-level resident set size (RSS) via psutil.
  - Per-phase memory delta (serialization vs deserialization).
"""

from __future__ import annotations

import gc
import os
from pathlib import Path
import sys
import tracemalloc
from typing import Any, Dict, List, Optional

import psutil

from src.serialization import get_serializer


def profile_format_memory(format_name: str, data: Any, warmup_runs: int = 1, measured_runs: int = 3) -> Dict[str, Any]:
    """
    Profile heap allocations and RSS memory for a specific serialization format.

    :param format_name: 'json', 'json_gzip', or 'messagepack'.
    :param data: Python data structure to serialize and deserialize.
    :param warmup_runs: Warmup runs before measurement.
    :param measured_runs: Number of runs to average allocations over.
    :return: Dictionary containing memory metrics.
    """
    serializer = get_serializer(format_name)
    process = psutil.Process(os.getpid())

    # Warmup
    for _ in range(warmup_runs):
        p = serializer.serialize(data)
        _ = serializer.deserialize(p)

    # Force garbage collection for clean baseline
    gc.collect()
    rss_before_bytes = process.memory_info().rss

    # Profile Serialization Heap (per-iteration peak without retaining all runs in a list)
    ser_peaks: List[int] = []
    payload = b""
    for _ in range(measured_runs):
        gc.collect()
        tracemalloc.start()
        payload = serializer.serialize(data)
        _, peak_b = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        ser_peaks.append(peak_b)

    payload_size_bytes = len(payload)
    gc.collect()

    # Profile Deserialization Heap (per-iteration peak)
    deser_peaks: List[int] = []
    for _ in range(measured_runs):
        gc.collect()
        tracemalloc.start()
        reconstructed = serializer.deserialize(payload)
        _, peak_b = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        deser_peaks.append(peak_b)
        del reconstructed

    gc.collect()
    rss_after_bytes = process.memory_info().rss

    # Average per-iteration peak heap in KB
    ser_peak_kb = round((sum(ser_peaks) / len(ser_peaks)) / 1024.0, 2) if ser_peaks else 0.0
    deser_peak_kb = round((sum(deser_peaks) / len(deser_peaks)) / 1024.0, 2) if deser_peaks else 0.0
    total_peak_kb = round(max(ser_peak_kb, deser_peak_kb), 2)
    rss_mb = round(rss_after_bytes / (1024.0 * 1024.0), 2)

    return {
        "format": format_name,
        "payload_size_bytes": payload_size_bytes,
        "ser_peak_heap_kb": ser_peak_kb,
        "deser_peak_heap_kb": deser_peak_kb,
        "total_peak_heap_kb": total_peak_kb,
        "process_rss_mb": rss_mb,
        "rss_delta_kb": round((rss_after_bytes - rss_before_bytes) / 1024.0, 2),
    }


def compare_formats_memory(data: Any) -> Dict[str, Any]:
    """
    Profile and compare memory footprints across JSON, JSON+GZIP, and MessagePack.

    :param data: Python data structure to benchmark.
    :return: Comparison dictionary with metrics per format and relative efficiencies.
    """
    formats = ["json", "json_gzip", "messagepack"]
    results = {}
    for fmt in formats:
        results[fmt] = profile_format_memory(fmt, data)

    json_heap = results["json"]["total_peak_heap_kb"] or 1.0
    mp_heap = results["messagepack"]["total_peak_heap_kb"]
    gzip_heap = results["json_gzip"]["total_peak_heap_kb"]

    mp_heap_savings_pct = round(((json_heap - mp_heap) / json_heap) * 100.0, 1)
    gzip_overhead_pct = round(((gzip_heap - json_heap) / json_heap) * 100.0, 1)

    return {
        "formats": results,
        "analysis": {
            "messagepack_heap_savings_pct": mp_heap_savings_pct,
            "gzip_heap_overhead_pct": gzip_overhead_pct,
            "recommendation": (
                "MessagePack achieves the lowest heap allocation footprint due to direct binary decoding without intermediate string tokenization."
                if mp_heap < json_heap else
                "JSON and MessagePack exhibit comparable heap footprints on this dataset."
            )
        }
    }


def generate_memory_csv_text(comparison: Optional[Dict[str, Any]] = None) -> str:
    """Generate RFC 4180 CSV representation of memory profiling results."""
    import csv
    import io

    if not comparison or "formats" not in comparison:
        from src.data.generator import generate
        sample_data = generate("nested", 150.0, "medium", 42)
        comparison = compare_formats_memory(sample_data)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Format",
        "Payload_Size_Bytes",
        "Serialization_Peak_Heap_KB",
        "Deserialization_Peak_Heap_KB",
        "Total_Peak_Heap_KB",
        "Process_RSS_MB",
        "RSS_Delta_KB",
        "Recommendation"
    ])

    formats_data = comparison.get("formats", {})
    rec_text = comparison.get("analysis", {}).get("recommendation", "Direct memory profiling via tracemalloc & psutil")

    labels = {
        "json": "JSON (Baseline)",
        "json_gzip": "JSON + GZIP",
        "messagepack": "MessagePack (Binary)",
    }

    for fmt_key in ["json", "json_gzip", "messagepack"]:
        f = formats_data.get(fmt_key, {})
        writer.writerow([
            labels.get(fmt_key, fmt_key),
            f.get("payload_size_bytes", 0),
            f.get("ser_peak_heap_kb", 0.0),
            f.get("deser_peak_heap_kb", 0.0),
            f.get("total_peak_heap_kb", 0.0),
            f.get("process_rss_mb", 0.0),
            f.get("rss_delta_kb", 0.0),
            rec_text,
        ])

    return output.getvalue()


def export_memory_table_csv(comparison: Optional[Dict[str, Any]] = None, output_path: Optional[os.PathLike] = None) -> Path:
    """Save memory profile metrics as table8_memory_footprint.csv."""
    from pathlib import Path
    code_root = Path(__file__).resolve().parent.parent.parent
    target_path = Path(output_path) if output_path else code_root / "results" / "tables" / "table8_memory_footprint.csv"
    target_path.parent.mkdir(parents=True, exist_ok=True)
    content = generate_memory_csv_text(comparison)
    target_path.write_text(content, encoding="utf-8")
    return target_path
