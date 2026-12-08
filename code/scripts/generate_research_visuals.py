"""
Publication-Quality (300 DPI) Research Visuals Generator.
Uses actual experimental CSVs and dataset files to generate:
  - graphs_and_charts/ (11 data figures)
  - schematics_and_diagrams/ (4 architecture & methodology diagrams)
  - maps_and_network_diagrams/ (1 network topology & parameter map)
  - illustrations_and_images/ (1 byte-level wire format illustration from actual data)
"""

import gzip
import json
import shutil
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import msgpack
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.network.profiles import PROFILES

OUT_ROOT = PROJECT_ROOT.parent / "research-paper" / "research_experiment_outputs"
OUT_EXP = OUT_ROOT / "experimental_results"
OUT_DS = OUT_ROOT / "dataset_analysis"
OUT_GRAPHS = OUT_ROOT / "graphs_and_charts"
OUT_SCHEM = OUT_ROOT / "schematics_and_diagrams"
OUT_MAPS = OUT_ROOT / "maps_and_network_diagrams"
OUT_ILLUS = OUT_ROOT / "illustrations_and_images"

DPI = 300

# Consistent academic color palette
COLORS = {
    "json": "#2563EB",            # Royal Blue
    "json_orjson": "#0EA5E9",     # Sky Blue
    "messagepack": "#D97706",     # Amber Orange
    "json_gzip": "#059669",       # Emerald Green
    "messagepack_gzip": "#7C3AED",# Violet
    "json_zstd": "#0D9488",       # Teal
}
LABELS = {
    "json": "JSON",
    "json_orjson": "orjson",
    "messagepack": "MessagePack",
    "json_gzip": "GZIP-JSON",
    "messagepack_gzip": "MP+GZIP",
    "json_zstd": "Zstd-JSON",
}
PLOT_ORDER = ["json", "json_orjson", "messagepack", "json_gzip", "messagepack_gzip", "json_zstd"]

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans", "Arial"],
    "font.size": 10,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.labelsize": 10.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "grid.linestyle": "--",
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


