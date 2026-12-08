"""Schema and smoke tests for scripts.generate_research_visuals."""

from pathlib import Path

import pandas as pd

import scripts.generate_research_visuals as vis

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
PAPER_TABLES = REPO_ROOT / "research-paper" / "research_paper" / "tables"
OUT_DS = REPO_ROOT / "research-paper" / "research_experiment_outputs" / "dataset_analysis"
OUT_EXP = REPO_ROOT / "research-paper" / "research_experiment_outputs" / "experimental_results"


def test_visuals_input_csv_schemas_match_expectations():
    """Verify authoritative CSVs contain every column consumed by generate_research_visuals."""
    df_dm = pd.read_csv(PAPER_TABLES / "table_07_decision_matrix_scaling.csv")
    assert {"Workload_Tier", "Network", "Is_Tie", "Gain_vs_JSON_Pct"}.issubset(df_dm.columns)
    assert "Preferred_Format_or_Tie_Set" in df_dm.columns or "Best_Format" in df_dm.columns

    df_be = pd.read_csv(PAPER_TABLES / "table_05_breakeven_analysis.csv")
    assert {"tier", "breakeven_bandwidth_mbps"}.issubset(df_be.columns)
    pair_col = "pair_id" if "pair_id" in df_be.columns else "pair"
    for tier_id in ("T1_5rec", "T6_500rec"):
        sub = df_be[df_be["tier"] == tier_id]
        assert "messagepack_vs_json_gzip" in set(sub[pair_col])
        assert "json_vs_json_gzip" in set(sub[pair_col])


def test_generate_graphs_smoke_creates_all_figures(tmp_path, monkeypatch):
    """Run generate_graphs into a temp directory to catch column/plotting regressions."""
    monkeypatch.setattr(vis, "OUT_GRAPHS", tmp_path)
    monkeypatch.setattr(vis, "DPI", 72)

    df_ds = pd.read_csv(OUT_DS / "all_100_datasets_profile.csv")
    df_cells = pd.read_csv(OUT_EXP / "exp_a_100_datasets_cell_means.csv")
    df_scaling = pd.read_csv(OUT_EXP / "exp_b_workload_scaling.csv")
    df_res = pd.read_csv(OUT_EXP / "exp_c_resource_profiling.csv")

    vis.generate_graphs(df_ds, df_cells, df_scaling, df_res)

    expected_figs = [
        "fig_05_dataset_size_distribution.png",
        "fig_06_payload_size_vs_workload.png",
        "fig_07_serialization_latency.png",
        "fig_08_deserialization_latency.png",
        "fig_09_compression_ratio_and_reduction.png",
        "fig_10_transfer_time_vs_bandwidth.png",
        "fig_11_end_to_end_latency_by_network.png",
        "fig_12_cpu_and_memory_usage.png",
        "fig_13_pareto_payload_vs_latency.png",
        "fig_14_format_selection_heatmap.png",
        "fig_15_breakeven_crossover_analysis.png",
    ]
    for name in expected_figs:
        out_file = tmp_path / name
        assert out_file.exists(), f"Missing generated figure: {name}"
        assert out_file.stat().st_size > 0, f"Empty generated figure: {name}"
