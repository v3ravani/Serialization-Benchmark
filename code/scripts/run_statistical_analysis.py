"""
Statistical Analysis, Hypothesis Testing, Break-Even Bandwidth, Pareto & Decision Matrix.
Reads actual experimental CSVs from research_experiment_outputs/experimental_results/
and generates statistical_reports/ and tables/.
"""

import argparse
import csv
import json
import math
from pathlib import Path
import sys
from typing import Iterable, Optional

import numpy as np
import pandas as pd
from scipy import stats

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.network.profiles import PROFILES
from src.analysis.decision_model import classify_regime, classify_zone

REPO_ROOT = PROJECT_ROOT.parent
OUT_EXP = REPO_ROOT / "research-paper" / "research_experiment_outputs" / "experimental_results"
OUT_STATS = REPO_ROOT / "research-paper" / "research_experiment_outputs" / "statistical_reports"
OUT_TABLES = REPO_ROOT / "research-paper" / "research_paper" / "tables"
OUT_TABLES_MIRROR = REPO_ROOT / "research-paper" / "research_experiment_outputs" / "tables"

DISPLAY_NAMES = {
    "json": "JSON",
    "json_orjson": "orjson",
    "messagepack": "MessagePack",
    "json_gzip": "GZIP-JSON",
    "json_zstd": "Zstd-JSON",
    "messagepack_gzip": "MessagePack+GZIP",
}

FORMATS = ["json", "json_gzip", "messagepack", "messagepack_gzip", "json_orjson", "json_zstd"]
NETWORK_NAMES = ["FAST", "MODERATE", "SLOW", "VERY_SLOW"]


def calc_ci95(arr: np.ndarray):
    n = len(arr)
    mean = float(np.mean(arr))
    if n < 2:
        return mean, 0.0, mean, mean
    sd = float(np.std(arr, ddof=1))
    se = sd / math.sqrt(n)
    t_crit = float(stats.t.ppf(0.975, df=n - 1))
    margin = t_crit * se
    return mean, sd, mean - margin, mean + margin


def count_iqr_outliers(arr: np.ndarray) -> int:
    q1, q3 = np.percentile(arr, [25, 75])
    iqr = q3 - q1
    lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    return int(np.sum((arr < lo) | (arr > hi)))


def paired_comparison(a: np.ndarray, b: np.ndarray, label_a: str, label_b: str, metric: str, condition: str) -> dict:
    diff = a - b
    mean_diff = float(np.mean(diff))
    sd_diff = float(np.std(diff, ddof=1))
    cohens_d = mean_diff / sd_diff if sd_diff > 0 else 0.0

    # Normality of differences
    if len(diff) >= 3 and np.ptp(diff) > 0:
        shapiro_stat, shapiro_p = stats.shapiro(diff)
    else:
        shapiro_stat, shapiro_p = 1.0, 1.0

    # Paired t-test
    if np.ptp(diff) > 0:
        t_stat, t_p = stats.ttest_rel(a, b)
        w_stat, w_p = stats.wilcoxon(a, b)
    else:
        t_stat, t_p = 0.0, 1.0
        w_stat, w_p = 0.0, 1.0

    pct_change = ((np.mean(b) - np.mean(a)) / np.mean(a)) * 100.0 if np.mean(a) != 0 else 0.0

    return {
        "condition": condition,
        "metric": metric,
        "baseline_a": label_a,
        "alternative_b": label_b,
        "mean_a": round(float(np.mean(a)), 4),
        "mean_b": round(float(np.mean(b)), 4),
        "pct_change_b_vs_a": round(float(pct_change), 2),
        "mean_diff_a_minus_b": round(mean_diff, 4),
        "cohens_d": round(float(cohens_d), 4),
        "shapiro_p": float(f"{shapiro_p:.4e}"),
        "t_stat": round(float(t_stat), 4),
        "t_p_value": float(f"{t_p:.4e}"),
        "wilcoxon_stat": round(float(w_stat), 4),
        "wilcoxon_p_value": float(f"{w_p:.4e}"),
        "significant_alpha_0_05": bool(w_p < 0.05),
    }


def save_md_table(df: pd.DataFrame, path: Path, title: str):
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"# {title}\n\n")
        cols = list(df.columns)
        f.write("| " + " | ".join(cols) + " |\n")
        f.write("| " + " | ".join(["---"] * len(cols)) + " |\n")
        for _, row in df.iterrows():
            f.write("| " + " | ".join(str(row[c]) for c in cols) + " |\n")


