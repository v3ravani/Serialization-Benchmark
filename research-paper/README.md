# Serialization-Benchmark (`research-paper/`)

Research manuscript, publication figures/tables, and recorded experimental outputs for **Evaluating Serialization Formats Across Workload Scales and Analytic Network Models**.

See the [repository README](../README.md) for the project overview, [code/README.md](../code/README.md) for the implementation layout, and [docs/README.md](../docs/README.md) for technical documentation.

## Contents

- `research_paper/`:
  - [research_paper.pdf](research_paper/research_paper.pdf): Compiled 12-page IEEE conference manuscript.
  - [main.tex](research_paper/main.tex) and [references.bib](research_paper/references.bib): LaTeX manuscript source and BibTeX bibliography.
  - [figures/](research_paper/figures/): 9 publication PNG figures (`fig1_architecture.png`–`fig9_breakeven.png`).
  - [tables/](research_paper/tables/): 7 publication summary tables (`table_01`–`table_07` in `.csv` and `.md`).
  - [results_validation.csv](research_paper/results_validation.csv): Byte-level validation across the 100 recorded batch results.
- [research_experiment_outputs/](research_experiment_outputs/README.md): Recorded raw/aggregated experimental CSVs, statistical reports, 300 DPI figures, schematics, and mirrored tables (`table_01`–`table_07`).

## Regenerating Tables and Figures

Run from `code/` to deterministically recompute tables and 300 DPI figures from the recorded experimental CSVs:

```bash
python scripts/run_statistical_analysis.py
python scripts/generate_research_visuals.py
```
