# Contributing to Serialization-Benchmark

Thank you for your interest in contributing to **Serialization-Benchmark**! Please follow the guidelines below so changes remain reproducible, well-tested, and aligned with the published study.

---

## 1. Local Development Setup

```bash
git clone https://github.com/v3ravani/Serialization-Benchmark.git
cd Serialization-Benchmark/code
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux / macOS:      source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

---

## 2. Running Tests & Quality Checks

All tests run from `code/`:

```bash
# Full automated test suite (564 tests across 14 modules)
python -m pytest -q

# Targeted checks
python -m pytest tests/test_paper_reproducibility.py -q
python -m pytest tests/test_visuals_schema.py -q
```

If you modify `code/dashboard/script.js`, also verify syntax:

```bash
node --check code/dashboard/script.js
```

GitHub Actions CI (`.github/workflows/ci.yml`) runs the full suite across **Python 3.11, 3.12, 3.13, and 3.14**.

---

## 3. Pull Request Guidelines

1. **Branch from `main`** using a descriptive prefix (`fix/`, `feat/`, `docs/`, `test/`).
2. **Keep PRs focused and scoped** — do not mix unrelated refactors or regenerated binary assets (`*.png`, `*.pdf`) unless the PR explicitly updates paper artifacts.
3. **Preserve paper & dataset reproducibility:**
   - Do not modify `code/dataset-research/batches/` or the recorded study snapshot in `research-paper/research_experiment_outputs/` unless you are intentionally publishing a new study release.
   - Any changes to `table_05` / `table_07` schemas must pass `tests/test_visuals_schema.py` and `tests/test_paper_reproducibility.py`.
4. **Update documentation** (`README.md`, `docs/Tests.md`, etc.) if you add new test modules, endpoints, or configuration options.

---

## 4. Reporting Bugs or Proposing Features

- For bugs or feature requests, open a GitHub Issue with reproduction steps, Python version, OS, and expected vs. actual behavior.
- For **security vulnerabilities**, please follow [SECURITY.md](SECURITY.md) instead of opening a public issue.
