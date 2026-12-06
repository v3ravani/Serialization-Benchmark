"""
Reproducibility checks validating authoritative experimental CSVs and paper tables.
Preserves key scientific assertions from the earlier audit scripts against the
authoritative 100-dataset, 50-rep unified Exp B, 50-rep sweep, and Exp C outputs.
"""

from pathlib import Path
import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
OUT_EXP = REPO_ROOT / "research-paper" / "research_experiment_outputs" / "experimental_results"
OUT_STATS = REPO_ROOT / "research-paper" / "research_experiment_outputs" / "statistical_reports"
PAPER_TABLES = REPO_ROOT / "research-paper" / "research_paper" / "tables"


@pytest.mark.skipif(not OUT_EXP.exists(), reason="research_experiment_outputs not present")
class TestPaperReproducibility:
    def test_exp_a_payload_and_winners(self):
        df = pd.read_csv(OUT_EXP / "exp_a_100_datasets_cell_means.csv")
        fast = df[df["network_profile"] == "FAST"]
        assert fast["dataset_id"].nunique() == 100
        assert round(float(fast[fast["format"] == "json"]["wire_bytes"].mean()), 1) == 4697.0
        assert round(float(fast[fast["format"] == "json_orjson"]["wire_bytes"].mean()), 1) == 4697.0
        assert round(float(fast[fast["format"] == "messagepack"]["reduction_pct"].mean()), 2) == 5.43
        assert round(float(fast[fast["format"] == "json_gzip"]["reduction_pct"].mean()), 2) == 65.17
        assert round(float(fast[fast["format"] == "json_zstd"]["reduction_pct"].mean()), 2) == 64.76
        piv = fast.pivot(index="dataset_id", columns="format", values="mean_t_e2e_ms")
        assert int((piv.idxmin(axis=1) == "json_orjson").sum()) == 96

    def test_exp_b_50rep_breakeven_ranges(self):
        df_b = pd.read_csv(OUT_EXP / "exp_b_all_tiers_50reps.csv")
        assert len(df_b) == 2100  # 7 tiers x 6 formats x 50 reps
        df_be = pd.read_csv(PAPER_TABLES / "table_05_breakeven_analysis.csv")
        for pair, lo, hi in [
            ("JSON vs GZIP-JSON", 40.74, 448.12),
            ("orjson vs GZIP-JSON", 30.96, 141.94),
            ("MessagePack vs GZIP-JSON", 32.58, 160.11),
        ]:
            vals = df_be[df_be["pair"] == pair]["breakeven_bandwidth_mbps"]
            assert round(float(vals.min()), 2) == lo
            assert round(float(vals.max()), 2) == hi

    def test_compression_sweep_50rep_counts_and_t6(self):
        df_sw = pd.read_csv(OUT_EXP / "exp_b_compression_level_sweep.csv")
        assert len(df_sw) == 21  # 3 tiers x 7 codec-levels (50 reps each = 1,050 measured runs)
        assert "iqr_t_cpu_ms" in df_sw.columns
        t6_z3 = df_sw[(df_sw["tier"] == "T6_500rec") & (df_sw["codec"] == "zstd") & (df_sw["level"] == 3)].iloc[0]
        t6_g6 = df_sw[(df_sw["tier"] == "T6_500rec") & (df_sw["codec"] == "gzip") & (df_sw["level"] == 6)].iloc[0]
        assert int(t6_z3["wire_bytes"]) == 67563
        assert int(t6_g6["wire_bytes"]) == 68428

    def test_exp_c_loops_and_tier500_orjson(self):
        df_c = pd.read_csv(OUT_EXP / "exp_c_resource_profiling.csv")
        assert len(df_c) == 18
        assert int(df_c["cpu_loops"].sum()) == 1680
        row = df_c[(df_c["workload_tier"] == "Large (500 records)") & (df_c["format"] == "json_orjson")].iloc[0]
        assert round(float(row["wall_time_per_roundtrip_ms"]), 2) == 6.71

    def test_decision_matrix_and_overlap_sensitivity(self):
        df_dm = pd.read_csv(PAPER_TABLES / "table_07_decision_matrix_scaling.csv")
        assert len(df_dm) == 28
        assert int(df_dm["Is_Tie"].sum()) == 3
        df_ov = pd.read_csv(OUT_STATS / "overlap_sensitivity_analysis.csv")
        assert len(df_ov) == 28
