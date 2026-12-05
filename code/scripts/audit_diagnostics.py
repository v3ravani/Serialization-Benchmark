import pandas as pd

df_cells = pd.read_csv("research_experiment_outputs/experimental_results/exp_a_100_datasets_cell_means.csv")
df_sc = pd.read_csv("research_experiment_outputs/experimental_results/exp_b_workload_scaling.csv")
df_be = pd.read_csv("research_experiment_outputs/statistical_reports/breakeven_bandwidth_analysis.csv")

print("=== 1. MODERATE: Exp A batch_001 vs Exp B T1_5rec ===")
print("Exp A batch_001 (MODERATE):")
print(df_cells[(df_cells["dataset_id"]=="batch_001") & (df_cells["network_profile"]=="MODERATE")][["format","wire_bytes","mean_t_ser_total_ms","t_t_ms","mean_t_deser_total_ms","mean_t_e2e_ms"]].to_string(index=False))
print("\nExp B T1_5rec (MODERATE):")
print(df_sc[(df_sc["tier"]=="T1_5rec") & (df_sc["network_profile"]=="MODERATE")][["format","wire_bytes","mean_t_ser_total_ms","t_t_ms","mean_t_deser_total_ms","mean_t_e2e_ms"]].to_string(index=False))

print("\n=== 2. Exp B T1-T7 Break-Even Table (current 20-rep) ===")
print(df_be.to_string(index=False))

print("\n=== 3. Exp A 100-Dataset Payload Reductions (both definitions) ===")
fast = df_cells[df_cells["network_profile"]=="FAST"]
for fmt in ["json", "messagepack", "json_gzip"]:
    sub = fast[fast["format"]==fmt]
    mean_of_pcts = sub["reduction_pct"].mean()
    std_of_pcts = sub["reduction_pct"].std()
    ratio_of_means = (1.0 - sub["wire_bytes"].sum() / sub["raw_bytes"].sum()) * 100.0
    mw = sub["wire_bytes"].mean()
    print(f"{fmt:12s}: mean_of_pcts={mean_of_pcts:.4f}% (SD={std_of_pcts:.4f}%), ratio_of_means={ratio_of_means:.4f}%, mean_wire={mw:.2f}")

print("\n=== 4. Exp A 100-Dataset Break-Even (using 100-dataset mean CPU & Wire) ===")
j = fast[fast["format"]=="json"]
g = fast[fast["format"]=="json_gzip"]
m = fast[fast["format"]=="messagepack"]
for name, a, b in [("json_vs_json_gzip", j, g), ("messagepack_vs_json_gzip", m, g)]:
    s_saved = a["wire_bytes"].mean() - b["wire_bytes"].mean()
    cpu_a = (a["mean_t_ser_total_ms"] + a["mean_t_deser_total_ms"]).mean()
    cpu_b = (b["mean_t_ser_total_ms"] + b["mean_t_deser_total_ms"]).mean()
    extra_cpu = cpu_b - cpu_a
    b_be_mbps = (s_saved * 8.0) / (extra_cpu * 1000.0)
    print(f"{name:26s}: s_saved={s_saved:.2f} B, extra_cpu={extra_cpu:.4f} ms, B_BE={b_be_mbps:.2f} Mbps")
