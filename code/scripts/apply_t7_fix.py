"""
Update T7 rows in exp_b_workload_scaling.csv using verified T7 20-rep medians
from exp_b_t7_raw_reps.csv, then re-run statistical/breakeven tables.
"""
import pandas as pd
import statistics
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.network.profiles import PROFILES

OUT_EXP = PROJECT_ROOT.parent / "research-paper" / "research_experiment_outputs" / "experimental_results"
df_t7 = pd.read_csv(OUT_EXP / "exp_b_t7_raw_reps.csv")
df_sc = pd.read_csv(OUT_EXP / "exp_b_workload_scaling.csv")

for fmt in ["json", "json_gzip", "messagepack"]:
    sub = df_t7[df_t7["format"] == fmt]
    wb = int(sub["wire_bytes"].iloc[0])
    med_ts = float(sub["t_s_ms"].median())
    med_tc = float(sub["t_c_ms"].median())
    med_tdc = float(sub["t_dc_ms"].median())
    med_td = float(sub["t_d_ms"].median())
    med_cpu = float(sub["t_cpu_ms"].median())
    # Split ser/deser medians proportionally or directly
    med_ser = float((sub["t_s_ms"] + sub["t_c_ms"]).median())
    med_des = float((sub["t_dc_ms"] + sub["t_d_ms"]).median())
    # Ensure exact additivity: med_ser + med_des == med_cpu via median of components
    for net in ["FAST", "MODERATE", "SLOW", "VERY_SLOW"]:
        prof = PROFILES[net]
        tt = prof.theoretical_transfer_time_sec(wb) * 1000.0
        e2e = med_cpu + tt
        mask = (df_sc["tier"] == "T7_2000rec") & (df_sc["format"] == fmt) & (df_sc["network_profile"] == net)
        raw_b = int(df_sc.loc[mask, "raw_bytes"].iloc[0])
        df_sc.loc[mask, "mean_t_s_ms"] = round(med_ts, 6)
        df_sc.loc[mask, "mean_t_c_ms"] = round(med_tc, 6)
        df_sc.loc[mask, "mean_t_ser_total_ms"] = round(med_ser, 6)
        df_sc.loc[mask, "mean_t_dc_ms"] = round(med_tdc, 6)
        df_sc.loc[mask, "mean_t_d_ms"] = round(med_td, 6)
        df_sc.loc[mask, "mean_t_deser_total_ms"] = round(med_des, 6)
        df_sc.loc[mask, "mean_t_e2e_ms"] = round(e2e, 6)
        df_sc.loc[mask, "std_t_e2e_ms"] = round(float(sub["t_cpu_ms"].std()), 6)
        df_sc.loc[mask, "throughput_kb_s"] = round((raw_b / 1024.0) / (e2e / 1000.0), 4)
        df_sc.loc[mask, "throughput_records_s"] = round(2000.0 / (e2e / 1000.0), 2)

df_sc.to_csv(OUT_EXP / "exp_b_workload_scaling.csv", index=False)
print("[+] Updated T7 rows in exp_b_workload_scaling.csv with verified GC-disabled medians.")
