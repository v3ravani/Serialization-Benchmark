"""
Comprehensive Dataset Analysis for all 100 datasets in dataset-research/batches/.
Computes structural, size, data quality, and entropy/redundancy metrics for each dataset.
"""

import csv
import json
import math
from collections import Counter
from pathlib import Path
import statistics
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = PROJECT_ROOT.parent
BATCHES_DIR = PROJECT_ROOT / "dataset-research" / "batches"
OUT_ANALYSIS = REPO_ROOT / "research-paper" / "research_experiment_outputs" / "dataset_analysis"
OUT_TABLES = REPO_ROOT / "research-paper" / "research_paper" / "tables"
OUT_TABLES_MIRROR = REPO_ROOT / "research-paper" / "research_experiment_outputs" / "tables"

EXPECTED_FIELDS = [
    "id", "name", "phone_number", "email", "address",
    "company", "department", "role", "salary_usd",
    "is_active", "created_at", "tags", "notes", "metrics_payload"
]


def shannon_entropy(data_bytes: bytes) -> float:
    """Compute Shannon entropy in bits per byte (0-8)."""
    if not data_bytes:
        return 0.0
    counts = Counter(data_bytes)
    total = len(data_bytes)
    entropy = 0.0
    for c in counts.values():
        p = c / total
        entropy -= p * math.log2(p)
    return entropy


def max_nesting_depth(obj, current_depth=0) -> int:
    """Compute maximum nesting depth of a JSON-serializable object."""
    if isinstance(obj, dict):
        if not obj:
            return current_depth + 1
        return max(max_nesting_depth(v, current_depth + 1) for v in obj.values())
    elif isinstance(obj, list):
        if not obj:
            return current_depth + 1
        return max(max_nesting_depth(item, current_depth + 1) for item in obj)
    return current_depth


def count_leaf_fields(obj) -> int:
    """Count total scalar leaf values in a record."""
    if isinstance(obj, dict):
        return sum(count_leaf_fields(v) for v in obj.values())
    elif isinstance(obj, list):
        return sum(count_leaf_fields(item) for item in obj)
    return 1


def count_types(obj, counts=None) -> dict:
    if counts is None:
        counts = {"str": 0, "int": 0, "float": 0, "bool": 0, "null": 0, "dict": 0, "list": 0}
    if isinstance(obj, dict):
        counts["dict"] += 1
        for v in obj.values():
            count_types(v, counts)
    elif isinstance(obj, list):
        counts["list"] += 1
        for item in obj:
            count_types(item, counts)
    elif isinstance(obj, bool):
        counts["bool"] += 1
    elif isinstance(obj, int):
        counts["int"] += 1
    elif isinstance(obj, float):
        counts["float"] += 1
    elif obj is None:
        counts["null"] += 1
    elif isinstance(obj, str):
        counts["str"] += 1
    return counts


