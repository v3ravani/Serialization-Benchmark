# Serialization-Benchmark

**Evaluating Serialization Formats Across Workload Scales and Analytic Network Models**

**Serialization-Benchmark** is a reproducible benchmarking harness, statistical analysis pipeline, and interactive FastAPI web dashboard for evaluating **JSON**, **orjson**, **GZIP-JSON**, **Zstd-JSON**, **MessagePack**, and **MessagePack+GZIP** across synthetic enterprise-record datasets, multi-tier workload scaling, resource profiling, and analytic one-way network models.

Smaller wire payloads do not guarantee lower modelled end-to-end latency if compression and decompression processing overhead outweighs network transfer savings. This repository quantifies those trade-offs across per-stage wall-clock processing durations (`time.perf_counter_ns()`), wire payload size, Python heap allocation (`tracemalloc`), modelled one-way end-to-end latency, and analytic break-even bandwidth thresholds.

## What Is Evaluated

- **Representations (internal identifier -> paper display name):**
  - `json` -> **JSON**: Standard UTF-8 compact JSON (`json.dumps` / `json.loads`).
  - `json_orjson` -> **orjson**: Native compiled `orjson` (`orjson` 3.13.0).
  - `json_gzip` -> **GZIP-JSON**: GZIP-compressed JSON (DEFLATE level 6, `gzip.compress` / `gzip.decompress`).
  - `json_zstd` -> **Zstd-JSON**: Zstandard-compressed JSON (level 3 via Python 3.14 stdlib `compression.zstd`, with `zstandard` fallback on Python 3.11–3.13).
  - `messagepack` -> **MessagePack**: Schema-less binary MessagePack (`msgpack` 1.2.2).
  - `messagepack_gzip` -> **MessagePack+GZIP**: GZIP-compressed MessagePack (GZIP level 6 over packed MessagePack bytes).
- **Experimental Matrix (6,150 measured format runs + 1,680 Exp C loops + 600 HTTP checks; 969 warmups excluded; 20,400 modelled evaluations):**
  - **Experiment A (100-Dataset Matrix):** 100 synthetic nested JSON datasets (`batch_001.json`–`batch_100.json`, 5 records each, 500 unique records total) x 6 formats x 5 measured repetitions (+1 warmup = 3,000 measured runs, 600 warmups excluded; 12,000 modelled evaluations), plus 600 FastAPI `POST /data` HTTP ingestion checks.
  - **Experiment B (Workload Scaling & Level Sweep):** 7 workload tiers ($T_1$–$T_7$: 5 to 2,000 records, 4.26 KiB to 1,834.37 KiB) x 6 formats x 50 measured repetitions (+5 warmups = 2,100 measured runs, 210 warmups excluded; 8,400 modelled evaluations), plus a compression-level sweep on $T_1, T_4, T_6$ (7 codec-levels x 3 tiers x 50 measured reps + 5 warmups = 1,050 measured runs, 105 warmups excluded).
  - **Experiment C (Resource Profiling):** Tight-loop wall-clock roundtrip time, `tracemalloc` Python peak heap allocation, and `psutil` process CPU across `Tier-5` ($T_1$), `Tier-125` ($T_4$), and `Tier-500` ($T_6$) (18 profile cells; 1,680 measured roundtrip loops, 54 warmups excluded).
  - **Analytic Network Profiles:** Deterministic one-way latency and bandwidth model across `FAST` (1000 Mbps, 1 ms), `MODERATE` (100 Mbps, 15 ms), `SLOW` (10 Mbps, 50 ms), and `VERY_SLOW` (1 Mbps, 150 ms).

## Main Findings

- **High bandwidth (`FAST`, 1000 Mbps):** `orjson` minimizes modelled end-to-end latency across all 7 tiers (up to 62.94% lower latency than stdlib JSON at 500 unique records, $T_6$).
- **Constrained bandwidth (`SLOW` 10 Mbps, `VERY_SLOW` 1 Mbps):** Fixed propagation latency sets the floor while the bandwidth term separates formats; Zstd-JSON (level 3) and GZIP-JSON (level 6) minimize modelled latency across unique-record tiers $T_1$–$T_6$ (up to 81.85% lower latency at $T_6$).
- **Analytic break-even bandwidths (total-$T_{\text{CPU}}$ medians across $T_1$–$T_7$):** GZIP-JSON crosses stdlib JSON at 40.74–448.12 Mbps, `orjson` at 30.96–141.94 Mbps, and MessagePack at 32.58–160.11 Mbps.

## Repository Structure

- `code/`: Python package (`src/`), FastAPI web dashboard (`dashboard/`), synthetic datasets (`dataset-research/`), experiment and analysis scripts (`scripts/`), and test suite (`tests/`).
- `research-paper/final_research_paper/`: Final PDF (`final_paper.pdf`), LaTeX source (`main.tex`, `references.bib`), publication figures (`figures/`), and reconciled summary tables (`tables/`).
- `research-paper/research_experiment_outputs/`: Raw experimental CSVs (`experimental_results/`), statistical reports (`statistical_reports/`), and dataset profiles (`dataset_analysis/`).
- `docs/`: Architecture, API reference, setup, methodology, and troubleshooting documentation.

## Setup and Reproduction

### Prerequisites
- **Python 3.14+** recommended for stdlib `compression.zstd` (PEP 784); Python 3.11–3.13 is supported via the `zstandard` fallback declared in `code/pyproject.toml`. Experiments were recorded on CPython 3.14.6 (Windows 11 64-bit, AMD Ryzen 5 5500U, 7.33 GB RAM).

### Installation
```bash
git clone https://github.com/v3ravani/Serialization-Benchmark.git
cd Serialization-Benchmark/code
python -m venv venv
# Windows: .\venv\Scripts\Activate.ps1 | macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
python -c "import fastapi, uvicorn, httpx, psutil, numpy, pandas, scipy, matplotlib, reportlab, msgpack, orjson, yaml; print('All dependencies installed successfully!')"
```

### Verification and Analysis Commands (run from `code/`)
- **Run test suite:** `python -m pytest tests -q`
- **Start interactive dashboard & API:** `python -m uvicorn src.api.server:app --host 127.0.0.1 --port 8765`
- **Regenerate statistical tables from raw CSVs:** `python scripts/run_statistical_analysis.py`
- **Regenerate 300 DPI paper figures:** `python scripts/generate_research_visuals.py`
- **Re-run full hardware benchmarks (Experiments A, B, C):** `python scripts/run_full_experiments.py`

## Research Paper and Citation

- **Paper PDF:** [final_paper.pdf](research-paper/final_research_paper/final_paper.pdf) ([LaTeX Source](research-paper/final_research_paper/main.tex))
- **Citation:** See [CITATION.cff](CITATION.cff).

## Authors

- **Prithvi Kharje**¹˒³: Somaiya Vidyavihar University (`prithvi.kharje@somaiya.edu`)
- **Viraj Ravani**²˒³: Shah and Anchor Kutchhi Engineering College (`viraj.ravani26@sakec.ac.in`)

³ *These authors contributed equally to this work.*