def build_table_04(df_cells: pd.DataFrame, active_formats: list[str]) -> pd.DataFrame:
    """Build compact Experiment A Table 4 summary across dataset-level observations."""
    t4_rows = []
    for net in NETWORK_NAMES:
        for fmt in active_formats:
            sub = df_cells[(df_cells["network_profile"] == net) & (df_cells["format"] == fmt)]
            e2e_mean, e2e_sd, e2e_lo, e2e_hi = calc_ci95(sub["mean_t_e2e_ms"].to_numpy())
            t4_rows.append({
                "Network": net,
                "Format": fmt,
                "Mean_Wire_Bytes": round(sub["wire_bytes"].mean(), 1),
                "Reduction_Pct": round(sub["reduction_pct"].mean(), 2),
                "Mean_Ser_ms": round(sub["mean_t_ser_total_ms"].mean(), 4),
                "Mean_Deser_ms": round(sub["mean_t_deser_total_ms"].mean(), 4),
                "Mean_Transfer_ms": round(sub["t_t_ms"].mean(), 4),
                "Mean_E2E_ms": round(e2e_mean, 4),
                "SD_E2E_ms": round(e2e_sd, 4),
                "CI95_E2E_ms": f"[{round(e2e_lo, 4)}, {round(e2e_hi, 4)}]",
                "Throughput_KB_s": round(sub["mean_throughput_kb_s"].mean(), 2),
            })
    return pd.DataFrame(t4_rows)


def write_table_pair(
    df: pd.DataFrame,
    stem: str,
    title: str,
    destinations: Optional[Iterable[Path]] = None,
) -> None:
    """Write a table's CSV and Markdown identically to each destination directory."""
    targets = list(destinations) if destinations is not None else [OUT_TABLES, OUT_TABLES_MIRROR]
    for dest in targets:
        dest.mkdir(parents=True, exist_ok=True)
        df.to_csv(dest / f"{stem}.csv", index=False)
        save_md_table(df, dest / f"{stem}.md", title)


def write_table_04(df_t4: pd.DataFrame, destinations: Optional[Iterable[Path]] = None) -> None:
    """Write Table 4 CSV and Markdown identically to each destination directory."""
    write_table_pair(
        df_t4,
        "table_04_benchmark_summary_100_datasets",
        "Table 4: Summary of Benchmark Results Across 100 Datasets",
        destinations=destinations,
    )


def run_table_04_only(destinations: Optional[Iterable[Path]] = None) -> pd.DataFrame:
    """Regenerate Table 4 from exp_a_100_datasets_cell_means.csv using the canonical pipeline."""
    df_cells = pd.read_csv(OUT_EXP / "exp_a_100_datasets_cell_means.csv")
    active_formats = [f for f in FORMATS if f in df_cells["format"].unique()]
    df_t4 = build_table_04(df_cells, active_formats)
    write_table_04(df_t4, destinations=destinations)
    return df_t4