def analyze_all_datasets():
    OUT_ANALYSIS.mkdir(parents=True, exist_ok=True)
    OUT_TABLES.mkdir(parents=True, exist_ok=True)
    OUT_TABLES_MIRROR.mkdir(parents=True, exist_ok=True)

    batch_files = sorted(BATCHES_DIR.glob("batch_*.json"))
    print(f"[*] Found {len(batch_files)} dataset files in {BATCHES_DIR}")

    rows = []
    all_ids = set()
    duplicate_ids = 0
    schema_errors = 0
    null_count_total = 0

    for bf in batch_files:
        with open(bf, "r", encoding="utf-8") as f:
            content = json.load(f)

        batch_id = content.get("batch_id", bf.stem)
        records = content.get("records", [])
        num_records = len(records)

        # Compact JSON bytes (canonical input representation)
        raw_bytes = json.dumps(records, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        raw_size_bytes = len(raw_bytes)
        avg_record_bytes = raw_size_bytes / num_records if num_records else 0.0

        # Quality checks
        missing_fields_count = 0
        for rec in records:
            rid = rec.get("id")
            if rid in all_ids:
                duplicate_ids += 1
            else:
                all_ids.add(rid)
            for ef in EXPECTED_FIELDS:
                if ef not in rec:
                    missing_fields_count += 1
                    schema_errors += 1

        depth = max_nesting_depth(records)
        type_counts = count_types(records)
        null_count_total += type_counts["null"]
        leaf_count = count_leaf_fields(records)
        entropy_bpb = shannon_entropy(raw_bytes)
        notes_total_chars = sum(len(r.get("notes", "")) for r in records)
        readings_total = sum(len(r.get("metrics_payload", {}).get("sample_readings", [])) for r in records)

        # Categorize dataset size tertiles later, store raw metrics
        rows.append({
            "dataset_id": batch_id,
            "filename": bf.name,
            "records": num_records,
            "raw_size_bytes": raw_size_bytes,
            "raw_size_kb": round(raw_size_bytes / 1024.0, 4),
            "avg_record_bytes": round(avg_record_bytes, 2),
            "top_level_fields": len(EXPECTED_FIELDS),
            "total_leaf_values": leaf_count,
            "max_nesting_depth": depth,
            "str_fields": type_counts["str"],
            "numeric_fields": type_counts["int"] + type_counts["float"],
            "bool_fields": type_counts["bool"],
            "null_fields": type_counts["null"],
            "notes_chars": notes_total_chars,
            "sample_readings_count": readings_total,
            "shannon_entropy_bpb": round(entropy_bpb, 4),
            "schema_missing_fields": missing_fields_count,
            "data_quality_status": "PASS" if missing_fields_count == 0 and num_records == 5 else "FAIL",
        })

    # Assign size categories based on tertiles (Small / Medium / Large within the 100 batches)
    sizes = sorted(r["raw_size_bytes"] for r in rows)
    p33 = sizes[len(sizes) // 3]
    p66 = sizes[(2 * len(sizes)) // 3]
    for r in rows:
        if r["raw_size_bytes"] <= p33:
            r["size_tier"] = "Small"
        elif r["raw_size_bytes"] <= p66:
            r["size_tier"] = "Medium"
        else:
            r["size_tier"] = "Large"

    # Write per-dataset CSV
    csv_path = OUT_ANALYSIS / "all_100_datasets_profile.csv"
    fieldnames = list(rows[0].keys())
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    # Compute overall summary stats
    raw_sizes = [r["raw_size_bytes"] for r in rows]
    entropies = [r["shannon_entropy_bpb"] for r in rows]
    leaf_counts = [r["total_leaf_values"] for r in rows]

    summary = {
        "total_datasets": len(rows),
        "total_records": sum(r["records"] for r in rows),
        "unique_record_ids": len(all_ids),
        "duplicate_record_ids": duplicate_ids,
        "schema_errors": schema_errors,
        "null_values_found": null_count_total,
        "all_datasets_passed_quality": (schema_errors == 0 and duplicate_ids == 0 and len(rows) == 100),
        "raw_size_bytes_stats": {
            "total_bytes": sum(raw_sizes),
            "total_kb": round(sum(raw_sizes) / 1024.0, 2),
            "mean": round(statistics.mean(raw_sizes), 2),
            "median": round(statistics.median(raw_sizes), 2),
            "std": round(statistics.stdev(raw_sizes), 2),
            "min": min(raw_sizes),
            "max": max(raw_sizes),
            "tertile_p33": p33,
            "tertile_p66": p66,
        },
        "avg_record_size_bytes": round(statistics.mean(r["avg_record_bytes"] for r in rows), 2),
        "shannon_entropy_bpb_stats": {
            "mean": round(statistics.mean(entropies), 4),
            "median": round(statistics.median(entropies), 4),
            "std": round(statistics.stdev(entropies), 4),
            "min": min(entropies),
            "max": max(entropies),
        },
        "leaf_values_per_dataset_stats": {
            "mean": round(statistics.mean(leaf_counts), 2),
            "min": min(leaf_counts),
            "max": max(leaf_counts),
        },
        "tier_counts": {
            "Small": sum(1 for r in rows if r["size_tier"] == "Small"),
            "Medium": sum(1 for r in rows if r["size_tier"] == "Medium"),
            "Large": sum(1 for r in rows if r["size_tier"] == "Large"),
        },
    }

    summary_path = OUT_ANALYSIS / "dataset_summary_statistics.json"
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    # Create Table 1: Dataset Characteristics by Size Tier (matching PDF Section 11.3 & 21.1)
    tier_rows = []
    for tier in ["Small", "Medium", "Large", "All (100 Datasets)"]:
        subset = rows if tier.startswith("All") else [r for r in rows if r["size_tier"] == tier]
        tier_rows.append({
            "Dataset_Category": tier,
            "Num_Datasets": len(subset),
            "Total_Records": sum(r["records"] for r in subset),
            "Structure": "Nested JSON (depth=4)",
            "Mean_Size_Bytes": round(statistics.mean(r["raw_size_bytes"] for r in subset), 2),
            "Min_Size_Bytes": min(r["raw_size_bytes"] for r in subset),
            "Max_Size_Bytes": max(r["raw_size_bytes"] for r in subset),
            "Avg_Record_Size_Bytes": round(statistics.mean(r["avg_record_bytes"] for r in subset), 2),
            "Mean_Entropy_bpb": round(statistics.mean(r["shannon_entropy_bpb"] for r in subset), 4),
        })

    for dest in (OUT_TABLES, OUT_TABLES_MIRROR):
        t1_csv = dest / "table_01_dataset_characteristics.csv"
        with open(t1_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(tier_rows[0].keys()))
            writer.writeheader()
            writer.writerows(tier_rows)

        t1_md = dest / "table_01_dataset_characteristics.md"
        with open(t1_md, "w", encoding="utf-8") as f:
            f.write("# Table 1: Dataset Characteristics Across All 100 Datasets\n\n")
            headers = list(tier_rows[0].keys())
            f.write("| " + " | ".join(headers) + " |\n")
            f.write("| " + " | ".join(["---"] * len(headers)) + " |\n")
            for tr in tier_rows:
                f.write("| " + " | ".join(str(tr[h]) for h in headers) + " |\n")

    print(f"[+] Dataset analysis complete. Quality pass: {summary['all_datasets_passed_quality']}")
    print(f"[+] Total records: {summary['total_records']} | Total size: {summary['raw_size_bytes_stats']['total_kb']} KB")
    print(f"[+] Size range: {summary['raw_size_bytes_stats']['min']} B - {summary['raw_size_bytes_stats']['max']} B (Mean: {summary['raw_size_bytes_stats']['mean']} B)")
    print(f"[+] Entropy range: {summary['shannon_entropy_bpb_stats']['min']} - {summary['shannon_entropy_bpb_stats']['max']} bits/byte")


if __name__ == "__main__":
    analyze_all_datasets()
