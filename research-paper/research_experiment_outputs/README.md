# Research Experimentation Outputs

This directory contains the recorded experimental data, statistical analyses, 300 DPI figures, tables, schematics, and network diagrams generated from the **Serialization-Benchmark** serialization study across **100 datasets** (`code/dataset-research/batches/batch_001.json` through `code/dataset-research/batches/batch_100.json`).

---

## Directory Structure

- **`dataset_analysis/`**
  - `all_100_datasets_profile.csv`: Per-dataset structural, size, nesting depth, data type, Shannon entropy, and data quality profile across all 100 datasets (500 total records).
  - `dataset_summary_statistics.json`: Aggregate summary statistics and quality verification results.
- **`experimental_results/`**
  - `exp_a_100_datasets_all_runs.csv`: All 12,000 modelled evaluations from 3,000 measured format runs (`100 datasets × 6 formats × 5 repetitions`, excluding 600 warmups) × 4 network profiles.
  - `exp_a_100_datasets_cell_means.csv`: Aggregated cell means, medians, and standard deviations for all 2,400 `(dataset, format, network)` cells.
  - `exp_a_http_api_verification.csv`: 600 FastAPI `POST /data` HTTP ingestion verification results across all 100 datasets × 6 formats.
  - `exp_b_workload_scaling.csv`: 168 workload scaling combinations across 7 tiers (`5` to `2,000` records; `4.26 KiB` to `1,834.37 KiB`) × 6 formats × 4 network profiles (from 2,100 measured format runs, excluding 210 warmups, in `exp_b_all_tiers_50reps.csv`, plus 1,050 measured sweep runs excluding 105 warmups in `exp_b_compression_level_sweep.csv`).
  - `exp_c_resource_profiling.csv`: CPU utilization (`psutil`) and Python peak heap allocation (`tracemalloc`) across `Tier-5`, `Tier-125`, and `Tier-500` (18 profile cells; 1,680 measured roundtrip loops, excluding 54 warmups).
  - `environment_parameters.json`, `execution_summary.json`, `experiment_execution.log`: Complete hardware/software environment metadata and execution logs.
- **`statistical_reports/`**
  - `descriptive_statistics_100_datasets.csv`: Mean, median (P50), P95, SD, min, max, 95% CI, and IQR outlier counts per format and network profile.
  - `hypothesis_tests_paired_100_datasets.csv`: Paired Student's $t$-test, Wilcoxon signed-rank test, Shapiro-Wilk normality $p$-values, and Cohen's $d$ effect sizes across all 100 paired datasets.
  - `breakeven_bandwidth_analysis.csv`: Empirical break-even bandwidths ($B_{BE}$ in Mbps) across workload scaling tiers.
  - `execution_counts_reconciliation.csv`: Planned vs. completed/failed/warmup reconciliation across all experimental stages.
  - `overlap_sensitivity_analysis.csv`: 95% CI and paired-bootstrap overlap sensitivity checks across workload tiers and networks.
- **`tables/`**
  - `table_01_dataset_characteristics.{csv,md}`: Dataset characteristics across size tertiles and overall catalog.
  - `table_02_experimental_variables.{csv,md}`: Experimental variables and network profile parameters.
  - `table_03_experimental_matrix.{csv,md}`: Experimental run matrix (6,150 measured format runs, 1,680 Exp C loops across 18 cells, 600 HTTP checks, 20,400 modelled evaluations; 969 warmups excluded).
  - `table_04_benchmark_summary_100_datasets.{csv,md}`: Summary benchmark results with 95% CIs across all 100 datasets.
  - `table_05_breakeven_analysis.{csv,md}`: Break-even bandwidth thresholds across scaling tiers.
  - `table_06_100_dataset_winner_tally.{csv,md}`: Win counts and 3-Zone Decision Framework classifications across all 100 datasets.
  - `table_07_decision_matrix_scaling.{csv,md}`: Context-aware optimal format selection matrix across workload sizes and network profiles.
- **`graphs_and_charts/`** (300 DPI PNGs)
  - `fig_05_dataset_size_distribution.png`
  - `fig_06_payload_size_vs_workload.png`
  - `fig_07_serialization_latency.png`
  - `fig_08_deserialization_latency.png`
  - `fig_09_compression_ratio_and_reduction.png`
  - `fig_10_transfer_time_vs_bandwidth.png`
  - `fig_11_end_to_end_latency_by_network.png`
  - `fig_12_cpu_and_memory_usage.png`
  - `fig_13_pareto_payload_vs_latency.png`
  - `fig_14_format_selection_heatmap.png`
  - `fig_15_breakeven_crossover_analysis.png`
- **`schematics_and_diagrams/`** (300 DPI PNGs)
  - `fig_01_research_problem_pipeline.png`
  - `fig_02_benchmark_framework_architecture.png`
  - `fig_03_experimental_dataflow.png`
  - `fig_04_end_to_end_timing_model.png`
- **`maps_and_network_diagrams/`** (300 DPI PNG)
  - `network_profiles_topology_and_parameter_map.png`
- **`illustrations_and_images/`** (300 DPI PNG)
  - `wire_payload_byte_structure_comparison.png`

---

## Reproducibility

The files in this directory are the recorded outputs from the paper study. To regenerate statistical reports, figures, or fresh hardware measurements, run the following commands from `code/`:

```bash
# 1. Dataset Analysis (100 datasets)
python scripts/analyze_datasets.py

# 2. Full Experimental Matrix (Exp A, B, compression sweep, and C; overwrites raw CSVs)
python scripts/run_full_experiments.py

# 3. Statistical Analysis, Hypothesis Tests & Break-Even Modeling
python scripts/run_statistical_analysis.py

# 4. Generate All 300 DPI Visuals
python scripts/generate_research_visuals.py
```

### Snapshot vs. Current Script Schema Note

The committed `experimental_results/` snapshot (`2026-12-05`) is preserved unchanged to stay 1:1 with the published paper tables and text. Re-running `python scripts/run_full_experiments.py` preserves all existing columns and deterministic metrics while appending extra run-reconciliation fields added after that snapshot:

- `experimental_results/exp_a_100_datasets_cell_means.csv`: appends 3 cell-level reconciliation columns (`planned_reps`, `successful_reps`, `cell_status`) after `mean_throughput_kb_s`.
- `experimental_results/execution_summary.json`: emits detailed planned, completed, partial, failed, and modelled count keys (`exp_a_planned_physical_runs`, `exp_a_completed_physical_runs`, `exp_a_planned_cells`, `exp_a_completed_cells`, `reconciliation`, etc.) matching `statistical_reports/execution_counts_reconciliation.csv`.