def generate_graphs(df_ds, df_cells, df_scaling, df_res):
    OUT_GRAPHS.mkdir(parents=True, exist_ok=True)

    # ── Fig 5: Dataset Size & Entropy Distribution (100 datasets) ────────────
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.5), dpi=DPI)
    sizes_kb = df_ds["raw_size_bytes"] / 1024.0
    ax1.hist(sizes_kb, bins=15, color="#3B82F6", edgecolor="white", alpha=0.85)
    ax1.axvline(sizes_kb.mean(), color="#DC2626", linestyle="--", linewidth=1.8, label=f"Mean: {sizes_kb.mean():.2f} KB")
    ax1.axvline(sizes_kb.median(), color="#10B981", linestyle=":", linewidth=1.8, label=f"Median: {sizes_kb.median():.2f} KB")
    ax1.set_title("Dataset Size Distribution (n = 100 Datasets)")
    ax1.set_xlabel("Raw JSON Payload Size (KB)")
    ax1.set_ylabel("Number of Datasets")
    ax1.legend(frameon=True)

    ent = df_ds["shannon_entropy_bpb"]
    ax2.hist(ent, bins=15, color="#8B5CF6", edgecolor="white", alpha=0.85)
    ax2.axvline(ent.mean(), color="#DC2626", linestyle="--", linewidth=1.8, label=f"Mean: {ent.mean():.3f} bpb")
    ax2.set_title("Shannon Entropy Distribution (n = 100 Datasets)")
    ax2.set_xlabel("Shannon Entropy (bits / byte)")
    ax2.set_ylabel("Number of Datasets")
    ax2.legend(frameon=True)
    fig.tight_layout()
    fig.savefig(OUT_GRAPHS / "fig_05_dataset_size_distribution.png", dpi=DPI, bbox_inches="tight")
    plt.close(fig)

    # ── Fig 6: Payload Size vs Workload Size (Scaling) ───────────────────────
    sc_fast = df_scaling[df_scaling["network_profile"] == "FAST"].copy()
    active_fmts = [f for f in PLOT_ORDER if f in sc_fast["format"].unique()]
    fig, ax = plt.subplots(figsize=(8.4, 5), dpi=DPI)
    for fmt in active_fmts:
        sub = sc_fast[sc_fast["format"] == fmt].sort_values("record_count")
        ax.plot(sub["record_count"], sub["wire_kb"], marker="o", linewidth=2.0, color=COLORS[fmt], label=LABELS[fmt])
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_title("Serialized Wire Size vs. Workload Size (Log-Log Scale)")
    ax.set_xlabel("Workload Size (Number of Records, log scale)")
    ax.set_ylabel("Serialized Wire Size (KB, log scale)")
    ax.set_xticks([5, 25, 50, 125, 250, 500, 2000])
    ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.legend(frameon=True)
    fig.tight_layout()
    fig.savefig(OUT_GRAPHS / "fig_06_payload_size_vs_workload.png", dpi=DPI, bbox_inches="tight")
    plt.close(fig)

    # ── Fig 7: Serialization Latency (Scaling + 100-Dataset Boxplot) ─────────
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 4.8), dpi=DPI)
    for fmt in active_fmts:
        sub = sc_fast[sc_fast["format"] == fmt].sort_values("record_count")
        ax1.plot(sub["record_count"], sub["mean_t_ser_total_ms"], marker="s", linewidth=2.0, color=COLORS[fmt], label=LABELS[fmt])
    ax1.set_xscale("log")
    ax1.set_yscale("log")
    ax1.set_title("Serialization Time (Ts + Tc) vs. Workload Size")
    ax1.set_xlabel("Records (log scale)")
    ax1.set_ylabel("Serialization Time (ms, log scale)")
    ax1.set_xticks([5, 25, 50, 125, 250, 500, 2000])
    ax1.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax1.legend(frameon=True, fontsize=8.5)

    fast_cells = df_cells[df_cells["network_profile"] == "FAST"]
    box_data = [fast_cells[fast_cells["format"] == f]["mean_t_ser_total_ms"].values for f in active_fmts]
    bp = ax2.boxplot(box_data, tick_labels=[LABELS[f] for f in active_fmts], patch_artist=True, showfliers=True)
    for patch, f in zip(bp["boxes"], active_fmts):
        patch.set_facecolor(COLORS[f])
        patch.set_alpha(0.75)
    ax2.tick_params(axis="x", labelsize=8.5)
    ax2.set_title("Serialization Time Distribution (n = 100 Datasets)")
    ax2.set_ylabel("Serialization Time (ms)")
    fig.tight_layout()
    fig.savefig(OUT_GRAPHS / "fig_07_serialization_latency.png", dpi=DPI, bbox_inches="tight")
    plt.close(fig)

    # ── Fig 8: Deserialization Latency (Scaling + 100-Dataset Boxplot) ───────
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8), dpi=DPI)
    for fmt in ["json", "messagepack", "json_gzip"]:
        sub = sc_fast[sc_fast["format"] == fmt].sort_values("record_count")
        ax1.plot(sub["record_count"], sub["mean_t_deser_total_ms"], marker="^", linewidth=2.2, color=COLORS[fmt], label=LABELS[fmt])
    ax1.set_xscale("log")
    ax1.set_yscale("log")
    ax1.set_title("Deserialization Time (Tdc + Td) vs. Workload Size")
    ax1.set_xlabel("Records (log scale)")
    ax1.set_ylabel("Deserialization Time (ms, log scale)")
    ax1.set_xticks([5, 25, 50, 125, 250, 500, 2000])
    ax1.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax1.legend(frameon=True)

    box_data_d = [fast_cells[fast_cells["format"] == f]["mean_t_deser_total_ms"].values for f in ["json", "messagepack", "json_gzip"]]
    bp2 = ax2.boxplot(box_data_d, tick_labels=[LABELS[f] for f in ["json", "messagepack", "json_gzip"]], patch_artist=True, showfliers=True)
    for patch, f in zip(bp2["boxes"], ["json", "messagepack", "json_gzip"]):
        patch.set_facecolor(COLORS[f])
        patch.set_alpha(0.75)
    ax2.set_title("Deserialization Time Distribution (n = 100 Datasets)")
    ax2.set_ylabel("Deserialization Time (ms)")
    fig.tight_layout()
    fig.savefig(OUT_GRAPHS / "fig_08_deserialization_latency.png", dpi=DPI, bbox_inches="tight")
    plt.close(fig)

    # ── Fig 9: Compression Ratio & Payload Reduction (n = 100 Datasets) ──────
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.6), dpi=DPI)
    fmts_comp = [f for f in ["json", "messagepack", "json_gzip", "messagepack_gzip", "json_zstd"] if f in active_fmts]
    red_means = [fast_cells[fast_cells["format"] == f]["reduction_pct"].mean() for f in fmts_comp]
    red_stds = [fast_cells[fast_cells["format"] == f]["reduction_pct"].std() for f in fmts_comp]
    bars = ax1.bar([LABELS[f] for f in fmts_comp], red_means, yerr=red_stds, capsize=5, color=[COLORS[f] for f in fmts_comp], alpha=0.88)
    for b, val, err in zip(bars, red_means, red_stds):
        ax1.text(b.get_x() + b.get_width()/2, val + err + 2.2, f"{val:.2f}%", ha="center", fontweight="bold", fontsize=8.5)
    ax1.set_title("Mean Payload Size Reduction vs. JSON (n = 100)")
    ax1.set_ylabel("Payload Reduction (%)")
    ax1.tick_params(axis="x", labelsize=8.5)
    ax1.set_ylim(0, 84)

    # Scatter of raw bytes vs reduction % for compressed/binary formats
    for f in [x for x in ["json_gzip", "json_zstd", "messagepack_gzip", "messagepack"] if x in active_fmts]:
        sub = fast_cells[fast_cells["format"] == f]
        ax2.scatter(sub["raw_bytes"], sub["reduction_pct"], color=COLORS[f], alpha=0.7, s=24, label=LABELS[f])
    ax2.set_title("Payload Reduction (%) vs. Dataset Raw Size")
    ax2.set_xlabel("Original JSON Size (Bytes)")
    ax2.set_ylabel("Payload Reduction (%)")
    ax2.legend(frameon=True)
    fig.tight_layout()
    fig.savefig(OUT_GRAPHS / "fig_09_compression_ratio_and_reduction.png", dpi=DPI, bbox_inches="tight")
    plt.close(fig)

    # ── Fig 10: Transfer Time vs Network Profile ─────────────────────────────
    fig, ax = plt.subplots(figsize=(9, 5), dpi=DPI)
    nets = ["FAST", "MODERATE", "SLOW", "VERY_SLOW"]
    x = np.arange(len(nets))
    width = 0.25
    for idx, fmt in enumerate(["json", "messagepack", "json_gzip"]):
        means = [df_cells[(df_cells["network_profile"] == n) & (df_cells["format"] == fmt)]["t_t_ms"].mean() for n in nets]
        ax.bar(x + (idx - 1)*width, means, width, label=LABELS[fmt], color=COLORS[fmt], alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(["FAST\n(1000 Mbps, 1ms)", "MODERATE\n(100 Mbps, 15ms)", "SLOW\n(10 Mbps, 50ms)", "VERY_SLOW\n(1 Mbps, 150ms)"])
    ax.set_yscale("log")
    ax.set_title("Mean Network Transfer Time (Tt) Across Network Profiles (n = 100)")
    ax.set_ylabel("Transfer Time (ms, log scale)")
    ax.legend(frameon=True)
    fig.tight_layout()
    fig.savefig(OUT_GRAPHS / "fig_10_transfer_time_vs_bandwidth.png", dpi=DPI, bbox_inches="tight")
    plt.close(fig)

    # ── Fig 11: End-to-End Latency Breakdown by Network Profile ──────────────
    fig, axes = plt.subplots(2, 2, figsize=(13.2, 9.2), dpi=DPI)
    for ax, net in zip(axes.flat, nets):
        sub = df_cells[df_cells["network_profile"] == net]
        fmts_ord = active_fmts
        ts = np.array([sub[sub["format"] == f]["mean_t_s_ms"].mean() for f in fmts_ord])
        tc = np.array([sub[sub["format"] == f]["mean_t_c_ms"].mean() for f in fmts_ord])
        tt = np.array([sub[sub["format"] == f]["t_t_ms"].mean() for f in fmts_ord])
        tdc = np.array([sub[sub["format"] == f]["mean_t_dc_ms"].mean() for f in fmts_ord])
        td = np.array([sub[sub["format"] == f]["mean_t_d_ms"].mean() for f in fmts_ord])
        totals = ts + tc + tt + tdc + td

        x_pos = np.arange(len(fmts_ord))
        ax.bar(x_pos, ts + tc, label="Serialize + Compress (Ts+Tc)", color="#3B82F6")
        ax.bar(x_pos, tt, bottom=ts + tc, label="Network Transfer (Tt)", color="#94A3B8")
        ax.bar(x_pos, tdc + td, bottom=ts + tc + tt, label="Decompress + Deserialize (Tdc+Td)", color="#F59E0B")

        for xp, tot in zip(x_pos, totals):
            ax.text(xp, tot + totals.max()*0.02, f"{tot:.3f}", ha="center", fontweight="bold", fontsize=8.0)
        ax.set_xticks(x_pos)
        ax.set_xticklabels([LABELS[f] for f in fmts_ord], fontsize=8.0, rotation=15)
        ax.set_ylim(0, totals.max() * 1.15)
        ax.set_title(f"Profile: {net} ({int(PROFILES[net].bandwidth_mbps)} Mbps, {int(PROFILES[net].latency_ms)} ms)")
        ax.set_ylabel("Mean End-to-End Latency (ms)")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 0.96), frameon=True, fontsize=10)
    fig.suptitle("End-to-End Latency Component Breakdown Across 100 Datasets", fontsize=13.5, fontweight="bold", y=1.00)
    fig.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(OUT_GRAPHS / "fig_11_end_to_end_latency_by_network.png", dpi=DPI, bbox_inches="tight")
    plt.close(fig)

    # ── Fig 12: CPU Time & Peak Heap Memory Usage (RQ6) ──────────────────────
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8), dpi=DPI)
    tiers = ["Small (5 records)", "Medium (125 records)", "Large (500 records)"]
    x = np.arange(len(tiers))
    width = 0.25
    for idx, fmt in enumerate(["json", "messagepack", "json_gzip"]):
        cpu_vals = [df_res[(df_res["workload_tier"] == t) & (df_res["format"] == fmt)]["cpu_time_per_roundtrip_ms"].values[0] for t in tiers]
        heap_vals = [df_res[(df_res["workload_tier"] == t) & (df_res["format"] == fmt)]["max_peak_heap_kb"].values[0] for t in tiers]
        ax1.bar(x + (idx - 1)*width, cpu_vals, width, label=LABELS[fmt], color=COLORS[fmt])
        ax2.bar(x + (idx - 1)*width, heap_vals, width, label=LABELS[fmt], color=COLORS[fmt])

    ax1.set_xticks(x)
    ax1.set_xticklabels(["Small\n(5 rec)", "Medium\n(125 rec)", "Large\n(500 rec)"])
    ax1.set_yscale("log")
    ax1.set_title("CPU Time per Roundtrip (Serialize + Deserialize)")
    ax1.set_ylabel("CPU Time (ms, log scale)")
    ax1.legend(frameon=True)

    ax2.set_xticks(x)
    ax2.set_xticklabels(["Small\n(5 rec)", "Medium\n(125 rec)", "Large\n(500 rec)"])
    ax2.set_yscale("log")
    ax2.set_title("Peak Python Heap Memory Allocation (tracemalloc)")
    ax2.set_ylabel("Peak Heap Allocation (KB, log scale)")
    ax2.legend(frameon=True)
    fig.tight_layout()
    fig.savefig(OUT_GRAPHS / "fig_12_cpu_and_memory_usage.png", dpi=DPI, bbox_inches="tight")
    plt.close(fig)

    # ── Fig 13: Pareto Frontier (2x2 Grid for 2-Column Readability) ──────────
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 8.2), dpi=DPI)
    for ax, net in zip(axes.flat, nets):
        sub = df_cells[df_cells["network_profile"] == net]
        for fmt in active_fmts:
            fsub = sub[sub["format"] == fmt]
            ax.scatter(fsub["wire_bytes"], fsub["mean_t_e2e_ms"], color=COLORS[fmt], alpha=0.45, s=22, label=LABELS[fmt])
            ax.scatter([fsub["wire_bytes"].mean()], [fsub["mean_t_e2e_ms"].mean()], color=COLORS[fmt], edgecolor="black", s=140, marker="*", zorder=5)
        ax.set_title(f"{net} ({int(PROFILES[net].bandwidth_mbps)} Mbps, {int(PROFILES[net].latency_ms)} ms)", fontsize=11.5)
        ax.set_xlabel("Wire Size (Bytes)", fontsize=10.5)
        ax.set_ylabel("One-Way E2E Latency (ms)", fontsize=10.5)
    axes[0, 0].legend(frameon=True, fontsize=8.5, loc="upper right", ncol=2)
    fig.suptitle("Pareto Trade-Off: Wire Size vs. One-Way E2E Latency (Stars = 100-Dataset Means)", fontsize=13, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(OUT_GRAPHS / "fig_13_pareto_payload_vs_latency.png", dpi=DPI, bbox_inches="tight")
    plt.close(fig)

    # ── Fig 14: Format Selection Heatmap (Workload Tier x Network) ───────────
    tiers_ord = ["T1_5rec", "T2_25rec", "T3_50rec", "T4_125rec", "T5_250rec", "T6_500rec", "T7_2000rec"]
    tier_labels = ["5 rec (4.3 KiB)", "25 rec (22.9 KiB)", "50 rec (45.6 KiB)", "125 rec (113.0 KiB)", "250 rec (228.1 KiB)", "500 rec (458.6 KiB)", "2000 rec (1,834 KiB)"]
    df_dm = pd.read_csv(PROJECT_ROOT.parent / "research-paper" / "research_paper" / "tables" / "table_07_decision_matrix_scaling.csv")
    pref_col = "Preferred_Format_or_Tie_Set" if "Preferred_Format_or_Tie_Set" in df_dm.columns else "Best_Format"
    display_to_key = {
        "JSON": "json",
        "orjson": "json_orjson",
        "MessagePack": "messagepack",
        "GZIP-JSON": "json_gzip",
        "MessagePack+GZIP": "messagepack_gzip",
        "MP+GZIP": "messagepack_gzip",
        "Zstd-JSON": "json_zstd",
    }
    tie_idx = len(active_fmts)
    fmt_code_map = {f: idx for idx, f in enumerate(active_fmts)}

    mat_code = np.zeros((len(tiers_ord), len(nets)))
    annot_text = [["" for _ in nets] for _ in tiers_ord]

    for i, t in enumerate(tiers_ord):
        for j, n in enumerate(nets):
            row_dm = df_dm[(df_dm["Workload_Tier"] == t) & (df_dm["Network"] == n)].iloc[0]
            sub = df_scaling[(df_scaling["tier"] == t) & (df_scaling["network_profile"] == n)]
            best = sub.loc[sub["mean_t_e2e_ms"].idxmin()]
            gain = float(row_dm["Gain_vs_JSON_Pct"])
            pref_raw = str(row_dm[pref_col]).strip()
            is_tie = str(row_dm["Is_Tie"]).strip().lower() == "true"
            if is_tie:
                mat_code[i, j] = tie_idx
                inner = pref_raw[5:-1] if pref_raw.startswith("Tie (") and pref_raw.endswith(")") else pref_raw
                sep = "," if "," in inner else "/"
                tied_raw = [part.strip() for part in inner.split(sep) if part.strip()]
                short_tied = "/".join(LABELS.get(display_to_key.get(x, x), x) for x in tied_raw[:2])
                annot_text[i][j] = f"TIE: {short_tied}\n(-{gain:.1f}% vs JSON)"
            else:
                fmt_key = display_to_key.get(pref_raw, best["format"])
                if fmt_key not in fmt_code_map:
                    fmt_key = best["format"]
                mat_code[i, j] = fmt_code_map[fmt_key]
                annot_text[i][j] = f"{LABELS[fmt_key]}\n(-{gain:.1f}% vs JSON)"

    fig, ax = plt.subplots(figsize=(10.5, 6.4), dpi=DPI)
    cmap = matplotlib.colors.ListedColormap([COLORS[f] for f in active_fmts] + ["#64748B"])
    ax.imshow(mat_code, cmap=cmap, aspect="auto", alpha=0.86, vmin=0, vmax=tie_idx)
    ax.set_xticks(np.arange(len(nets)))
    ax.set_xticklabels(["FAST\n(1000 Mbps)", "MODERATE\n(100 Mbps)", "SLOW\n(10 Mbps)", "VERY_SLOW\n(1 Mbps)"], fontweight="bold", fontsize=10.5)
    ax.set_yticks(np.arange(len(tiers_ord)))
    ax.set_yticklabels(tier_labels, fontweight="bold", fontsize=10.5)
    ax.grid(False)

    for i in range(len(tiers_ord)):
        for j in range(len(nets)):
            ax.text(j, i, annot_text[i][j], ha="center", va="center", color="white", fontweight="bold", fontsize=9.0)

    ax.set_title("Context-Aware Optimal Format Selection Heatmap (50-Rep Medians, 95% CI Tie-Aware)", pad=14, fontsize=12.0)
    fig.tight_layout()
    fig.savefig(OUT_GRAPHS / "fig_14_format_selection_heatmap.png", dpi=DPI, bbox_inches="tight")
    plt.close(fig)

    # ── Fig 15: Break-Even Bandwidth Crossover Analysis ──────────────────────
    df_be = pd.read_csv(PROJECT_ROOT.parent / "research-paper" / "research_paper" / "tables" / "table_05_breakeven_analysis.csv")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2), dpi=DPI)
    bw_grid = np.logspace(np.log10(0.5), np.log10(1000.0), 400)

    for ax, tier_id, title_str in [
        (ax1, "T1_5rec", "Small Workload (5 Records, 4.3 KiB)"),
        (ax2, "T6_500rec", "Large Workload (500 Records, 458.6 KiB)"),
    ]:
        t_sub = sc_fast[sc_fast["tier"] == tier_id]
        for fmt in active_fmts:
            row = t_sub[t_sub["format"] == fmt].iloc[0]
            cpu_ms = row["mean_t_ser_total_ms"] + row["mean_t_deser_total_ms"]
            wire_b = row["wire_bytes"]
            tx_ms = (wire_b / ((bw_grid * 1_000_000.0) / 8.0)) * 1000.0
            tot_ms = cpu_ms + tx_ms
            ax.plot(bw_grid, tot_ms, linewidth=2.1, color=COLORS[fmt], label=LABELS[fmt])

        pair_col = "pair_id" if "pair_id" in df_be.columns else "pair"
        mp_gz_vals = df_be[(df_be["tier"] == tier_id) & (df_be[pair_col] == "messagepack_vs_json_gzip")]["breakeven_bandwidth_mbps"].values
        j_gz_vals = df_be[(df_be["tier"] == tier_id) & (df_be[pair_col] == "json_vs_json_gzip")]["breakeven_bandwidth_mbps"].values
        be_mp_gz = mp_gz_vals[0] if len(mp_gz_vals) > 0 else np.nan
        be_j_gz = j_gz_vals[0] if len(j_gz_vals) > 0 else np.nan
        y_top = ax.get_ylim()[1]
        if pd.notna(be_mp_gz) and be_mp_gz > 0:
            ax.axvline(be_mp_gz, color="#D97706", linestyle="--", linewidth=1.4, alpha=0.8)
            ax.text(be_mp_gz * 0.92, y_top * 0.45, f"MP=GZIP\n{be_mp_gz:.1f} Mbps", rotation=90, va="center", ha="right", fontsize=8.5, fontweight="bold", color="#92400E")
        if pd.notna(be_j_gz) and be_j_gz > 0:
            ax.axvline(be_j_gz, color="#2563EB", linestyle=":", linewidth=1.4, alpha=0.8)
            ax.text(be_j_gz * 1.08, y_top * 0.45, f"JSON=GZIP\n{be_j_gz:.1f} Mbps", rotation=90, va="center", ha="left", fontsize=8.5, fontweight="bold", color="#1E40AF")

        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_title(f"Bandwidth Crossover: {title_str}", fontsize=11.5)
        ax.set_xlabel("Network Bandwidth (Mbps, log scale)", fontsize=10.5)
        ax.set_ylabel("Compute + Transmission Time (ms, log scale)", fontsize=10.5)
        ax.legend(frameon=True, fontsize=8.5, ncol=2)

    fig.tight_layout()
    fig.savefig(OUT_GRAPHS / "fig_15_breakeven_crossover_analysis.png", dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    print("[+] Generated all 11 figures in graphs_and_charts/ at 300 DPI.")


def draw_box(ax, x, y, w, h, text, fc="#EFF6FF", ec="#2563EB", tc="#0F172A", fontsize=9.5):
    box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.02",
                         facecolor=fc, edgecolor=ec, linewidth=1.6)
    ax.add_patch(box)
    ax.text(x + w/2, y + h/2, text, ha="center", va="center", color=tc, fontsize=fontsize, fontweight="bold")


