"""
Reproducibility checks validating authoritative experimental CSVs, paper tables,
compression sweep configuration, and Experiment A execution accounting.
"""

from pathlib import Path

import pandas as pd
import pytest

from scripts.run_full_experiments import build_execution_summary
from scripts.run_phase1b_sweep import (
    SWEEP_CODEC_LEVELS,
    SWEEP_REPS,
    SWEEP_TIERS_SPEC,
    SWEEP_WARMUPS,
)

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
OUT_EXP = REPO_ROOT / "research-paper" / "research_experiment_outputs" / "experimental_results"
OUT_STATS = REPO_ROOT / "research-paper" / "research_experiment_outputs" / "statistical_reports"
PAPER_TABLES = REPO_ROOT / "research-paper" / "research_paper" / "tables"


class TestExperimentAccountingAndSweepConfig:
    def test_sweep_protocol_constants(self):
        assert len(SWEEP_TIERS_SPEC) == 3
        assert [t[0] for t in SWEEP_TIERS_SPEC] == ["T1_5rec", "T4_125rec", "T6_500rec"]
        assert len(SWEEP_CODEC_LEVELS) == 7
        assert SWEEP_REPS == 50
        assert SWEEP_WARMUPS == 5
        assert len(SWEEP_TIERS_SPEC) * len(SWEEP_CODEC_LEVELS) * SWEEP_REPS == 1050
        assert len(SWEEP_TIERS_SPEC) * len(SWEEP_CODEC_LEVELS) * SWEEP_WARMUPS == 105

    def test_execution_summary_distinguishes_planned_completed_failed_and_modelled(self):
        summary = build_execution_summary(
            elapsed_total=10.5,
            datasets_processed=100,
            exp_a_planned_phys=3000,
            exp_a_completed_phys=2995,
            exp_a_failed_phys=5,
            exp_a_excluded_warmups=600,
            exp_a_raw_csv_rows=11980,
            exp_a_cell_summaries=2400,
            exp_a_http_planned=600,
            exp_a_http_passed=599,
            exp_a_http_failed=1,
            exp_b_scaling_cells=168,
            exp_b_sweep_cells=21,
            exp_c_rows=[{"cpu_loops": 200}] * 6 + [{"cpu_loops": 50}] * 6 + [{"cpu_loops": 30}] * 6,
            errors=["synthetic failure"],
        )
        assert summary["status"] == "partial_with_errors"
        assert summary["exp_a_planned_physical_runs"] == 3000
        assert summary["exp_a_completed_physical_runs"] == 2995
        assert summary["exp_a_failed_physical_runs"] == 5
        assert summary["exp_a_modelled_network_evaluations"] == 11980
        assert summary["exp_b_sweep_completed_runs"] == 1050
        assert summary["exp_b_sweep_excluded_warmups"] == 105
        assert summary["exp_c_measured_roundtrip_loops"] == 1680
        assert summary["exp_c_excluded_warmups"] == 54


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

    def test_exp_b_50rep_breakeven_recomputed_matches_table5(self):
        df_b = pd.read_csv(OUT_EXP / "exp_b_all_tiers_50reps.csv")
        assert len(df_b) == 2100
        df_be = pd.read_csv(PAPER_TABLES / "table_05_breakeven_analysis.csv")
        for fa, fb, pair_name, lo, hi in [
            ("json", "json_gzip", "JSON vs GZIP-JSON", 40.74, 448.12),
            ("json_orjson", "json_gzip", "orjson vs GZIP-JSON", 30.96, 141.94),
            ("messagepack", "json_gzip", "MessagePack vs GZIP-JSON", 32.58, 160.11),
        ]:
            computed = []
            for tier in df_b["tier"].unique():
                sub = df_b[df_b["tier"] == tier]
                sa = float(sub[sub["format"] == fa]["wire_bytes"].iloc[0])
                sb = float(sub[sub["format"] == fb]["wire_bytes"].iloc[0])
                ta = float(sub[sub["format"] == fa]["t_cpu_ms"].median())
                tb = float(sub[sub["format"] == fb]["t_cpu_ms"].median())
                computed.append(round((sa - sb) * 8.0 / ((tb - ta) * 1000.0), 2))
            table_vals = [round(float(v), 2) for v in df_be[df_be["pair"] == pair_name]["breakeven_bandwidth_mbps"]]
            assert computed == table_vals
            assert min(computed) == lo
            assert max(computed) == hi

    def test_t6_and_t7_payload_invariants(self):
        df_b = pd.read_csv(OUT_EXP / "exp_b_all_tiers_50reps.csv")
        t6 = df_b[df_b["tier"] == "T6_500rec"]
        t7 = df_b[df_b["tier"] == "T7_2000rec"]
        assert int(t6[t6["format"] == "json"]["wire_bytes"].iloc[0]) == 469599
        assert int(t6[t6["format"] == "json_gzip"]["wire_bytes"].iloc[0]) == 68428
        assert int(t6[t6["format"] == "json_zstd"]["wire_bytes"].iloc[0]) == 67563
        assert int(t7[t7["format"] == "json"]["wire_bytes"].iloc[0]) == 1878393
        assert int(t7[t7["format"] == "json_zstd"]["wire_bytes"].iloc[0]) == 67696

    def test_compression_sweep_50rep_counts_and_t6(self):
        df_sw = pd.read_csv(OUT_EXP / "exp_b_compression_level_sweep.csv")
        assert len(df_sw) == len(SWEEP_TIERS_SPEC) * len(SWEEP_CODEC_LEVELS)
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
