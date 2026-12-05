# Serialization-Benchmark

*A Context-Aware Benchmark of JSON, Compressed JSON, and MessagePack Serialization Under Varying Workload and Network Conditions*

**Serialization-Benchmark** is a reproducible benchmarking harness, statistical analysis pipeline, and interactive FastAPI web dashboard for evaluating **JSON (stdlib)**, **`orjson`**, **GZIP-compressed JSON (GZIP-JSON)**, **Zstandard-compressed JSON (Zstd-JSON)**, **MessagePack**, and **MessagePack+GZIP** across varying workload sizes, dataset structures, and network conditions.

Asking which serialization format is "fastest" in isolation is misleading: smaller wire payloads do not guarantee lower end-to-end latency if compression and decompression CPU overhead outweighs network transfer savings. This project quantifies those trade-offs across CPU encoding/decoding cost, wire payload size, heap memory consumption, modelled one-way end-to-end latency, and analytic break-even bandwidth thresholds.

---

## What Is Evaluated

- **Serialization Formats:**
  - `json` — Standard UTF-8 compact JSON (`json.dumps` / `json.loads`).
  - `json_gzip` — GZIP-compressed JSON (DEFLATE level 6, `gzip.compress` / `gzip.decompress`).
  - `messagepack` — Schema-less binary MessagePack (`msgpack` 1.2.3).
- **Benchmark Dimensions:**
  - **Experiment A (100-Dataset Matrix):** 100 synthetic nested JSON datasets (`batch_001.json`–`batch_100.json`, 5 records each, 500 unique records total) × 3 formats × 5 measured repetitions (+1 warmup), plus 300 FastAPI `POST /data` HTTP ingestion checks.
  - **Experiment B (Workload Scaling):** 7 workload tiers ($T_1$–$T_7$: 5 to 2,000 tiled records, 4.26 KiB to 1,834.37 KiB) × 3 formats × 20 measured repetitions (+3 warmups).
  - **Experiment C (Resource Profiling):** Tight-loop wall-clock roundtrip time, `tracemalloc` Python peak heap allocation, and `psutil` process CPU across `Tier-5`, `Tier-125`, and `Tier-500`.
  - **Network Profiles:** Deterministic one-way latency and bandwidth modelling across `FAST` (1000 Mbps, 1 ms), `MODERATE` (100 Mbps, 15 ms), `SLOW` (10 Mbps, 50 ms), and `VERY_SLOW` (1 Mbps, 150 ms).

---

## Repository Structure

- `code/` — Application source (`src/`), web dashboard (`dashboard/`), datasets (`dataset-research/`), experiment/analysis scripts (`scripts/`), and test suite (`tests/`).
- `research-paper/` — Compiled `final_paper.pdf`, LaTeX source (`main.tex`), publication figures, generated tables, and experimental CSV/JSON outputs (`research_experiment_outputs/`).
- `docs/` — Architecture, API reference, setup, methodology, and troubleshooting documentation.

---

## Setup and Installation

### Prerequisites
- **Python 3.11+** (experiments were recorded on CPython 3.13.7, Windows 10 64-bit)
- **Git** and **pip**

### 1. Clone the Repository
```bash
git clone https://github.com/v3ravani/Serialization-Benchmark.git
cd Serialization-Benchmark/code
```

### 2. Create and Activate a Virtual Environment

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Verify Installation
```bash
python -c "import fastapi, uvicorn, httpx, psutil, numpy, pandas, scipy, matplotlib, reportlab, msgpack, yaml; print('All dependencies installed successfully!')"
```

---

## How to Run

All commands below assume your working directory is `code/`.

### 1. Run the Test Suite
Verify serialization, network emulation, analysis logic, and API endpoints:
```bash
pytest
```

### 2. Start the Interactive Web Dashboard & API
```bash
python -m uvicorn src.api.server:app --host 127.0.0.1 --port 8765 --reload
```
Once running, open:
- **Interactive Dashboard:** `http://127.0.0.1:8765`
- **API Documentation (Swagger UI):** `http://127.0.0.1:8765/docs`
- **Technical Documentation:** `http://127.0.0.1:8765/dashboard/docs.html`

### 3. Reproduce the Research Experiments and Analysis
- **Run full benchmark suite (Experiments A, B, and C):**
  ```bash
  python scripts/run_full_experiments.py
  ```
  Saves raw CSV/JSON outputs to `../research-paper/research_experiment_outputs/experimental_results/`.
- **Run statistical analysis, break-even calculations, and table generation:**
  ```bash
  python scripts/run_statistical_analysis.py
  ```
  Saves statistical reports to `../research-paper/research_experiment_outputs/statistical_reports/` and summary tables to `../research-paper/final_research_paper/tables/`.
- **Regenerate publication figures:**
  ```bash
  python scripts/generate_research_visuals.py
  ```
  Saves 300 DPI figures to `../research-paper/final_research_paper/figures/`.

---

## Results and Research Paper

- **Research Paper:** [final_paper.pdf](research-paper/final_research_paper/final_paper.pdf) ([LaTeX Source](research-paper/final_research_paper/main.tex))
- **Experimental Outputs & Statistical Reports:** [research-paper/research_experiment_outputs/](research-paper/research_experiment_outputs/README.md)
- **Generated Paper Tables:** [research-paper/final_research_paper/tables/](research-paper/final_research_paper/tables/)
- **Project Documentation:** [System Architecture](docs/System_Architecture.md) | [Benchmark Methodology](docs/Benchmark_Methodology.md) | [API Reference](docs/API_Reference.md) | [Setup Guide](docs/Setup.md) | [Tests](docs/Tests.md)

---

<p align="center"><strong>By <a href="mailto:viraj.ravani@somaiya.edu">Viraj Ravani</a> and <a href="mailto:prithvi.kharje@somaiya.edu">Prithvi Kharje</a></strong></p>
