"""
Research Batch Testing Module.

Provides isolated batch execution and benchmarking for research datasets.
Processes 5 dataset records at a time across serialization formats and network profiles,
capturing granular metrics and persisting structured results to the research-results directory.
"""

import datetime
import gzip
import json
import logging
import os
from pathlib import Path
import time
from typing import Any, Dict, List, Optional, Union

from src.serialization import get_serializer
from src.network.profiles import get_profile, PROFILES

logger = logging.getLogger(__name__)

# Canonical paths relative to project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
RESEARCH_RESULTS_DIR = PROJECT_ROOT / "research-results"
DATASET_RESEARCH_DIR = PROJECT_ROOT / "dataset-research"


def execute_research_batch(
    records: List[Dict[str, Any]],
    format_name: str = "json",
    network_profile: str = "MODERATE",
    batch_id: Optional[str] = None,
    dataset_name: Optional[str] = "dataset-research",
    result_id: Optional[str] = None,
    save_result: bool = True,
    output_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Execute a research benchmark run on a batch of exactly 5 records.

    :param records: List of exactly 5 dictionary records.
    :param format_name: Registered serialization format (e.g., 'json', 'json_gzip', 'json_orjson', 'json_zstd', 'messagepack', or 'messagepack_gzip').
    :param network_profile: Simulated network profile ('FAST', 'MODERATE', 'SLOW', 'VERY_SLOW').
    :param batch_id: Optional identifier for the batch (e.g. 'batch_001').
    :param dataset_name: Dataset name or relative file path for provenance.
    :param result_id: Unique result identifier (e.g. 'result_001').
    :param save_result: Whether to persist the result JSON to disk.
    :param output_dir: Destination directory for research results (defaults to research-results).
    :return: Structured result dictionary with metadata, metrics, and raw inputs.
    """
    if not isinstance(records, list):
        raise ValueError(f"Batch records must be a list, got {type(records).__name__}")
    if len(records) != 5:
        raise ValueError(f"Batch must contain exactly 5 records, got {len(records)}")

    fmt = format_name.strip().lower()
    net = network_profile.strip().upper()

    serializer = get_serializer(fmt)
    profile = get_profile(net)

    # 1. Measure raw uncompressed JSON size
    raw_json_bytes = json.dumps(records, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    raw_size_bytes = len(raw_json_bytes)

    # 2. Benchmark Serialization (T_ser)
    t0 = time.perf_counter_ns()
    wire_payload: bytes = serializer.serialize(records)
    t_ser_ns = time.perf_counter_ns() - t0
    t_ser_ms = t_ser_ns / 1_000_000.0
    wire_size_bytes = len(wire_payload)

    # 3. Benchmark Ingestion / Deserialization (T_decomp, T_deser)
    t_decomp_ms = 0.0
    t_deser_ms = 0.0

    if fmt == "json_gzip":
        t0 = time.perf_counter_ns()
        decompressed_bytes = gzip.decompress(wire_payload)
        t_decomp_ms = (time.perf_counter_ns() - t0) / 1_000_000.0

        t0 = time.perf_counter_ns()
        deserialized_data = json.loads(decompressed_bytes.decode("utf-8"))
        t_deser_ms = (time.perf_counter_ns() - t0) / 1_000_000.0
    else:
        t0 = time.perf_counter_ns()
        deserialized_data = serializer.deserialize(wire_payload)
        t_deser_ms = (time.perf_counter_ns() - t0) / 1_000_000.0

    # Integrity verification
    verification_ok = isinstance(deserialized_data, list) and len(deserialized_data) == 5

    # 4. Simulated Network Latency (T_net)
    t_net_sec = profile.theoretical_transfer_time_sec(wire_size_bytes)
    t_net_ms = t_net_sec * 1000.0

    # 5. Composite Metrics
    compression_ratio = round(wire_size_bytes / raw_size_bytes, 4) if raw_size_bytes > 0 else 1.0
    compression_factor = round(raw_size_bytes / wire_size_bytes, 4) if wire_size_bytes > 0 else 1.0
    space_savings_pct = round((1.0 - (wire_size_bytes / raw_size_bytes)) * 100.0, 2) if raw_size_bytes > 0 else 0.0
    t_total_latency_ms = round(t_ser_ms + t_decomp_ms + t_deser_ms + t_net_ms, 4)

    throughput_records_sec = (
        round(5.0 / (t_total_latency_ms / 1000.0), 2) if t_total_latency_ms > 0 else 0.0
    )
    throughput_kb_sec = (
        round((raw_size_bytes / 1024.0) / (t_total_latency_ms / 1000.0), 2)
        if t_total_latency_ms > 0
        else 0.0
    )

    # 6. Assign unique result identifier if not supplied
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    if not result_id:
        timestamp_slug = now_utc.strftime("%Y%m%d_%H%M%S_%f")[:19]
        result_id = f"result_{batch_id or 'batch'}_{timestamp_slug}"

    record_ids = [r.get("id", f"idx_{i}") for i, r in enumerate(records)]
    record_names = [r.get("name", "Unknown") for r in records]

    result_data = {
        "result_id": result_id,
        "batch_id": batch_id or "unassigned",
        "dataset": dataset_name,
        "api_used": "POST /api/research/benchmark-batch",
        "timestamp": now_utc.isoformat(),
        "status": "success" if verification_ok else "validation_error",
        "test_conditions": {
            "format": fmt,
            "network_profile": profile.name,
            "bandwidth_mbps": profile.bandwidth_mbps,
            "network_latency_ms": profile.latency_ms,
            "record_count": len(records),
        },
        "metrics": {
            "input_raw_size_bytes": raw_size_bytes,
            "output_wire_size_bytes": wire_size_bytes,
            "compression_ratio": compression_ratio,
            "compression_factor": compression_factor,
            "space_savings_pct": space_savings_pct,
            "t_serialization_ms": round(t_ser_ms, 5),
            "t_decompression_ms": round(t_decomp_ms, 5),
            "t_deserialization_ms": round(t_deser_ms, 5),
            "t_simulated_network_ms": round(t_net_ms, 5),
            "t_total_latency_ms": t_total_latency_ms,
            "throughput_records_per_sec": throughput_records_sec,
            "throughput_kb_per_sec": throughput_kb_sec,
        },
        "data_summary": {
            "records_count": len(records),
            "record_ids": record_ids,
            "record_names": record_names,
        },
        "raw_records": records,
    }

    # 7. Persistence
    if save_result:
        clean_id = str(result_id).strip().removesuffix(".json")
        if (
            not clean_id
            or clean_id in (".", "..")
            or "/" in clean_id
            or "\\" in clean_id
            or ".." in clean_id
            or "\x00" in clean_id
        ):
            raise ValueError("Invalid result_id")
        target_dir = output_dir or RESEARCH_RESULTS_DIR
        target_dir.mkdir(parents=True, exist_ok=True)
        file_path = target_dir / f"{clean_id}.json"
        if not file_path.resolve().is_relative_to(target_dir.resolve()):
            raise ValueError("Invalid result_id path")
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(result_data, f, indent=2)
        result_data["saved_to_path"] = str(file_path)

    return result_data
