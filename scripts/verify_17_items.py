import pandas as pd
import numpy as np

df_cells = pd.read_csv("research_experiment_outputs/experimental_results/exp_a_100_datasets_cell_means.csv")
df_sc = pd.read_csv("research_experiment_outputs/experimental_results/exp_b_workload_scaling.csv")
df_res = pd.read_csv("research_experiment_outputs/experimental_results/exp_c_resource_profiling.csv")
df_hyp = pd.read_csv("research_experiment_outputs/statistical_reports/hypothesis_tests_paired_100_datasets.csv")

print("=== ITEM 2: MessagePack reduction range across 100 datasets ===")
fast = df_cells[df_cells["network_profile"] == "FAST"]
mp_fast = fast[fast["format"] == "messagepack"]
gz_fast = fast[fast["format"] == "json_gzip"]
print(f"MP reduction_pct: min={mp_fast['reduction_pct'].min():.2f}%, max={mp_fast['reduction_pct'].max():.2f}%")
print(f"GZIP reduction_pct: min={gz_fast['reduction_pct'].min():.2f}%, max={gz_fast['reduction_pct'].max():.2f}%")

print("\n=== ITEM 3 & 4: FAST compute share % and CPU overhead ===")
for fmt in ["json", "messagepack", "json_gzip"]:
    sub = fast[fast["format"] == fmt]
    cpu = (sub["mean_t_ser_total_ms"] + sub["mean_t_deser_total_ms"]).mean()
    e2e = sub["mean_t_e2e_ms"].mean()
    share = (cpu / e2e) * 100.0
    print(f"{fmt:12s}: mean_CPU={cpu:.4f} ms, mean_E2E={e2e:.4f} ms, compute_share={share:.2f}%")

print("\n=== ITEM 7: T7 (2000 rec) inspection ===")
t7 = df_sc[(df_sc["tier"] == "T7_2000rec") & (df_sc["network_profile"] == "FAST")]
print(t7[["format", "wire_bytes", "mean_t_s_ms", "mean_t_c_ms", "mean_t_ser_total_ms", "mean_t_dc_ms", "mean_t_d_ms", "mean_t_deser_total_ms", "mean_t_e2e_ms", "std_t_e2e_ms"]].to_string(index=False))

print("\n=== ITEM 10: Cohen's d and CIs from hypothesis_tests_paired_100_datasets.csv ===")
print(df_hyp[["condition", "metric", "baseline_a", "alternative_b", "pct_change_b_vs_a", "cohens_d", "wilcoxon_p_value"]].to_string(index=False))

print("\n=== ITEM 11: Exp C raw CPU & wall-clock times ===")
print(df_res[["workload_tier", "format", "cpu_loops", "cpu_time_per_roundtrip_ms", "wall_time_per_roundtrip_ms", "max_peak_heap_kb"]].to_string(index=False))

print("\n=== ITEM 13: Which dataset did JSON win on FAST? ===")
piv_fast = fast.pivot(index="dataset_id", columns="format", values="mean_t_e2e_ms")
json_wins = piv_fast[piv_fast["json"] < piv_fast["messagepack"]]
print(json_wins)

print("\n=== ITEM 15: Table V (25, 50, 125, 250, 500, 2000 rec) gains vs JSON ===")
for t in ["T1_5rec", "T2_25rec", "T3_50rec", "T4_125rec", "T5_250rec", "T6_500rec", "T7_2000rec"]:
    for n in ["FAST", "MODERATE", "SLOW", "VERY_SLOW"]:
        sub = df_sc[(df_sc["tier"] == t) & (df_sc["network_profile"] == n)]
        best = sub.loc[sub["mean_t_e2e_ms"].idxmin()]
        j_e2e = sub[sub["format"] == "json"]["mean_t_e2e_ms"].values[0]
        gain = ((j_e2e - best["mean_t_e2e_ms"]) / j_e2e) * 100.0
        print(f"{t:10s} | {n:9s} | {best['format']:11s} | -{gain:.2f}%")

print("\n=== ITEM 16: GZIP vs JSON E2E gain across networks (Exp A) ===")
for n in ["FAST", "MODERATE", "SLOW", "VERY_SLOW"]:
    sub = df_cells[df_cells["network_profile"] == n]
    j = sub[sub["format"] == "json"]["mean_t_e2e_ms"].mean()
    g = sub[sub["format"] == "json_gzip"]["mean_t_e2e_ms"].mean()
    gain = ((j - g) / j) * 100.0
    print(f"{n:9s}: JSON={j:.4f} ms, GZIP={g:.4f} ms, GZIP gain vs JSON={gain:+.2f}%")
