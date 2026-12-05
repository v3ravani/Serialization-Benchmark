import numpy as np
import pandas as pd
from scipy import stats
import math

df_cells = pd.read_csv("research_experiment_outputs/experimental_results/exp_a_100_datasets_cell_means.csv")
df_sc = pd.read_csv("research_experiment_outputs/experimental_results/exp_b_workload_scaling.csv")
df_t7 = pd.read_csv("research_experiment_outputs/experimental_results/exp_b_t7_raw_reps.csv")
df_res = pd.read_csv("research_experiment_outputs/experimental_results/exp_c_resource_profiling.csv")
df_be = pd.read_csv("research_experiment_outputs/statistical_reports/breakeven_bandwidth_analysis.csv")

print("=== ITEM 1 & 10: T6 and T7 wire sizes & reductions ===")
for t in ["T6_500rec", "T7_2000rec"]:
    sub = df_sc[(df_sc["tier"] == t) & (df_sc["network_profile"] == "FAST")]
    j_b = int(sub[sub["format"] == "json"]["wire_bytes"].iloc[0])
    g_b = int(sub[sub["format"] == "json_gzip"]["wire_bytes"].iloc[0])
    m_b = int(sub[sub["format"] == "messagepack"]["wire_bytes"].iloc[0])
    print(f"{t}: JSON={j_b} B, GZIP={g_b} B (red={(1-g_b/j_b)*100:.2f}%), MP={m_b} B (red={(1-m_b/j_b)*100:.2f}%)")

print("\n=== ITEM 2: Break-Even Bandwidths across T1-T7 ===")
print(df_be[["tier", "record_count", "pair", "size_saved_bytes", "extra_cpu_ms", "breakeven_bandwidth_mbps", "status"]].to_string(index=False))

print("\n=== ITEM 3 & 4: Scaling Gains vs JSON (T1-T7) ===")
for t in ["T1_5rec", "T2_25rec", "T3_50rec", "T4_125rec", "T5_250rec", "T6_500rec", "T7_2000rec"]:
    for n in ["FAST", "MODERATE", "SLOW", "VERY_SLOW"]:
        sub = df_sc[(df_sc["tier"] == t) & (df_sc["network_profile"] == n)]
        best = sub.loc[sub["mean_t_e2e_ms"].idxmin()]
        j_e2e = sub[sub["format"] == "json"]["mean_t_e2e_ms"].values[0]
        gain = ((j_e2e - best["mean_t_e2e_ms"]) / j_e2e) * 100.0
        print(f"{t:10s} | {n:9s} | {best['format']:11s} | -{gain:.2f}%")

print("\n=== ITEM 7: T6 (Exp B) vs Tier-500 (Exp C) ===")
t6 = df_sc[(df_sc["tier"] == "T6_500rec") & (df_sc["network_profile"] == "FAST")]
print("Exp B T6_500rec (20 reps, GC enabled):")
print(t6[["format", "mean_t_s_ms", "mean_t_c_ms", "mean_t_ser_total_ms", "mean_t_dc_ms", "mean_t_d_ms", "mean_t_deser_total_ms"]].to_string(index=False))
for fmt in ["json", "json_gzip", "messagepack"]:
    r = t6[t6["format"] == fmt].iloc[0]
    print(f"  T6 {fmt:12s} T_CPU = {r['mean_t_ser_total_ms'] + r['mean_t_deser_total_ms']:.4f} ms")
print("\nExp C Tier-500 (10 loops, wall-clock & heap):")
print(df_res[df_res["record_count"] == 500][["format", "cpu_time_per_roundtrip_ms", "wall_time_per_roundtrip_ms", "ser_peak_heap_kb", "deser_peak_heap_kb", "max_peak_heap_kb"]].to_string(index=False))

print("\n=== ITEM 8: Bootstrap 95% CIs (10,000 resamples) for T7 Medians ===")
rng = np.random.default_rng(42)
for fmt in ["json", "json_gzip", "messagepack"]:
    arr = df_t7[df_t7["format"] == fmt]["t_cpu_ms"].to_numpy()
    med = np.median(arr)
    q1, q3 = np.percentile(arr, [25, 75])
    boot_meds = [np.median(rng.choice(arr, size=len(arr), replace=True)) for _ in range(10000)]
    ci_lo, ci_hi = np.percentile(boot_meds, [2.5, 97.5])
    print(f"T7 {fmt:12s}: median={med:.4f} ms, IQR={q3-q1:.4f} ms, Bootstrap 95% CI=[{ci_lo:.4f}, {ci_hi:.4f}] ms")

print("\n=== ITEM 9: Exp C All Tiers Heap ===")
print(df_res[["workload_tier", "format", "ser_peak_heap_kb", "deser_peak_heap_kb", "max_peak_heap_kb", "wall_time_per_roundtrip_ms"]].to_string(index=False))

print("\n=== STEP 3: Table IV Full Recompute ===")
for net, bw, lat in [("FAST", 1000.0, 1.0), ("MODERATE", 100.0, 15.0), ("SLOW", 10.0, 50.0), ("VERY_SLOW", 1.0, 150.0)]:
    sub = df_cells[df_cells["network_profile"] == net]
    for fmt in ["json", "json_gzip", "messagepack"]:
        fsub = sub[sub["format"] == fmt]
        wb = fsub["wire_bytes"].to_numpy()
        tt_recomp = lat + (wb * 8.0 / (bw * 1e6)) * 1000.0
        e2e_recomp = fsub["mean_t_ser_total_ms"].to_numpy() + fsub["mean_t_deser_total_ms"].to_numpy() + tt_recomp
        mean_e2e = np.mean(e2e_recomp)
        sd_e2e = np.std(e2e_recomp, ddof=1)
        t_crit = stats.t.ppf(0.975, df=len(e2e_recomp)-1)
        margin = t_crit * (sd_e2e / math.sqrt(len(e2e_recomp)))
        tput = ((fsub["raw_bytes"].to_numpy() / 1024.0) / (e2e_recomp / 1000.0)).mean()
        print(f"{net:9s} | {fmt:11s} | Wire={wb.mean():6.1f} | Red={fsub['reduction_pct'].mean():5.2f}% | Tt={tt_recomp.mean():8.4f} | E2E={mean_e2e:8.4f} | SD={sd_e2e:6.4f} | CI=[{mean_e2e-margin:8.4f}, {mean_e2e+margin:8.4f}] | Tput={tput:7.2f}")
