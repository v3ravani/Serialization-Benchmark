"""
Phase 1C: Per-field-type size breakdown (raw and GZIP level 6) for JSON vs MessagePack
on the 500-record dataset (T6) to explain why MessagePack+GZIP is larger than GZIP-JSON.
"""

import csv
import gzip
import json
from pathlib import Path

import msgpack

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = PROJECT_ROOT.parent
BATCHES_DIR = PROJECT_ROOT / "dataset-research" / "batches"
OUT_EXP = REPO_ROOT / "research-paper" / "research_experiment_outputs" / "experimental_results"


def extract_field_groups(records):
    keys_only = []
    strings_only = []
    ints_only = []
    floats_only = []
    bools_only = []
    nested_numeric_arrays = []

    def walk(obj, parent_key=""):
        if isinstance(obj, dict):
            for k, v in obj.items():
                keys_only.append(k)
                if k == "metrics_payload" and isinstance(v, dict):
                    for mk, mv in v.items():
                        keys_only.append(mk)
                        if isinstance(mv, list):
                            nested_numeric_arrays.append(mv)
                        else:
                            walk(mv, mk)
                else:
                    walk(v, k)
        elif isinstance(obj, list):
            for item in obj:
                walk(item, parent_key)
        elif isinstance(obj, bool):
            bools_only.append(obj)
        elif isinstance(obj, int):
            ints_only.append(obj)
        elif isinstance(obj, float):
            floats_only.append(obj)
        elif isinstance(obj, str):
            strings_only.append(obj)

    for r in records:
        walk(r)

    return {
        "full_payload": records,
        "keys_only": keys_only,
        "strings_only": strings_only,
        "ints_only": ints_only,
        "floats_only": floats_only,
        "bools_only": bools_only,
        "nested_numeric_arrays": nested_numeric_arrays,
    }


def main():
    all_500 = []
    for i in range(1, 101):
        with open(BATCHES_DIR / f"batch_{i:03d}.json", "r", encoding="utf-8") as f:
            all_500.extend(json.load(f)["records"])

    groups = extract_field_groups(all_500)
    rows = []
    for gname, gdata in groups.items():
        j_raw = json.dumps(gdata, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        m_raw = msgpack.packb(gdata, use_bin_type=True)
        j_gz = gzip.compress(j_raw, compresslevel=6)
        m_gz = gzip.compress(m_raw, compresslevel=6)
        rows.append({
            "field_group": gname,
            "item_count": len(gdata),
            "json_raw_bytes": len(j_raw),
            "mp_raw_bytes": len(m_raw),
            "raw_diff_mp_minus_json": len(m_raw) - len(j_raw),
            "json_gzip_bytes": len(j_gz),
            "mp_gzip_bytes": len(m_gz),
            "gzip_diff_mp_minus_json": len(m_gz) - len(j_gz),
            "json_gzip_ratio": round(len(j_gz) / len(j_raw), 4),
            "mp_gzip_ratio": round(len(m_gz) / len(m_raw), 4),
        })
        print(
            f"{gname:22s}: JSON raw={len(j_raw):7d} -> gz={len(j_gz):6d} ({len(j_gz)/len(j_raw):.3f}) | "
            f"MP raw={len(m_raw):7d} -> gz={len(m_gz):6d} ({len(m_gz)/len(m_raw):.3f}) | "
            f"gz diff (MP-JSON)={len(m_gz)-len(j_gz):+6d} B"
        )

    OUT_EXP.mkdir(parents=True, exist_ok=True)
    out_path = OUT_EXP / "mp_vs_json_field_breakdown.csv"
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\nSaved {out_path}")


if __name__ == "__main__":
    main()
