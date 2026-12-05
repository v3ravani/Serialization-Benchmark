"""
Statistical Analysis, Hypothesis Testing, Break-Even Bandwidth, Pareto & Decision Matrix.
Reads actual experimental CSVs from research_experiment_outputs/experimental_results/
and generates statistical_reports/ and tables/.
"""

import csv
import json
import math
from pathlib import Path
import sys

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
OUT_TABLES = REPO_ROOT / "research-paper" / "final_research_paper" / "tables"

FORMATS = ["json", "json_gzip", "messagepack"]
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


def run_analysis():
    OUT_STATS.mkdir(parents=True, exist_ok=True)
    OUT_TABLES.mkdir(parents=True, exist_ok=True)

    df_cells = pd.read_csv(OUT_EXP / "exp_a_100_datasets_cell_means.csv")
    df_scaling = pd.read_csv(OUT_EXP / "exp_b_workload_scaling.csv")
    df_res = pd.read_csv(OUT_EXP / "exp_c_resource_profiling.csv")

    fmt_order = ["json", "json_gzip", "messagepack", "messagepack_gzip", "json_orjson", "json_zstd"]
    active_formats = [f for f in fmt_order if f in df_cells["format"].unique()]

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
    df_t4 = pd.DataFrame(t4_rows)
    df_t4.to_csv(OUT_TABLES / "table_04_benchmark_summary_100_datasets.csv", index=False)
    save_md_table(df_t4, OUT_TABLES / "table_04_benchmark_summary_100_datasets.md", "Table 4: Summary of Benchmark Results Across 100 Datasets")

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
    # 3. Break-Even Bandwidth Analysis (across 100 datasets + Scaling Tiers)
    # ─────────────────────────────────────────────────────────────────────────
    be_rows = []
    # For each tier in scaling experiment (using FAST compute times, which are network-independent)
    sc_fast = df_scaling[df_scaling["network_profile"] == "FAST"]
    for tier in sc_fast["tier"].unique():
        t_sub = sc_fast[sc_fast["tier"] == tier]
        rows_by_fmt = {f: t_sub[t_sub["format"] == f].iloc[0] for f in active_formats if not t_sub[t_sub["format"] == f].empty}
        row_j = rows_by_fmt["json"]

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
        for label, fa, fb in pairs:
            if fa not in rows_by_fmt or fb not in rows_by_fmt:
                continue
            a_row = rows_by_fmt[fa]
            b_row = rows_by_fmt[fb]
            s_diff_bytes = float(a_row["wire_bytes"] - b_row["wire_bytes"])
            cpu_a_ms = float(a_row["mean_t_ser_total_ms"] + a_row["mean_t_deser_total_ms"])
            cpu_b_ms = float(b_row["mean_t_ser_total_ms"] + b_row["mean_t_deser_total_ms"])
            t_diff_ms = cpu_b_ms - cpu_a_ms

            if s_diff_bytes > 0 and t_diff_ms > 0:
                b_be_bps = s_diff_bytes / (t_diff_ms / 1000.0)
                b_be_mbps = (b_be_bps * 8.0) / 1_000_000.0
                status = "VALID_CROSSOVER"
            elif s_diff_bytes > 0 and t_diff_ms <= 0:
                b_be_bps = None
                b_be_mbps = None
                status = "DOMINANT_B (smaller & faster CPU)"
            else:
                b_be_bps = None
                b_be_mbps = None
                status = "NO_CROSSOVER"

            be_rows.append({
                "tier": tier,
                "record_count": int(row_j["record_count"]),
                "raw_kb": float(row_j["raw_kb"]),
                "pair": label,
                "size_saved_bytes": round(s_diff_bytes, 1),
                "extra_cpu_ms": round(t_diff_ms, 4),
                "breakeven_bandwidth_mbps": round(b_be_mbps, 2) if b_be_mbps is not None else None,
                "status": status,
            })

    df_be = pd.DataFrame(be_rows)
    df_be.to_csv(OUT_STATS / "breakeven_bandwidth_analysis.csv", index=False)
    df_be.to_csv(OUT_TABLES / "table_05_breakeven_analysis.csv", index=False)
    save_md_table(df_be, OUT_TABLES / "table_05_breakeven_analysis.md", "Table 5: Empirical Break-Even Bandwidth Analysis Across Workload Tiers")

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
    df_tally.to_csv(OUT_TABLES / "table_06_100_dataset_winner_tally.csv", index=False)
    save_md_table(df_tally, OUT_TABLES / "table_06_100_dataset_winner_tally.md", "Table 6: Format Win Counts and 3-Zone Decisions Across 100 Datasets")

    # 4b. Scaling Tier x Network Decision Matrix (Table 7) with Paired Bootstrap 95% CI Tie Detection
    all_reps_path = OUT_EXP / "exp_b_all_tiers_50reps.csv"
    df_all_reps = pd.read_csv(all_reps_path) if all_reps_path.exists() else None
    rng_tie = np.random.default_rng(123)

    dm_rows = []
    for tier in df_scaling["tier"].unique():
        for net in NETWORK_NAMES:
            sub = df_scaling[(df_scaling["tier"] == tier) & (df_scaling["network_profile"] == net)]
            best_row = sub.loc[sub["mean_t_e2e_ms"].idxmin()]
            json_row = sub[sub["format"] == "json"].iloc[0]

            # Secondary: overlapping individual 95% CIs
            if "ci95_lo_ms" in sub.columns and "ci95_hi_ms" in sub.columns:
                best_hi = float(best_row["ci95_hi_ms"])
                overlap_fmts = sub[sub["ci95_lo_ms"] <= best_hi].sort_values("mean_t_e2e_ms")["format"].tolist()
            else:
                overlap_fmts = [best_row["format"]]

            # Primary (Phase 1C): Paired bootstrap on matched repetition differences in T_E2E
            paired_tied_fmts = [str(best_row["format"])]
            if df_all_reps is not None:
                t_reps = df_all_reps[df_all_reps["tier"] == tier]
                piv_cpu = t_reps.pivot(index="rep", columns="format", values="t_cpu_ms")
                best_fmt = str(best_row["format"])
                best_tt = float(best_row["t_t_ms"])
                best_e2e_reps = piv_cpu[best_fmt].to_numpy() + best_tt
                for alt_fmt in sub.sort_values("mean_t_e2e_ms")["format"]:
                    if alt_fmt == best_fmt:
                        continue
                    alt_tt = float(sub[sub["format"] == alt_fmt]["t_t_ms"].iloc[0])
                    alt_e2e_reps = piv_cpu[alt_fmt].to_numpy() + alt_tt
                    diffs = alt_e2e_reps - best_e2e_reps
                    boot_d = [np.median(rng_tie.choice(diffs, size=len(diffs), replace=True)) for _ in range(10000)]
                    d_lo, d_hi = np.percentile(boot_d, [2.5, 97.5])
                    if d_lo <= 0.0 <= d_hi:
                        paired_tied_fmts.append(str(alt_fmt))

            is_tie = len(paired_tied_fmts) > 1
            pref_label = f"Tie ({'/'.join(paired_tied_fmts)})" if is_tie else str(best_row["format"])

            gain_pct = ((json_row["mean_t_e2e_ms"] - best_row["mean_t_e2e_ms"]) / json_row["mean_t_e2e_ms"]) * 100.0
            net_saved = json_row["t_t_ms"] - best_row["t_t_ms"]
            cpu_over = (best_row["mean_t_ser_total_ms"] + best_row["mean_t_deser_total_ms"]) - (json_row["mean_t_ser_total_ms"] + json_row["mean_t_deser_total_ms"])
            if best_row["format"] == "json":
                regime = "baseline_optimal"
            elif abs(net_saved) > abs(cpu_over) * 2:
                regime = "network_bound"
            elif abs(cpu_over) > abs(net_saved) * 2:
                regime = "cpu_bound"
            else:
                regime = "balanced"
            dm_rows.append({
                "Workload_Tier": tier,
                "Raw_KB": float(json_row["raw_kb"]),
                "Network": net,
                "Best_Format": pref_label,
                "Is_Tie": is_tie,
                "Overlapping_CI_Tied_Formats": "/".join(overlap_fmts),
                "Best_E2E_ms": round(float(best_row["mean_t_e2e_ms"]), 4),
                "CI95_Best_ms": f"[{round(float(best_row['ci95_lo_ms']), 4)}, {round(float(best_row['ci95_hi_ms']), 4)}]" if "ci95_lo_ms" in sub.columns else "",
                "JSON_E2E_ms": round(float(json_row["mean_t_e2e_ms"]), 4),
                "Gain_vs_JSON_Pct": round(float(gain_pct), 2),
                "Regime": regime,
            })
    df_dm = pd.DataFrame(dm_rows)
    df_dm.to_csv(OUT_TABLES / "table_07_decision_matrix_scaling.csv", index=False)
    save_md_table(df_dm, OUT_TABLES / "table_07_decision_matrix_scaling.md", "Table 7: Context-Aware Format Selection Decision Matrix Across Workload & Network Conditions")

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
        {"Category": "Runtime", "Variable": "Repetitions / Warmup", "Values": "Exp A: 5 (+1); Exp B T1-T7: 50 (+5, pinned); Sweep: 20 (+3)"},
    ]
    df_t2 = pd.DataFrame(t2_rows)
    df_t2.to_csv(OUT_TABLES / "table_02_experimental_variables.csv", index=False)
    save_md_table(df_t2, OUT_TABLES / "table_02_experimental_variables.md", "Table 2: Experimental Variables and Network Profiles")

    n_fmts = len(active_formats)
    t3_rows = [
        {"Experiment": "Exp A: 100-Dataset Matrix", "Formats": n_fmts, "Datasets_or_Tiers": 100, "Networks": 4, "Repetitions": 5, "Physical_Runs": 100 * n_fmts * 5, "Modelled_Evaluations": 100 * n_fmts * 4 * 5, "Total_Runs": 100 * n_fmts * 4 * 5},
        {"Experiment": "Exp A2: HTTP /data Verification", "Formats": n_fmts, "Datasets_or_Tiers": 100, "Networks": 1, "Repetitions": 1, "Physical_Runs": 100 * n_fmts, "Modelled_Evaluations": 0, "Total_Runs": 100 * n_fmts},
        {"Experiment": "Exp B: Unified Scaling (T1-T7)", "Formats": n_fmts, "Datasets_or_Tiers": 7, "Networks": 4, "Repetitions": 50, "Physical_Runs": 7 * n_fmts * 50, "Modelled_Evaluations": 7 * n_fmts * 4 * 50, "Total_Runs": 7 * n_fmts * 4 * 50},
        {"Experiment": "Exp B-Sweep: GZIP/Zstd Levels", "Formats": 7, "Datasets_or_Tiers": 3, "Networks": 1, "Repetitions": 20, "Physical_Runs": 3 * 7 * 20, "Modelled_Evaluations": 0, "Total_Runs": 3 * 7 * 20},
        {"Experiment": "Exp C: CPU & Memory Profiling", "Formats": n_fmts, "Datasets_or_Tiers": 3, "Networks": 1, "Repetitions": 1, "Physical_Runs": 3 * n_fmts, "Modelled_Evaluations": 0, "Total_Runs": 3 * n_fmts},
    ]
    df_t3 = pd.DataFrame(t3_rows)
    df_t3.to_csv(OUT_TABLES / "table_03_experimental_matrix.csv", index=False)
    df_t3.to_csv(OUT_STATS / "execution_counts_reconciliation.csv", index=False)
    save_md_table(df_t3, OUT_TABLES / "table_03_experimental_matrix.md", "Table 3: Experimental Matrix Summary")

    print("[+] Statistical analysis complete!")
    print("\n--- Hypothesis Tests (Wilcoxon p-value & % change) ---")
    for _, r in df_hyp.iterrows():
        print(f"  {r['condition']:18s} | {r['metric']:26s} | {r['baseline_a']} vs {r['alternative_b']:11s} | {r['pct_change_b_vs_a']:+7.2f}% | p={r['wilcoxon_p_value']}")
    print("\n--- 100-Dataset Winner Tally ---")
    print(df_tally[["Network", "JSON_Wins", "GZIP_JSON_Wins", "MessagePack_Wins", "MessagePack_GZIP_Wins", "Orjson_Wins", "Zstd_JSON_Wins"]].to_string(index=False))


if __name__ == "__main__":
    run_analysis()
