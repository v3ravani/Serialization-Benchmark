# Serialization-Benchmark (`.github/workflows/`)

GitHub Actions continuous integration workflows for **Evaluating Serialization Formats Across Workload Scales and Analytic Network Models**.

See the [repository README](../../README.md) for the project overview, [code/README.md](../../code/README.md) for the test suite layout, and [docs/Tests.md](../../docs/Tests.md) for testing details.

## Contents

- [ci.yml](ci.yml): Automated pytest workflow running on `ubuntu-latest` across Python `3.11`, `3.12`, `3.13`, and `3.14`.

## Triggers & Checks

- **Triggers:** `push` to `main` or `chore/**`, and `pull_request` targeting `main`.
- **Steps (in `code/`):**
  1. `pip install -e ".[dev]"`
  2. `python -m pip check`
  3. `python -m pytest tests -q`