def draw_arrow(ax, x1, y1, x2, y2, color="#475569"):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops={"arrowstyle": "-|>", "color": color, "lw": 1.6, "mutation_scale": 13})


def generate_schematics():
    OUT_SCHEM.mkdir(parents=True, exist_ok=True)

    # ── Fig 1: Research Problem Pipeline ─────────────────────────────────────
    fig, ax = plt.subplots(figsize=(9, 6.5), dpi=DPI)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    draw_box(ax, 0.35, 0.87, 0.3, 0.08, "Input Application Data\n(100 Datasets, 500 Records)", fc="#F1F5F9", ec="#475569")
    draw_arrow(ax, 0.5, 0.87, 0.5, 0.79)
    draw_box(ax, 0.33, 0.70, 0.34, 0.08, "Serialization Choice", fc="#FEF3C7", ec="#D97706")

    draw_arrow(ax, 0.42, 0.70, 0.20, 0.60)
    draw_arrow(ax, 0.50, 0.70, 0.50, 0.60)
    draw_arrow(ax, 0.58, 0.70, 0.80, 0.60)

    draw_box(ax, 0.07, 0.50, 0.26, 0.09, "JSON\n(Text, No Compression)", fc="#DBEAFE", ec="#2563EB")
    draw_box(ax, 0.37, 0.50, 0.26, 0.09, "GZIP + JSON\n(Compressed Text)", fc="#D1FAE5", ec="#059669")
    draw_box(ax, 0.67, 0.50, 0.26, 0.09, "MessagePack\n(Binary Encoding)", fc="#FEF3C7", ec="#D97706")

    draw_arrow(ax, 0.20, 0.50, 0.43, 0.40)
    draw_arrow(ax, 0.50, 0.50, 0.50, 0.40)
    draw_arrow(ax, 0.80, 0.50, 0.57, 0.40)

    draw_box(ax, 0.30, 0.31, 0.40, 0.08, "Network Transmission\n(FAST / MODERATE / SLOW / VERY_SLOW)", fc="#EDE9FE", ec="#7C3AED")
    draw_arrow(ax, 0.5, 0.31, 0.5, 0.23)
    draw_box(ax, 0.33, 0.14, 0.34, 0.08, "Decompression & Deserialization", fc="#FEE2E2", ec="#DC2626")
    draw_arrow(ax, 0.5, 0.14, 0.5, 0.08)
    draw_box(ax, 0.30, 0.01, 0.40, 0.06, "End-to-End Result & Optimal Format", fc="#ECFDF5", ec="#059669")
    ax.set_title("Figure 1: Context-Aware Serialization Research Problem", fontsize=13, fontweight="bold")
    fig.savefig(OUT_SCHEM / "fig_01_research_problem_pipeline.png", dpi=DPI, bbox_inches="tight")
    plt.close(fig)

    # ── Fig 2: Benchmark Framework Architecture (Compact 2-row horizontal) ────
    fig, ax = plt.subplots(figsize=(11, 4.2), dpi=DPI)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    top_row = [
        ("100 Datasets\n(batch_001..100)", "#F1F5F9", "#475569"),
        ("Workload\nGenerator", "#DBEAFE", "#2563EB"),
        ("Serialization\n(6 Formats)", "#D1FAE5", "#059669"),
        ("Analytic Network\nModel", "#EDE9FE", "#7C3AED"),
    ]
    bot_row = [
        ("Dashboard &\nHistory Store", "#ECFDF5", "#059669"),
        ("Statistical &\nBreak-Even Engine", "#E0E7FF", "#4338CA"),
        ("Metrics Collector\n(ns, tracemalloc)", "#FEE2E2", "#DC2626"),
        ("FastAPI Server\n(/data Deser.)", "#FEF3C7", "#D97706"),
    ]
    w, h = 0.19, 0.25
    xs = [0.03, 0.28, 0.53, 0.78]
    for idx, (lbl, fc, ec) in enumerate(top_row):
        draw_box(ax, xs[idx], 0.62, w, h, lbl, fc=fc, ec=ec, fontsize=9.5)
        if idx < 3:
            draw_arrow(ax, xs[idx] + w + 0.018, 0.745, xs[idx + 1] - 0.018, 0.745)
    # Turn down arrow from Analytic Network Model to FastAPI Server
    draw_arrow(ax, xs[3] + w/2, 0.60, xs[3] + w/2, 0.39)
    for idx, (lbl, fc, ec) in enumerate(bot_row):
        draw_box(ax, xs[idx], 0.12, w, h, lbl, fc=fc, ec=ec, fontsize=9.5)
        if idx < 3:
            draw_arrow(ax, xs[idx + 1] - 0.018, 0.245, xs[idx] + w + 0.018, 0.245)
    ax.set_title("Overall Benchmarking Framework Architecture", fontsize=13, fontweight="bold")
    fig.savefig(OUT_SCHEM / "fig_02_benchmark_framework_architecture.png", dpi=DPI, bbox_inches="tight")
    plt.close(fig)

    # ── Fig 3: Experimental Data Flow ────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(11, 4.5), dpi=DPI)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    flow = [
        ("100 Datasets\n(500 Records)", 0.02, 0.58),
        ("Workload\nPreparation", 0.21, 0.58),
        ("6,150 Format Runs\n1,680 Exp C Loops\n(+600 HTTP)", 0.40, 0.58),
        ("Schema & HTTP\nValidation", 0.59, 0.58),
        ("20,400 Modelled\nEvaluations", 0.78, 0.58),
        ("Wilcoxon & Effect\nSizes (Timing)", 0.65, 0.16),
        ("Analytic Break-Even\n& Pareto Models", 0.40, 0.16),
        ("Publication Tables\n& 300 DPI Graphs", 0.15, 0.16),
    ]
    for lbl, x, y in flow:
        draw_box(ax, x, y, 0.17, 0.22, lbl, fc="#F8FAFC", ec="#2563EB", fontsize=9)
    draw_arrow(ax, 0.19, 0.69, 0.21, 0.69)
    draw_arrow(ax, 0.38, 0.69, 0.40, 0.69)
    draw_arrow(ax, 0.57, 0.69, 0.59, 0.69)
    draw_arrow(ax, 0.76, 0.69, 0.78, 0.69)
    draw_arrow(ax, 0.86, 0.58, 0.74, 0.38)
    draw_arrow(ax, 0.65, 0.27, 0.57, 0.27)
    draw_arrow(ax, 0.40, 0.27, 0.32, 0.27)
    ax.set_title("Experimental Data Flow & Analysis Pipeline", fontsize=13, fontweight="bold")
    fig.savefig(OUT_SCHEM / "fig_03_experimental_dataflow.png", dpi=DPI, bbox_inches="tight")
    plt.close(fig)

    # ── Fig 4: End-to-End Timing Model ───────────────────────────────────────
    fig, ax = plt.subplots(figsize=(11, 3.8), dpi=DPI)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    phases = [
        ("Ts\nSerialize", "#DBEAFE", "#2563EB"),
        ("Tc\nCompress\n(GZIP only)", "#D1FAE5", "#059669"),
        ("Tt\nNetwork\nTransfer", "#EDE9FE", "#7C3AED"),
        ("Tdc\nDecompress\n(GZIP only)", "#FEF3C7", "#D97706"),
        ("Td\nDeserialize", "#FEE2E2", "#DC2626"),
    ]
    for idx, (lbl, fc, ec) in enumerate(phases):
        x = 0.03 + idx * 0.195
        draw_box(ax, x, 0.42, 0.16, 0.34, lbl, fc=fc, ec=ec, fontsize=9.5)
        if idx < len(phases) - 1:
            draw_arrow(ax, x + 0.16, 0.59, x + 0.195, 0.59)
    ax.text(0.5, 0.16, r"$T_{E2E} = T_s + T_c + T_t + T_{dc} + T_d$", ha="center", va="center", fontsize=15, fontweight="bold",
            bbox={"boxstyle": "round,pad=0.4", "facecolor": "#F8FAFC", "edgecolor": "#0F172A"})
    ax.set_title("Figure 4: End-to-End Communication Latency Model", fontsize=13, fontweight="bold")
    fig.savefig(OUT_SCHEM / "fig_04_end_to_end_timing_model.png", dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    print("[+] Generated all 4 diagrams in schematics_and_diagrams/ at 300 DPI.")


def generate_network_map(df_cells):
    OUT_MAPS.mkdir(parents=True, exist_ok=True)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5), dpi=DPI)

    # Left: Network Simulation Topology
    ax1.set_xlim(0, 1); ax1.set_ylim(0, 1); ax1.axis("off")
    draw_box(ax1, 0.04, 0.38, 0.25, 0.24, "Benchmark Client\n(Serialize + Time)", fc="#DBEAFE", ec="#2563EB")
    draw_box(ax1, 0.37, 0.35, 0.26, 0.30, "Network Profiles\n\nFAST: 1000 Mbps, 1ms\nMOD: 100 Mbps, 15ms\nSLOW: 10 Mbps, 50ms\nV.SLOW: 1 Mbps, 150ms", fc="#EDE9FE", ec="#7C3AED", fontsize=8.5)
    draw_box(ax1, 0.71, 0.38, 0.25, 0.24, "FastAPI Server\n(/data Ingestion)\nDecompress + Deser", fc="#D1FAE5", ec="#059669")
    draw_arrow(ax1, 0.29, 0.50, 0.37, 0.50)
    draw_arrow(ax1, 0.63, 0.50, 0.71, 0.50)
    ax1.set_title("Client-Server Network Emulation Topology", fontsize=12, fontweight="bold")

    # Right: Bandwidth vs Latency Map of the 4 Canonical Profiles & Winners
    bws = [1000.0, 100.0, 10.0, 1.0]
    lats = [1.0, 15.0, 50.0, 150.0]
    win_colors = [COLORS["messagepack"], COLORS["json_gzip"], COLORS["json_gzip"], COLORS["json_gzip"]]
    win_labels = ["FAST\n(MessagePack 100%)", "MODERATE\n(GZIP 70% / MP 30%)", "SLOW\n(GZIP 100%)", "VERY_SLOW\n(GZIP 100%)"]

    ax2.scatter(bws, lats, s=320, c=win_colors, edgecolor="black", linewidth=1.5, zorder=5)
    for b, l, lbl in zip(bws, lats, win_labels):
        offset_y = 12 if l < 100 else -25
        ax2.annotate(lbl, (b, l), xytext=(0, offset_y), textcoords="offset points", ha="center", fontweight="bold", fontsize=8.5)
    ax2.set_xscale("log")
    ax2.set_xlim(0.5, 2500)
    ax2.set_ylim(-20, 190)
    ax2.set_title("Network Parameter Map & Empirical Format Dominance (n=100)")
    ax2.set_xlabel("Bandwidth (Mbps, log scale)")
    ax2.set_ylabel("One-Way Latency (ms)")
    fig.tight_layout()
    fig.savefig(OUT_MAPS / "network_profiles_topology_and_parameter_map.png", dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    print("[+] Generated network map in maps_and_network_diagrams/ at 300 DPI.")


def generate_wire_illustration():
    OUT_ILLUS.mkdir(parents=True, exist_ok=True)
    # Use actual MOCK-00001 from batch_001.json
    with open(PROJECT_ROOT / "dataset-research" / "batches" / "batch_001.json", "r", encoding="utf-8") as f:
        rec = json.load(f)["records"][0]

    j_bytes = json.dumps(rec, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    g_bytes = gzip.compress(j_bytes, compresslevel=6)
    m_bytes = msgpack.packb(rec)

    fig, ax = plt.subplots(figsize=(11, 5.2), dpi=DPI)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")

    j_preview = j_bytes[:72].decode("utf-8") + "..."
    g_preview = " ".join(f"{b:02x}" for b in g_bytes[:22]) + " ..."
    m_preview = " ".join(f"{b:02x}" for b in m_bytes[:22]) + " ..."

    draw_box(ax, 0.03, 0.67, 0.94, 0.23,
             f"JSON (UTF-8 Text) — {len(j_bytes)} bytes (Baseline 100.0%)\n{j_preview}",
             fc="#DBEAFE", ec="#2563EB", fontsize=9)
    draw_box(ax, 0.03, 0.36, 0.94, 0.23,
             f"MessagePack (Binary Tagged Stream) — {len(m_bytes)} bytes ({(1 - len(m_bytes)/len(j_bytes))*100:.1f}% smaller)\nHex: {m_preview}",
             fc="#FEF3C7", ec="#D97706", fontsize=9)
    draw_box(ax, 0.03, 0.05, 0.94, 0.23,
             f"GZIP-JSON (DEFLATE + GZIP Header) — {len(g_bytes)} bytes ({(1 - len(g_bytes)/len(j_bytes))*100:.1f}% smaller)\nHex: {g_preview}",
             fc="#D1FAE5", ec="#059669", fontsize=9)

    ax.set_title("Actual Wire-Level Representation Comparison (Record: MOCK-00001)", fontsize=13, fontweight="bold")
    fig.savefig(OUT_ILLUS / "wire_payload_byte_structure_comparison.png", dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    print("[+] Generated wire format illustration in illustrations_and_images/ at 300 DPI.")


def main():
    df_ds = pd.read_csv(OUT_DS / "all_100_datasets_profile.csv")
    df_cells = pd.read_csv(OUT_EXP / "exp_a_100_datasets_cell_means.csv")
    df_scaling = pd.read_csv(OUT_EXP / "exp_b_workload_scaling.csv")
    df_res = pd.read_csv(OUT_EXP / "exp_c_resource_profiling.csv")

    generate_graphs(df_ds, df_cells, df_scaling, df_res)
    generate_schematics()
    generate_network_map(df_cells)
    generate_wire_illustration()

    # Sync paper figures directory
    paper_figs = PROJECT_ROOT.parent / "research-paper" / "research_paper" / "figures"
    paper_figs.mkdir(parents=True, exist_ok=True)
    copy_map = {
        OUT_SCHEM / "fig_02_benchmark_framework_architecture.png": paper_figs / "fig1_architecture.png",
        OUT_SCHEM / "fig_03_experimental_dataflow.png": paper_figs / "fig2_workflow.png",
        OUT_GRAPHS / "fig_06_payload_size_vs_workload.png": paper_figs / "fig3_payload_size.png",
        OUT_GRAPHS / "fig_07_serialization_latency.png": paper_figs / "fig4_ser_deser.png",
        OUT_GRAPHS / "fig_09_compression_ratio_and_reduction.png": paper_figs / "fig5_compression.png",
        OUT_GRAPHS / "fig_11_end_to_end_latency_by_network.png": paper_figs / "fig6_e2e_network.png",
        OUT_GRAPHS / "fig_14_format_selection_heatmap.png": paper_figs / "fig7_heatmap.png",
        OUT_GRAPHS / "fig_13_pareto_payload_vs_latency.png": paper_figs / "fig8_pareto.png",
        OUT_GRAPHS / "fig_15_breakeven_crossover_analysis.png": paper_figs / "fig9_breakeven.png",
    }
    for src, dst in copy_map.items():
        shutil.copy2(src, dst)
    print("[✓] All research visuals generated and synced to research_paper/figures/ at 300 DPI!")


if __name__ == "__main__":
    main()
