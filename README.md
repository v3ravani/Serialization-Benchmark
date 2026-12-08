# Serialization-Benchmark

[![Research Paper](https://img.shields.io/badge/Research%20Paper-PDF-blue)](research-paper/research_paper/research_paper.pdf)
[![References](https://img.shields.io/badge/References-29%20BibTeX-blue)](research-paper/research_paper/references.bib)
[![Python 3.11 - 3.14](https://img.shields.io/badge/Python-3.11%20%7C%203.12%20%7C%203.13%20%7C%203.14-blue)](code/pyproject.toml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**Evaluating Serialization Formats Across Workload Scales and Analytic Network Models**

**Serialization-Benchmark** is a research benchmarking harness, statistical analysis pipeline, and interactive FastAPI web dashboard for evaluating **JSON**, **orjson**, **GZIP-JSON**, **Zstd-JSON**, **MessagePack**, and **MessagePack+GZIP** across synthetic enterprise-record datasets, multi-tier workload scaling, resource profiling, and analytic one-way network models.

Smaller wire payloads do not guarantee lower end-to-end latency if compression and decompression processing overhead outweighs network transfer savings. This repository provides the codebase, synthetic datasets, experiment runners, statistical scripts, and recorded outputs used to measure per-stage wall-clock processing durations (`time.perf_counter_ns()`), OS process CPU time (`psutil`), wire payload size, Python heap allocation (`tracemalloc`), modelled one-way end-to-end latency, and analytic break-even bandwidth thresholds.

## Research Paper

- **Paper PDF:** [research_paper.pdf](research-paper/research_paper/research_paper.pdf)
- **LaTeX Source:** [main.tex](research-paper/research_paper/main.tex) and [references.bib](research-paper/research_paper/references.bib)
- **Publication Figures & Tables:** [figures/](research-paper/research_paper/figures/) and [tables/](research-paper/research_paper/tables/)
- **Recorded Experimental Outputs & Statistical Reports:** [research-paper/research_experiment_outputs/](research-paper/research_experiment_outputs/README.md)

## Repository Structure

```text
Serialization-Benchmark/
├── code/                                      # Python harness, FastAPI dashboard, datasets, scripts, and tests
│   ├── config/                                # YAML experiment and network profile configurations
│   ├── dashboard/                             # Static HTML/CSS/JS frontend served by FastAPI
│   ├── dataset-research/                      # 100 synthetic 5-record JSON datasets (500 records total)
│   ├── experiments/                           # Interactive CLI runners (run_experiment.py, reproduce.py, generate_reports.py)
│   ├── scripts/                               # Research experiment, statistical analysis, and figure scripts
│   ├── src/                                   # Core Python modules (analysis, api, benchmark, data, metrics, network, serialization)
│   ├── tests/                                 # Automated pytest suite (564 tests across 14 modules)
│   ├── pyproject.toml                         # Dependency metadata, editable install, and pytest configuration
│   └── requirements.txt                       # Pinned dependencies verified on Python 3.14.6
├── research-paper/
│   ├── research_paper/                        # Compiled research_paper.pdf, LaTeX source, figures, and tables
│   └── research_experiment_outputs/           # Recorded raw CSVs, statistical reports, and 300 DPI figures
├── docs/                                      # Technical documentation (setup, methodology, API, architecture, tests)
├── CITATION.cff                               # Citation metadata
├── LICENSE                                    # MIT License
└── README.md                                  # Project overview and reproduction guide
```

## Installation and Setup

### Prerequisites
- **Python 3.11+** (tested in CI on Python 3.11, 3.12, 3.13, and 3.14; Python 3.14+ uses stdlib `compression.zstd`, while Python 3.11-3.13 uses the `zstandard` dependency declared in `code/pyproject.toml`).
- **Git** for cloning the repository.
- Recorded paper experiments were collected on CPython 3.14.6 (Windows 11 64-bit, AMD Ryzen 5 5500U, 7.33 GB RAM).

### Local Setup from a Fresh Clone

1. Clone the repository and enter `code/`:
   ```bash
   git clone https://github.com/v3ravani/Serialization-Benchmark.git
   cd Serialization-Benchmark/code
   ```

2. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   # Windows (PowerShell): .\.venv\Scripts\Activate.ps1
   # macOS / Linux:        source .venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   # On Python 3.11-3.14 (editable local install with test dependencies):
   pip install -e ".[dev]"

   # Or using pinned versions (tested on Python 3.14.6):
   pip install -r requirements.txt
   ```

4. Verify the installation:
   ```bash
   python -c "import fastapi, uvicorn, httpx, psutil, numpy, pandas, scipy, matplotlib, reportlab, msgpack, orjson, yaml; print('Dependencies verified')"
   python -m pytest tests -q
   ```

5. Launch the interactive FastAPI dashboard and REST API (from `code/`):
   ```bash
   python -m uvicorn src.api.server:app --host 127.0.0.1 --port 8765
   ```
   Open `http://127.0.0.1:8765/dashboard/` for the web interface or `http://127.0.0.1:8765/docs` for OpenAPI documentation.

## Reproduction Guide

The repository separates **committed study outputs** from **fresh local executions**:
- Files under `research-paper/research_experiment_outputs/` and `research-paper/research_paper/tables/` are the **previously committed experimental results** reported in the paper.
- Running `scripts/run_statistical_analysis.py` and `scripts/generate_research_visuals.py` recomputes statistical summaries, tables, and 300 DPI figures deterministically from the existing raw CSVs.
- Running `scripts/run_full_experiments.py` re-executes **hardware-dependent measurements** on your machine and overwrites raw CSVs in `research-paper/research_experiment_outputs/experimental_results/`. Absolute timings (`T_CPU`, heap RSS) vary across CPUs, operating systems, and background load.

All commands below run from `code/`:

- **Run the automated test suite (564 tests, including CSV/table/visuals reproducibility checks):**
  ```bash
  python -m pytest tests -q
  ```
- **Re-run statistical analysis on recorded raw CSVs:**
  ```bash
  python scripts/run_statistical_analysis.py
  ```
- **Regenerate 300 DPI paper figures from recorded CSVs:**
  ```bash
  python scripts/generate_research_visuals.py
  ```
- **Re-run dataset profiling (`dataset-research/batches/batch_001.json` to `batch_100.json`):**
  ```bash
  python scripts/analyze_datasets.py
  ```
- **Re-run full hardware benchmarks (Experiments A, B, compression sweep, and C):**
  ```bash
  python scripts/run_full_experiments.py
  ```
- **Run a quick interactive CLI benchmark or single-configuration check:**
  ```bash
  python experiments/run_experiment.py --quick --reps 5 --warmup 1 --analyze
  python experiments/reproduce.py --workload flat_medium_high --format messagepack --profile SLOW --reps 5
  ```

## Methodology and Supported Formats

- **Evaluated Representations (internal identifier -> paper name):**
  - `json` (**JSON**): Standard UTF-8 compact JSON (`json.dumps` / `json.loads`).
  - `json_orjson` (**orjson**): Native compiled `orjson` serializer.
  - `json_gzip` (**GZIP-JSON**): GZIP-compressed JSON (DEFLATE level 6).
  - `json_zstd` (**Zstd-JSON**): Zstandard-compressed JSON (level 3 via stdlib `compression.zstd` on Python 3.14+ or `zstandard` fallback on Python 3.11-3.13).
  - `messagepack` (**MessagePack**): Schema-less binary MessagePack.
  - `messagepack_gzip` (**MessagePack+GZIP**): GZIP-compressed MessagePack (DEFLATE level 6).
- **Experimental Matrix (6,150 measured format runs + 1,680 Experiment C loops + 600 HTTP checks; 969 warmups excluded; 20,400 modelled evaluations):**
  - **Experiment A (100-Dataset Matrix):** 100 synthetic nested JSON datasets (`batch_001.json` to `batch_100.json`, 5 records each, 500 unique records total) x 6 formats x 5 measured repetitions (+1 warmup = 3,000 measured runs, 600 warmups excluded; 12,000 modelled evaluations), plus 600 FastAPI `POST /data` HTTP ingestion checks.
  - **Experiment B (Workload Scaling & Compression Sweep):** 7 workload tiers (`T1` to `T7`: 5 to 2,000 records, 4.26 KiB to 1,834.37 KiB) x 6 formats x 50 measured repetitions (+5 warmups = 2,100 measured runs, 210 warmups excluded; 8,400 modelled evaluations), plus a compression-level sweep on `T1`, `T4`, `T6` (7 codec-levels x 3 tiers x 50 measured reps + 5 warmups = 1,050 measured runs, 105 warmups excluded).
  - **Experiment C (Resource Profiling):** Tight-loop wall-clock roundtrip time, `tracemalloc` Python peak heap allocation, and `psutil` process CPU across `Small (5 records)`, `Medium (125 records)`, and `Large (500 records)` (18 profile cells; 1,680 measured roundtrip loops, 54 warmups excluded).
- **Analytic Network Profiles:** Deterministic one-way latency and bandwidth model across `FAST` (1000 Mbps, 1 ms), `MODERATE` (100 Mbps, 15 ms), `SLOW` (10 Mbps, 50 ms), and `VERY_SLOW` (1 Mbps, 150 ms).

## Summary of Findings

- **High bandwidth (`FAST`, 1000 Mbps):** `orjson` minimizes modelled end-to-end latency across all 7 workload tiers (up to 62.94% lower latency than stdlib JSON at 500 unique records, `T6`).
- **Constrained bandwidth (`SLOW` 10 Mbps, `VERY_SLOW` 1 Mbps):** Fixed propagation latency sets the floor while wire size separates formats; Zstd-JSON (level 3) and GZIP-JSON (level 6) minimize modelled latency across unique-record tiers `T1` to `T6` (up to 81.85% lower latency at `T6`).
- **Analytic break-even bandwidths (medians of summed stage processing time `t_cpu_ms` across `T1` to `T7`):** GZIP-JSON crosses stdlib JSON at 40.74-448.12 Mbps, `orjson` at 30.96-141.94 Mbps, and MessagePack at 32.58-160.11 Mbps.

## Documentation

- [Setup & Installation](docs/Setup.md)
- [Benchmark Methodology](docs/Benchmark_Methodology.md)
- [System Architecture](docs/System_Architecture.md)
- [End-to-End Data Flow](docs/Data_flow.md)
- [Entity & Structure Relationships](docs/Entity-Relation.md)
- [Configuration Reference](docs/Configuration_Reference.md)
- [API Reference](docs/API_Reference.md)
- [Metrics Glossary](docs/Metrics_Glossary.md)
- [Project Structure](docs/Project_Structure.md)
- [Testing Strategy](docs/Tests.md)
- [User Guide](docs/Guide.md)
- [Troubleshooting & FAQ](docs/Help.md)
- [Performance Troubleshooting](docs/Troubleshooting_Performance.md)
- [Requirements Specification](docs/Requirements.md)

## Authors

- **Prithvi Kharje**¹˒³ (`prithvi.kharje@somaiya.edu`)
- **Viraj Ravani**²˒³ (`viraj.ravani26@sakec.ac.in`)

¹ Somaiya Vidyavihar University  
² Shah and Anchor Kutchhi Engineering College  
³ *These authors contributed equally to this work.*

## Citation

If you use this software, datasets, or experimental outputs, please cite the project using [CITATION.cff](CITATION.cff) and the paper title:

> **Evaluating Serialization Formats Across Workload Scales and Analytic Network Models**

## License

This project is licensed under the [MIT License](LICENSE).