def run_analysis():
    OUT_STATS.mkdir(parents=True, exist_ok=True)
    OUT_TABLES.mkdir(parents=True, exist_ok=True)
    OUT_TABLES_MIRROR.mkdir(parents=True, exist_ok=True)

    df_cells = pd.read_csv(OUT_EXP / "exp_a_100_datasets_cell_means.csv")
    df_scaling = pd.read_csv(OUT_EXP / "exp_b_workload_scaling.csv")
    df_res = pd.read_csv(OUT_EXP / "exp_c_resource_profiling.csv")

    active_formats = [f for f in FORMATS if f in df_cells["format"].unique()]

    # ─────────────────────────────────────────────────────────────────────────
    # 1. Descriptive Statistics across 100 Datasets (Table 4)
    # ─────────────────────────────────────────────────────────────────────────
    desc_rows = []
    for net in NETWORK_NAMES:
        for fmt in active_formats:
            sub = df_cells[(df_cells["network_profile"] == net) & (df_cells["format"] == fmt)]
            for metric_col, metric_label in [
                ("wire_bytes", "Wire Size (B)"),
                ("mean_t_ser_total_ms", "Serialization Time (ms)"),
                ("mean_t_deser_total_ms", "Deserialization Time (ms)"),
                ("t_t_ms", "Transfer Time (ms)"),
                ("mean_t_e2e_ms", "End-to-End Latency (ms)"),
                ("mean_throughput_kb_s", "Throughput (KB/s)"),
            ]:
                # Only log size/ser/deser once under FAST to keep Table 4 concise, or include all
                arr = sub[metric_col].to_numpy(dtype=float)
                mean, sd, ci_lo, ci_hi = calc_ci95(arr)
                desc_rows.append({
                    "network_profile": net,
                    "format": fmt,
                    "metric": metric_label,
                    "n_datasets": len(arr),
                    "mean": round(mean, 4),
                    "median_p50": round(float(np.median(arr)), 4),
                    "p95": round(float(np.percentile(arr, 95)), 4),
                    "std_dev": round(sd, 4),
                    "min": round(float(np.min(arr)), 4),
                    "max": round(float(np.max(arr)), 4),
                    "ci95_lower": round(ci_lo, 4),
                    "ci95_upper": round(ci_hi, 4),
                    "iqr_outliers": count_iqr_outliers(arr),
                })

    df_desc = pd.DataFrame(desc_rows)
    df_desc.to_csv(OUT_STATS / "descriptive_statistics_100_datasets.csv", index=False)

    # Compact Table 4: Summary of Benchmark Results across 100 Datasets (E2E + Size + Ser + Deser)
    df_t4 = build_table_04(df_cells, active_formats)
    write_table_04(df_t4)

    # ─────────────────────────────────────────────────────────────────────────
    # 2. Paired Hypothesis Tests (H1 - H5) across 100 Datasets
    # ─────────────────────────────────────────────────────────────────────────
    hyp_rows = []
    fast_sub = df_cells[df_cells["network_profile"] == "FAST"].sort_values("dataset_id")
    j_fast = fast_sub[fast_sub["format"] == "json"]
    g_fast = fast_sub[fast_sub["format"] == "json_gzip"]
    m_fast = fast_sub[fast_sub["format"] == "messagepack"]

    # H1, H2: Payload Size
    hyp_rows.append(paired_comparison(j_fast["wire_bytes"].to_numpy(), g_fast["wire_bytes"].to_numpy(), "json", "json_gzip", "Wire Payload Size (Bytes)", "All 100 Datasets"))
    hyp_rows.append(paired_comparison(j_fast["wire_bytes"].to_numpy(), m_fast["wire_bytes"].to_numpy(), "json", "messagepack", "Wire Payload Size (Bytes)", "All 100 Datasets"))
    hyp_rows.append(paired_comparison(m_fast["wire_bytes"].to_numpy(), g_fast["wire_bytes"].to_numpy(), "messagepack", "json_gzip", "Wire Payload Size (Bytes)", "All 100 Datasets"))

    # H3: Serialization & Deserialization CPU Overhead
    hyp_rows.append(paired_comparison(j_fast["mean_t_ser_total_ms"].to_numpy(), g_fast["mean_t_ser_total_ms"].to_numpy(), "json", "json_gzip", "Serialization Time (ms)", "All 100 Datasets"))
    hyp_rows.append(paired_comparison(j_fast["mean_t_ser_total_ms"].to_numpy(), m_fast["mean_t_ser_total_ms"].to_numpy(), "json", "messagepack", "Serialization Time (ms)", "All 100 Datasets"))
    hyp_rows.append(paired_comparison(j_fast["mean_t_deser_total_ms"].to_numpy(), g_fast["mean_t_deser_total_ms"].to_numpy(), "json", "json_gzip", "Deserialization Time (ms)", "All 100 Datasets"))
    hyp_rows.append(paired_comparison(j_fast["mean_t_deser_total_ms"].to_numpy(), m_fast["mean_t_deser_total_ms"].to_numpy(), "json", "messagepack", "Deserialization Time (ms)", "All 100 Datasets"))
    for extra_fmt in ("messagepack_gzip", "json_orjson", "json_zstd"):
        if extra_fmt in active_formats:
            ex_fast = fast_sub[fast_sub["format"] == extra_fmt]
            hyp_rows.append(paired_comparison(j_fast["mean_t_ser_total_ms"].to_numpy(), ex_fast["mean_t_ser_total_ms"].to_numpy(), "json", extra_fmt, "Serialization Time (ms)", "All 100 Datasets"))
            hyp_rows.append(paired_comparison(j_fast["mean_t_deser_total_ms"].to_numpy(), ex_fast["mean_t_deser_total_ms"].to_numpy(), "json", extra_fmt, "Deserialization Time (ms)", "All 100 Datasets"))

    # H4, H5: End-to-End Latency across each Network Profile
    for net in NETWORK_NAMES:
        sub = df_cells[df_cells["network_profile"] == net].sort_values("dataset_id")
        j_n = sub[sub["format"] == "json"]["mean_t_e2e_ms"].to_numpy()
        g_n = sub[sub["format"] == "json_gzip"]["mean_t_e2e_ms"].to_numpy()
        m_n = sub[sub["format"] == "messagepack"]["mean_t_e2e_ms"].to_numpy()

        hyp_rows.append(paired_comparison(j_n, g_n, "json", "json_gzip", "End-to-End Latency (ms)", f"Network={net}"))
        hyp_rows.append(paired_comparison(j_n, m_n, "json", "messagepack", "End-to-End Latency (ms)", f"Network={net}"))
        hyp_rows.append(paired_comparison(m_n, g_n, "messagepack", "json_gzip", "End-to-End Latency (ms)", f"Network={net}"))
        for extra_fmt in ("messagepack_gzip", "json_orjson", "json_zstd"):
            if extra_fmt in active_formats:
                ex_n = sub[sub["format"] == extra_fmt]["mean_t_e2e_ms"].to_numpy()
                hyp_rows.append(paired_comparison(j_n, ex_n, "json", extra_fmt, "End-to-End Latency (ms)", f"Network={net}"))

    df_hyp = pd.DataFrame(hyp_rows)
    df_hyp.to_csv(OUT_STATS / "hypothesis_tests_paired_100_datasets.csv", index=False)

    # ─────────────────────────────────────────────────────────────────────────
    # 3. Break-Even Bandwidth Analysis (Authoritative Exp B 50-Rep Total-T_CPU Medians)
    # ─────────────────────────────────────────────────────────────────────────
    all_reps_path = OUT_EXP / "exp_b_all_tiers_50reps.csv"
    df_all_reps = pd.read_csv(all_reps_path) if all_reps_path.exists() else None

    be_rows = []
    if df_all_reps is not None:
        tiers_order = list(df_all_reps["tier"].unique())
        sc_fast = df_scaling[df_scaling["network_profile"] == "FAST"]
        pairs = [
            ("json_vs_json_gzip", "json", "json_gzip"),
            ("json_vs_messagepack", "json", "messagepack"),
            ("messagepack_vs_json_gzip", "messagepack", "json_gzip"),
            ("json_vs_messagepack_gzip", "json", "messagepack_gzip"),
            ("json_vs_json_zstd", "json", "json_zstd"),
            ("json_orjson_vs_json_gzip", "json_orjson", "json_gzip"),
            ("json_orjson_vs_json_zstd", "json_orjson", "json_zstd"),
            ("json_orjson_vs_messagepack_gzip", "json_orjson", "messagepack_gzip"),
        ]
        for tier in tiers_order:
            t_reps = df_all_reps[df_all_reps["tier"] == tier]
            sc_row_j = sc_fast[(sc_fast["tier"] == tier) & (sc_fast["format"] == "json")]
            rec_count = int(sc_row_j["record_count"].iloc[0]) if not sc_row_j.empty else int(tier.split("_")[1].replace("rec", ""))
            raw_kb = float(sc_row_j["raw_kb"].iloc[0]) if not sc_row_j.empty else round(float(t_reps[t_reps["format"] == "json"]["wire_bytes"].iloc[0]) / 1024.0, 2)
            med_by_fmt = {
                f: {
                    "wire_bytes": int(t_reps[t_reps["format"] == f]["wire_bytes"].iloc[0]),
                    "t_cpu_ms": float(t_reps[t_reps["format"] == f]["t_cpu_ms"].median()),
                }
                for f in active_formats
                if not t_reps[t_reps["format"] == f].empty
            }
            for label, fa, fb in pairs:
                if fa not in med_by_fmt or fb not in med_by_fmt:
                    continue
                s_diff_bytes = float(med_by_fmt[fa]["wire_bytes"] - med_by_fmt[fb]["wire_bytes"])
                t_diff_ms = float(med_by_fmt[fb]["t_cpu_ms"] - med_by_fmt[fa]["t_cpu_ms"])
                if s_diff_bytes > 0 and t_diff_ms > 0:
                    b_be_bps = s_diff_bytes / (t_diff_ms / 1000.0)
                    b_be_mbps = (b_be_bps * 8.0) / 1_000_000.0
                    status = "VALID_CROSSOVER"
                elif s_diff_bytes > 0 and t_diff_ms <= 0:
                    b_be_mbps = None
                    status = "DOMINANT_B (smaller & faster processing)"
                else:
                    b_be_mbps = None
                    status = "NO_CROSSOVER"
                be_rows.append({
                    "tier": tier,
                    "record_count": rec_count,
                    "raw_kb": raw_kb,
                    "pair": f"{DISPLAY_NAMES[fa]} vs {DISPLAY_NAMES[fb]}",
                    "pair_id": label,
                    "size_saved_bytes": round(s_diff_bytes, 1),
                    "extra_processing_ms": round(t_diff_ms, 4),
                    "breakeven_bandwidth_mbps": round(b_be_mbps, 2) if b_be_mbps is not None else None,
                    "status": status,
                })

    df_be = pd.DataFrame(be_rows)
    df_be.to_csv(OUT_STATS / "breakeven_bandwidth_analysis.csv", index=False)
    df_be.to_csv(OUT_TABLES / "table_05_breakeven_analysis.csv", index=False)
    df_be.to_csv(OUT_TABLES_MIRROR / "table_05_breakeven_analysis.csv", index=False)
    save_md_table(df_be, OUT_TABLES / "table_05_breakeven_analysis.md", "Table 5: Analytic Break-Even Bandwidth Analysis Across Workload Tiers (Total-T_CPU Medians)")
    save_md_table(df_be, OUT_TABLES_MIRROR / "table_05_breakeven_analysis.md", "Table 5: Analytic Break-Even Bandwidth Analysis Across Workload Tiers (Total-T_CPU Medians)")

    # ─────────────────────────────────────────────────────────────────────────
    # 4. Decision Matrix & Format-Selection Counts (All 100 Datasets x 4 Networks + Scaling Tiers)
    # ─────────────────────────────────────────────────────────────────────────
    # 4a. 100-Dataset Winner Tally per Network
    winner_tally = []
    for net in NETWORK_NAMES:
        sub = df_cells[df_cells["network_profile"] == net]
        piv_e2e = sub.pivot(index="dataset_id", columns="format", values="mean_t_e2e_ms")
        winners = piv_e2e.idxmin(axis=1).value_counts().to_dict()
        # Also compute 3-Zone Decision vs JSON baseline
        piv_net = sub.pivot(index="dataset_id", columns="format", values="t_t_ms")
        piv_ser = sub.pivot(index="dataset_id", columns="format", values="mean_t_ser_total_ms")
        piv_des = sub.pivot(index="dataset_id", columns="format", values="mean_t_deser_total_ms")

        zones_gz = {"no_switch": 0, "evaluate": 0, "switch": 0}
        zones_mp = {"no_switch": 0, "evaluate": 0, "switch": 0}
        for ds_id in piv_e2e.index:
            j_e2e = piv_e2e.loc[ds_id, "json"]
            for alt, z_dict in [("json_gzip", zones_gz), ("messagepack", zones_mp)]:
                alt_e2e = piv_e2e.loc[ds_id, alt]
                rel_gain = (j_e2e - alt_e2e) / j_e2e if j_e2e > 0 else 0.0
                z = classify_zone(rel_gain, thresholds={"no_switch": 0.05, "switch": 0.20}).value
                z_dict[z] += 1

        # Holm-corrected paired Wilcoxon across n=100 dataset-level means vs top candidate
        mean_by_fmt = {f: float(sub[sub["format"] == f]["mean_t_e2e_ms"].mean()) for f in active_formats}
        top_fmt = min(mean_by_fmt, key=mean_by_fmt.get)
        top_arr = sub[sub["format"] == top_fmt].sort_values("dataset_id")["mean_t_e2e_ms"].to_numpy()
        other_fmts = [f for f in active_formats if f != top_fmt]
        raw_pvals = []
        for f in other_fmts:
            alt_arr = sub[sub["format"] == f].sort_values("dataset_id")["mean_t_e2e_ms"].to_numpy()
            _, p_w = stats.wilcoxon(top_arr, alt_arr)
            raw_pvals.append((f, float(p_w)))
        raw_pvals.sort(key=lambda x: x[1])
        m_tests = len(raw_pvals)
        holm_tied = [top_fmt]
        for rank_idx, (f, pv) in enumerate(raw_pvals):
            holm_p = min(1.0, pv * (m_tests - rank_idx))
            if holm_p >= 0.05:
                holm_tied.append(f)

        # Per-dataset clear wins vs ties (within 0.05 ms or 0.5% margin across 5 reps)
        clear_wins = {f: 0 for f in active_formats}
        ds_ties = 0
        for ds_id in piv_e2e.index:
            row_vals = piv_e2e.loc[ds_id].sort_values()
            best_v = float(row_vals.iloc[0])
            second_v = float(row_vals.iloc[1])
            if (second_v - best_v) <= max(0.01, 0.002 * best_v):
                ds_ties += 1
            else:
                clear_wins[str(row_vals.index[0])] += 1

        winner_tally.append({
            "Network": net,
            "Bandwidth_Mbps": PROFILES[net].bandwidth_mbps,
            "Latency_ms": PROFILES[net].latency_ms,
            "JSON_Wins": winners.get("json", 0),
            "GZIP_JSON_Wins": winners.get("json_gzip", 0),
            "MessagePack_Wins": winners.get("messagepack", 0),
            "MessagePack_GZIP_Wins": winners.get("messagepack_gzip", 0),
            "Orjson_Wins": winners.get("json_orjson", 0),
            "Zstd_JSON_Wins": winners.get("json_zstd", 0),
            "Dataset_Ties_0_2pct": ds_ties,
            "Holm_Wilcoxon_Tied_Set": "/".join(holm_tied),
            "Aggregate_CI_Tied_Formats": "/".join(
                sorted([
                    f for f in active_formats
                    if calc_ci95(sub[sub["format"] == f]["mean_t_e2e_ms"].to_numpy())[2]
                    <= min(calc_ci95(sub[sub["format"] == ff]["mean_t_e2e_ms"].to_numpy())[3] for ff in active_formats)
                ])
            ),
            "GZIP_Zone_NoSwitch": zones_gz["no_switch"],
            "GZIP_Zone_Evaluate": zones_gz["evaluate"],
            "GZIP_Zone_Switch": zones_gz["switch"],
            "MP_Zone_NoSwitch": zones_mp["no_switch"],
            "MP_Zone_Evaluate": zones_mp["evaluate"],
            "MP_Zone_Switch": zones_mp["switch"],
        })

    df_tally = pd.DataFrame(winner_tally)
    write_table_pair(
        df_tally,
        "table_06_100_dataset_winner_tally",
        "Table 6: Format Win Counts and 3-Zone Decisions Across 100 Datasets",
    )

    # 4b. Scaling Tier x Network Decision Matrix (Table 7) from Authoritative 50-Rep Medians + Paired Bootstrap
    rng_tie = np.random.default_rng(123)
    dm_rows = []
    tiers_iter = list(df_all_reps["tier"].unique()) if df_all_reps is not None else list(df_scaling["tier"].unique())
    for tier in tiers_iter:
        t_reps = df_all_reps[df_all_reps["tier"] == tier] if df_all_reps is not None else None
        raw_kb = round(float(t_reps[t_reps["format"] == "json"]["wire_bytes"].iloc[0]) / 1024.0, 2) if t_reps is not None else float(df_scaling[df_scaling["tier"] == tier]["raw_kb"].iloc[0])
        for net in NETWORK_NAMES:
            prof = PROFILES[net]
            if t_reps is not None:
                piv_cpu = t_reps.pivot(index="rep", columns="format", values="t_cpu_ms")
                wb_by_fmt = {f: int(t_reps[t_reps["format"] == f]["wire_bytes"].iloc[0]) for f in active_formats}
                tt_by_fmt = {f: prof.theoretical_transfer_time_sec(wb_by_fmt[f]) * 1000.0 for f in active_formats}
                e2e_by_fmt = {f: piv_cpu[f].to_numpy() + tt_by_fmt[f] for f in active_formats}
                med_e2e = {f: float(np.median(e2e_by_fmt[f])) for f in active_formats}
                best_fmt = min(med_e2e, key=med_e2e.get)
                best_e2e_reps = e2e_by_fmt[best_fmt]
                boot_best = [np.median(rng_tie.choice(best_e2e_reps, size=len(best_e2e_reps), replace=True)) for _ in range(10000)]
                ci_lo, ci_hi = np.percentile(boot_best, [2.5, 97.5])
                paired_tied_fmts = [best_fmt]
                for alt_fmt in sorted(active_formats, key=lambda f: med_e2e[f]):
                    if alt_fmt == best_fmt:
                        continue
                    diffs = e2e_by_fmt[alt_fmt] - best_e2e_reps
                    boot_d = [np.median(rng_tie.choice(diffs, size=len(diffs), replace=True)) for _ in range(10000)]
                    d_lo, d_hi = np.percentile(boot_d, [2.5, 97.5])
                    if d_lo <= 0.0 <= d_hi:
                        paired_tied_fmts.append(alt_fmt)
                is_tie = len(paired_tied_fmts) > 1
                tied_display = ", ".join(DISPLAY_NAMES[f] for f in paired_tied_fmts)
                pref_label = f"Tie ({tied_display})" if is_tie else DISPLAY_NAMES[best_fmt]
                best_e2e_val = med_e2e[best_fmt]
                json_e2e_val = med_e2e["json"]
                gain_pct = ((json_e2e_val - best_e2e_val) / json_e2e_val) * 100.0
                net_saved = tt_by_fmt["json"] - tt_by_fmt[best_fmt]
                cpu_over = float(np.median(piv_cpu[best_fmt]) - np.median(piv_cpu["json"]))
            else:
                continue

            if best_fmt == "json":
                regime = "baseline_optimal"
            elif abs(net_saved) > abs(cpu_over) * 2:
                regime = "network_bound"
            elif abs(cpu_over) > abs(net_saved) * 2:
                regime = "processing_bound"
            else:
                regime = "balanced"
            dm_rows.append({
                "Workload_Tier": tier,
                "Raw_KB": raw_kb,
                "Network": net,
                "Preferred_Format_or_Tie_Set": pref_label,
                "Is_Tie": is_tie,
                "Tie_Basis": "10,000-resample paired bootstrap on 50 matched reps",
                "Best_E2E_ms": round(best_e2e_val, 4),
                "CI95_Best_ms": f"[{round(float(ci_lo), 4)}, {round(float(ci_hi), 4)}]",
                "JSON_E2E_ms": round(json_e2e_val, 4),
                "Gain_vs_JSON_Pct": round(gain_pct, 2),
                "Regime": regime,
            })
    df_dm = pd.DataFrame(dm_rows)
    df_dm.to_csv(OUT_TABLES / "table_07_decision_matrix_scaling.csv", index=False)
    df_dm.to_csv(OUT_TABLES_MIRROR / "table_07_decision_matrix_scaling.csv", index=False)
    save_md_table(df_dm, OUT_TABLES / "table_07_decision_matrix_scaling.md", "Table 7: Format Selection Decision Matrix Across Workload Tiers and Analytic Network Profiles")
    save_md_table(df_dm, OUT_TABLES_MIRROR / "table_07_decision_matrix_scaling.md", "Table 7: Format Selection Decision Matrix Across Workload Tiers and Analytic Network Profiles")

    # 4c. Phase 1F: Overlap-Model Sensitivity Analysis (Eq. 2 vs Streaming Pipelined)
    overlap_rows = []
    for tier in df_scaling["tier"].unique():
        for net in NETWORK_NAMES:
            sub = df_scaling[(df_scaling["tier"] == tier) & (df_scaling["network_profile"] == net)].copy()
            # Streaming pipelined: T_s + max(T_c + T_dc, T_t) + T_d
            sub["e2e_stream_ms"] = sub["mean_t_s_ms"] + np.maximum(sub["mean_t_c_ms"] + sub["mean_t_dc_ms"], sub["t_t_ms"]) + sub["mean_t_d_ms"]
            # Sender pipelined: T_s + max(T_c, T_t) + T_dc + T_d
            sub["e2e_sender_pipe_ms"] = sub["mean_t_s_ms"] + np.maximum(sub["mean_t_c_ms"], sub["t_t_ms"]) + sub["mean_t_dc_ms"] + sub["mean_t_d_ms"]
            w_base = sub.loc[sub["mean_t_e2e_ms"].idxmin(), "format"]
            w_stream = sub.loc[sub["e2e_stream_ms"].idxmin(), "format"]
            w_send = sub.loc[sub["e2e_sender_pipe_ms"].idxmin(), "format"]
            overlap_rows.append({
                "tier": tier,
                "network_profile": net,
                "winner_no_overlap": w_base,
                "winner_stream_pipe": w_stream,
                "winner_sender_pipe": w_send,
                "changed_stream": (w_base != w_stream),
                "changed_sender": (w_base != w_send),
                "stream_best_ms": round(float(sub["e2e_stream_ms"].min()), 4),
                "base_best_ms": round(float(sub["mean_t_e2e_ms"].min()), 4),
            })
    df_ov = pd.DataFrame(overlap_rows)
    df_ov.to_csv(OUT_STATS / "overlap_sensitivity_analysis.csv", index=False)

    # Save Table 2 (Experimental Variables) & Table 3 (Experimental Matrix + Reconciliation)
    t2_rows = [
        {"Category": "Serialization", "Variable": "Format", "Values": ", ".join(active_formats)},
        {"Category": "Workload", "Variable": "100 Individual Datasets", "Values": "batch_001..batch_100 (5 records each, 3,842 - 6,262 B)"},
        {"Category": "Workload", "Variable": "Scaling Tiers", "Values": "7 tiers: 5 to 2,000 records (4.26 KiB - 1,834.37 KiB)"},
        {"Category": "Workload", "Variable": "Structure", "Values": "Nested JSON (depth=4, 14 top-level fields, mixed types)"},
        {"Category": "Network", "Variable": "FAST", "Values": "1000.0 Mbps bandwidth, 1.0 ms one-way latency, 0% loss"},
        {"Category": "Network", "Variable": "MODERATE", "Values": "100.0 Mbps bandwidth, 15.0 ms one-way latency, 0% loss"},
        {"Category": "Network", "Variable": "SLOW", "Values": "10.0 Mbps bandwidth, 50.0 ms one-way latency, 0% loss"},
        {"Category": "Network", "Variable": "VERY_SLOW", "Values": "1.0 Mbps bandwidth, 150.0 ms one-way latency, 0% loss"},
        {"Category": "Runtime", "Variable": "Repetitions / Warmup", "Values": "Exp A: 5 (+1); Exp B T1-T7: 50 (+5, pinned); Sweep: 50 (+5, pinned); Exp C: 200/50/30 loops (+3)"},
    ]
    df_t2 = pd.DataFrame(t2_rows)
    write_table_pair(
        df_t2,
        "table_02_experimental_variables",
        "Table 2: Experimental Variables and Network Profiles",
    )

    n_fmts = len(active_formats)
    t3_rows = [
        {"Experiment": "Exp A: 100-Dataset Matrix", "Formats": n_fmts, "Datasets_or_Tiers": 100, "Networks": 4, "Repetitions": 5, "Physical_Runs": 100 * n_fmts * 5, "Modelled_Evaluations": 100 * n_fmts * 4 * 5, "Total_Runs": 100 * n_fmts * 4 * 5},
        {"Experiment": "Exp A2: HTTP /data Verification", "Formats": n_fmts, "Datasets_or_Tiers": 100, "Networks": 1, "Repetitions": 1, "Physical_Runs": 100 * n_fmts, "Modelled_Evaluations": 0, "Total_Runs": 100 * n_fmts},
        {"Experiment": "Exp B: Unified Scaling (T1-T7)", "Formats": n_fmts, "Datasets_or_Tiers": 7, "Networks": 4, "Repetitions": 50, "Physical_Runs": 7 * n_fmts * 50, "Modelled_Evaluations": 7 * n_fmts * 4 * 50, "Total_Runs": 7 * n_fmts * 4 * 50},
        {"Experiment": "Exp B-Sweep: GZIP/Zstd Levels", "Formats": 7, "Datasets_or_Tiers": 3, "Networks": 1, "Repetitions": 50, "Physical_Runs": 3 * 7 * 50, "Modelled_Evaluations": 0, "Total_Runs": 3 * 7 * 50},
        {"Experiment": "Exp C: Resource Profiling", "Formats": n_fmts, "Datasets_or_Tiers": 3, "Networks": 1, "Repetitions": 1, "Physical_Runs": 1680, "Modelled_Evaluations": 0, "Total_Runs": 1680},
    ]
    df_t3 = pd.DataFrame(t3_rows)
    write_table_pair(
        df_t3,
        "table_03_experimental_matrix",
        "Table 3: Experimental Matrix Summary",
    )
    df_t3.to_csv(OUT_STATS / "execution_counts_reconciliation.csv", index=False)

    print("[+] Statistical analysis complete!")
    print("\n--- Hypothesis Tests (Wilcoxon p-value & % change) ---")
    for _, r in df_hyp.iterrows():
        print(f"  {r['condition']:18s} | {r['metric']:26s} | {r['baseline_a']} vs {r['alternative_b']:11s} | {r['pct_change_b_vs_a']:+7.2f}% | p={r['wilcoxon_p_value']}")
    print("\n--- 100-Dataset Winner Tally ---")
    print(df_tally[["Network", "JSON_Wins", "GZIP_JSON_Wins", "MessagePack_Wins", "MessagePack_GZIP_Wins", "Orjson_Wins", "Zstd_JSON_Wins"]].to_string(index=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run statistical analysis and generate paper tables.")
    parser.add_argument(
        "--table4-only",
        action="store_true",
        help="Regenerate only Table 4 (CSV and Markdown) in both primary and mirror directories.",
    )
    args = parser.parse_args()
    if args.table4_only:
        run_table_04_only()
    else:
        run_analysis()
