# Serialization-Benchmark (`code/`)

Implementation directory for **Evaluating Serialization Formats Across Workload Scales and Analytic Network Models**.

See the [repository README](../README.md) for the research overview, reproduction guide, and [research_paper.pdf](../research-paper/research_paper/research_paper.pdf) for the compiled paper.

## Contents

- `src/`: Core Python modules (`analysis`, `api`, `benchmark`, `data`, `metrics`, `network`, `serialization`).
- `scripts/`: Research experiment, statistical analysis, and 300 DPI figure generation scripts.
- `experiments/`: Interactive CLI runners (`run_experiment.py`, `reproduce.py`, `generate_reports.py`).
- `dashboard/`: Static frontend served by the FastAPI server (`http://127.0.0.1:8765/dashboard/`).
- `config/`: YAML experiment and network profile configurations.
- `dataset-research/`: 100 synthetic 5-record JSON datasets used in the research study.
- `tests/`: Automated pytest suite (516 tests across 13 modules).

## Local Installation

Run from `code/`:

```bash
# Editable local install with test dependencies (Python 3.11-3.14):
pip install -e ".[dev]"

# Or pinned dependencies (verified on Python 3.14.6):
pip install -r requirements.txt
```
