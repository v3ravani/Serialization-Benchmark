"""
Reproducible Benchmark Experiment Runner for Research Results.

Iterates through 100 batches in 'dataset-research/batches/', sends each 5-record batch
to the research endpoint 'POST /api/research/benchmark-batch', varies serialization formats
(json, json_gzip, messagepack) and network profiles (FAST, MODERATE, SLOW, VERY_SLOW),
and saves all 100 structured result files in 'research-results/' alongside a master manifest.

Usage:
    python scripts/generate_research_results.py
"""

import json
import os
from pathlib import Path
import sys
import time

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi.testclient import TestClient
from src.api.server import app

client = TestClient(app)

FORMATS = ["json", "json_gzip", "messagepack"]
NETWORKS = ["FAST", "MODERATE", "SLOW", "VERY_SLOW"]

DATASET_BATCHES_DIR = PROJECT_ROOT / "dataset-research" / "batches"
RESULTS_DIR = PROJECT_ROOT / "research-results"


def run_100_research_benchmarks():
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    print(f"[*] Starting generation of 100 research results...")
    print(f"[*] Reading batches from: {DATASET_BATCHES_DIR}")
    print(f"[*] Saving results to:    {RESULTS_DIR}")

    batch_files = sorted(DATASET_BATCHES_DIR.glob("batch_*.json"))
    if len(batch_files) < 100:
        raise RuntimeError(f"Expected at least 100 batch files in {DATASET_BATCHES_DIR}, found {len(batch_files)}")

    manifest_entries = []
    start_time = time.time()

    for idx in range(1, 101):
        batch_file = DATASET_BATCHES_DIR / f"batch_{idx:03d}.json"
        with open(batch_file, "r", encoding="utf-8") as f:
            batch_content = json.load(f)

        records = batch_content["records"]
        batch_id = batch_content["batch_id"]
        result_id = f"result_{idx:03d}"

        # Systematic variation across formats and network profiles
        # Distributes formats: ~34 json, ~33 json_gzip, ~33 messagepack
        fmt = FORMATS[(idx - 1) % len(FORMATS)]
        net = NETWORKS[(idx - 1) % len(NETWORKS)]

        payload = {
            "batch_id": batch_id,
            "dataset_name": f"dataset-research/batches/{batch_file.name}",
            "format": fmt,
            "network_profile": net,
            "result_id": result_id,
            "save_result": True,
            "records": records,
        }

        # Dispatch via the research batch API
        response = client.post("/api/research/benchmark-batch", json=payload)
        if response.status_code != 200:
            raise RuntimeError(f"Batch {idx} failed with {response.status_code}: {response.text}")

        res = response.json()["result"]
        metrics = res["metrics"]

        manifest_entries.append({
            "result_id": result_id,
            "batch_id": batch_id,
            "format": fmt,
            "network_profile": net,
            "raw_size_bytes": metrics["input_raw_size_bytes"],
            "wire_size_bytes": metrics["output_wire_size_bytes"],
            "compression_ratio": metrics["compression_ratio"],
            "space_savings_pct": metrics["space_savings_pct"],
            "t_ser_ms": metrics["t_serialization_ms"],
            "t_decomp_ms": metrics["t_decompression_ms"],
            "t_deser_ms": metrics["t_deserialization_ms"],
            "t_net_ms": metrics["t_simulated_network_ms"],
            "t_total_latency_ms": metrics["t_total_latency_ms"],
            "throughput_rec_sec": metrics["throughput_records_per_sec"],
            "file": f"{result_id}.json",
            "timestamp": res["timestamp"],
        })

        if idx % 10 == 0 or idx == 100:
            print(f"  [+] Completed {idx}/100 results (Current: {result_id} | {fmt} | {net} | wire={metrics['output_wire_size_bytes']}B | lat={metrics['t_total_latency_ms']}ms)")

    elapsed = time.time() - start_time

    # Generate master manifest
    manifest = {
        "manifest_name": "Serialization Research Benchmark Results Manifest",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "total_results": len(manifest_entries),
        "total_batches_tested": len(manifest_entries),
        "records_per_batch": 5,
        "total_records_benchmarked": len(manifest_entries) * 5,
        "format_distribution": {
            fmt: sum(1 for e in manifest_entries if e["format"] == fmt)
            for fmt in FORMATS
        },
        "network_profile_distribution": {
            net: sum(1 for e in manifest_entries if e["network_profile"] == net)
            for net in NETWORKS
        },
        "elapsed_seconds": round(elapsed, 3),
        "results": manifest_entries,
    }

    manifest_file = RESULTS_DIR / "manifest.json"
    with open(manifest_file, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print(f"\n[✓] Successfully generated all 100 research results in {elapsed:.2f}s!")
    print(f"[✓] Manifest created at: {manifest_file}")


if __name__ == "__main__":
    run_100_research_benchmarks()
