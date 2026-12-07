# Serialization-Benchmark: Installation & Setup Guide

## 1. Overview

This document provides a comprehensive, step-by-step installation and environment setup guide for **Serialization-Benchmark**. It covers system prerequisites, dependency management, service startup, connectivity verification, running benchmarks, generating reports, troubleshooting common setup pitfalls, and cleaning test artifacts.

Serialization-Benchmark does **not** require any external relational database (e.g., PostgreSQL, MySQL) or caching daemon (e.g., Redis). All runtime persistence is managed via atomic, thread-safe local file storage.

---

## 2. Prerequisites & System Requirements

### 2.1 Supported Platforms
- **CI-Tested Environment**: GitHub Actions `ubuntu-latest` across Python 3.11, 3.12, 3.13, and 3.14.
- **Locally Verified Environment**: Windows 11 64-bit on Python 3.14.6.
- **Unverified Platforms (including macOS and other Linux/Windows versions)**: Not tested in CI or locally verified in this repository. The project includes native and compiled dependencies (`numpy`, `pandas`, `scipy`, `orjson`, `psutil`, `msgpack`, `matplotlib`), so installation on unverified platforms depends on compatible Python wheels and build dependencies being available for that environment.

### 2.2 Python Runtime
- **Required**: Python **3.11.0** or higher.
- **Verified Environment**: Python **3.14.6** on Windows 64-bit.
- **Package Manager**: `pip` (version 23.0+ recommended) and `virtualenv` or `venv`.

### 2.3 Hardware Recommendations
- **CPU**: Dual-core processor minimum (Quad-core or higher recommended for parallel multi-worker benchmarking).
- **RAM**: Minimum 2 GB free physical memory (4 GB recommended when benchmarking large 5000 KB payloads).
- **Disk**: 500 MB free storage for raw result datasets, publication plots, and PDF/LaTeX artifacts.

---

## 3. Installation Steps

### Step 1: Clone or Extract the Repository
The repository is organized into three top-level folders: `code/` (application, webapp, datasets, benchmarks, and tests), `research-paper/` (compiled PDF, LaTeX, figures, and experimental outputs), and `docs/` (documentation).

Open a terminal (PowerShell, Command Prompt, or bash) and navigate into the `code/` directory:

```bash
cd /path/to/Serialization-Benchmark/code
```

### Step 2: Create and Activate an Isolated Virtual Environment

#### On Windows (PowerShell):
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

*(If PowerShell script execution is restricted, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first)*

#### On Windows (CMD):
```cmd
python -m venv .venv
.\.venv\Scripts\activate.bat
```

#### On Linux / macOS (bash / zsh):
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3: Upgrade `pip`
```bash
python -m pip install --upgrade pip
```

### Step 4: Install Dependencies
Install dependencies locally using `pyproject.toml` (works on Python 3.11-3.14, including test dependencies):

```bash
pip install -e ".[dev]"
```

Alternatively, on Python 3.14.6, you can install the pinned dependency list from `requirements.txt`:
```bash
pip install -r requirements.txt
```

#### Core Dependencies Installed:
| Package | Minimum Version | Purpose |
| :--- | :--- | :--- |
| `fastapi` | `0.100.0` | High-performance asynchronous API framework |
| `uvicorn` | `0.22.0` | Production-grade ASGI web server |
| `httpx` | `0.24.0` | Async HTTP client for benchmark dispatch |
| `msgpack` | `1.0.5` | Fast C-accelerated MessagePack binary serialization |
| `orjson` | `3.10.0` | Compiled native JSON serializer |
| `psutil` | `5.9.0` | Process CPU, memory RSS, and resource monitoring |
| `numpy` | `1.24.0` | High-performance array operations and statistics |
| `pandas` | `2.0.0` | Result tabulation, CSV processing, and dataframes |
| `scipy` | `1.10.0` | Statistical significance (mean, 95% CI, effect sizes) |
| `matplotlib` | `3.7.0` | Automated scientific plotting engine (headless `Agg`) |
| `reportlab` | `5.0.0` | PDF research report compilation |
| `pyyaml` | `6.0` | YAML configuration file parsing |
| `pytest` | `7.3.0` | Unit and integration test runner |
| `tabulate` | `0.9.0` | Clean terminal table formatting |
| `zstandard` | `0.23.0` | Fallback Zstandard backend on Python 3.11–3.13 (3.14+ uses stdlib `compression.zstd`) |

---

## 4. Starting the Application

Serialization-Benchmark can be operated in two modes:
1. **Interactive Web Dashboard Mode** (FastAPI server + Browser UI).
2. **Headless CLI Mode** (Terminal experiment runner and report generator).

### 4.1 Starting the Interactive Web Dashboard & API

Execute the following command from the `code/` directory:

```bash
python -m uvicorn src.api.server:app --host 127.0.0.1 --port 8765 --reload
```

#### Startup Behavior:
1. Uvicorn binds to `http://127.0.0.1:8765`.
2. The lifespan handler automatically launches your default operating system browser directly to the Web Dashboard at:
   ```
   http://127.0.0.1:8765/dashboard/
   ```
3. Custom Swagger API documentation is immediately accessible at:
   ```
   http://127.0.0.1:8765/docs
   ```

### 4.2 Verifying Service Connectivity
Open a separate terminal and test the health endpoint using `curl` or PowerShell:

```bash
curl http://127.0.0.1:8765/health
```

Expected JSON Response:
```json
{
  "status": "ok",
  "server": "serialization-benchmark",
  "serializers": ["json", "json_gzip", "json_orjson", "json_zstd", "messagepack", "messagepack_gzip"],
  "timestamp_ns": 1793382555120000000
}
```

Verify available options:
```bash
curl http://127.0.0.1:8765/api/options
```

---

## 5. Running Experiments from the CLI

If you prefer headless execution without a web browser, use the standalone scripts in `experiments/`.

### 5.1 Run the Full Benchmark Matrix
Executes the full experiment defined in `config/experiment.yaml`:

```bash
python experiments/run_experiment.py
```

Optional CLI flags:
```bash
# Quick smoke test with custom repetitions and warmup
python experiments/run_experiment.py --quick --reps 5 --warmup 1 --analyze

# Benchmark an external JSON dataset file
python experiments/run_experiment.py --dataset dataset-research/batches/batch_001.json --reps 3

# Specify custom configuration file and output directory
python experiments/run_experiment.py --config config/experiment.yaml --output data/results
```

### 5.2 Generate Reports and Plots
Compile all 7 publication tables and 10 research charts from existing benchmark runs (or run a quick benchmark):

```bash
python experiments/generate_reports.py --quick
# Or from a specific raw results file:
python experiments/generate_reports.py --input data/results/raw/<run_file>.jsonl
```

Outputs generated:
- `results/tables/table1_config_dataset_summary.csv` & `.md`
- `results/tables/table2_encoding_decoding_compression.csv` & `.md`
- `results/tables/table3_payload_network_transmission.csv` & `.md`
- `results/tables/table4_e2e_relative_gain.csv` & `.md`
- `results/tables/table5_workload_network_comparative.csv` & `.md`
- `results/tables/table6_breakeven_computational_tradeoffs.csv` & `.md`
- `results/tables/table7_decision_framework_recommendations.csv` & `.md`
- `plots/payload/*.png`
- `plots/performance/*.png`
- `plots/resources/*.png`
- `plots/breakeven/*.png`
- `results/reports/benchmark_report_<id>.pdf`
- `results/reports/serialization_benchmark_paper.tex`

### 5.3 Reproduce a Single Benchmark Configuration
To reproduce a specific `(workload, format, profile)` combination:

```bash
python experiments/reproduce.py --workload flat_medium_high --format messagepack --profile SLOW --reps 5
```

### 5.4 Reproduce the Paper Experiments and Analysis
To regenerate the paper's experimental datasets, statistical tables (`../research-paper/research_paper/tables/`), and 300 DPI figures (`../research-paper/research_paper/figures/`), use the scripts under `scripts/`:

```bash
python scripts/run_full_experiments.py   # Runs Exp A, Exp B (incl. authoritative 50-rep sweep), and Exp C
python scripts/run_statistical_analysis.py
python scripts/generate_research_visuals.py
```

Note: `results/tables/` stores interactive dashboard and `experiments/generate_reports.py` exports, whereas `../research-paper/research_paper/tables/` and `../research-paper/research_experiment_outputs/` hold the authoritative 6-format paper outputs.

---

## 6. Running the Test Suite

Serialization-Benchmark includes a comprehensive test suite covering all modules:

```bash
# Run all tests with standard output
python -m pytest

# Run with verbose reporting
python -m pytest -v

# Run a specific test suite
python -m pytest tests/test_serialization.py
python -m pytest tests/test_network.py
python -m pytest tests/test_decision_model.py
python -m pytest tests/test_dashboard_api.py
```

---

## 7. Troubleshooting Common Setup Failures

| Issue | Root Cause | Diagnostic Step | Practical Solution |
| :--- | :--- | :--- | :--- |
| **Port 8765 Already in Use** | Another Uvicorn instance or background service is occupying port 8765. | Windows: `netstat -ano \| findstr :8765`<br/>Linux: `lsof -i :8765` | Kill the PID holding the port (`taskkill /PID <PID> /F` on Windows or `kill -9 <PID>` on Linux), or specify `--port 8766`. |
| **`msgpack` or `psutil` Compilation Errors** | Missing Microsoft C++ Build Tools on Windows when building from sdist. | Pip output shows `error: Microsoft Visual C++ 14.0 or greater is required`. | Upgrade pip (`pip install --upgrade pip`) to ensure pre-compiled binary wheels are pulled, or install *Visual Studio Build Tools* with "Desktop development with C++". |
| **`Matplotlib` GUI Warning / Hang** | Headless server attempting to launch an interactive GUI window. | Logs show `UserWarning: Matplotlib is currently using agg, which is a non-GUI backend`. | Normal behavior. Serialization-Benchmark explicitly forces `matplotlib.use("Agg")` across all modules to guarantee headless server stability. |
| **PowerShell Script Execution Error** | Execution policy prevents running `.venv\Scripts\Activate.ps1`. | Error message: `File cannot be loaded because running scripts is disabled`. | Execute: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in the current PowerShell terminal. |
| **ModuleNotFoundError: No module named 'src'** | Terminal current working directory is not `code/`. | Check `pwd` / `cd`. | Always execute commands from the `code/` directory where `src/` is a direct child folder. |
| **ReportLab Font Missing Warning** | Missing Helvetica standard font metrics on minimal Docker images. | Warning during PDF compilation: `Font Helvetica not found`. | Install system font packages (e.g., `apt-get install fontconfig` on Ubuntu) or use the LaTeX export alternative. |

---

## 8. Resetting the Environment & Cleaning Artifacts

To reset Serialization-Benchmark to a clean pristine state without deleting source code:

### 8.1 Automated Directory Cleanup
Delete generated benchmark runs, temporary tables, plots, and history logs:

#### On Windows (PowerShell):
```powershell
# Remove generated benchmark runs
Remove-Item -Path "data\results\raw\*" -Recurse -Force -ErrorAction SilentlyContinue

# Remove history database
Remove-Item -Path "data\history\benchmark_history.json" -Force -ErrorAction SilentlyContinue

# Remove generated tables
Remove-Item -Path "results\tables\*" -Recurse -Force -ErrorAction SilentlyContinue

# Remove generated plots
Remove-Item -Path "plots\*\*" -Recurse -Force -ErrorAction SilentlyContinue

# Remove compiled Python bytecode
Get-ChildItem -Path . -Include __pycache__, *.pyc -Recurse | Remove-Item -Recurse -Force
```

#### On Linux / macOS (bash):
```bash
# Clean all generated benchmark artifacts and cache
rm -rf data/results/raw/*
rm -f data/history/benchmark_history.json
rm -rf results/tables/*
rm -rf plots/*/*.png
rm -rf results/reports/*
find . -type d -name "__pycache__" -exec rm -rf {} +
find . -type f -name "*.pyc" -delete
```

---

## 9. Cross-References

- [System Architecture](System_Architecture.md)
- [End-to-End Data Flow](Data_flow.md)
- [Configuration Reference](Configuration_Reference.md)
- [User Guide](Guide.md)
- [API Reference](API_Reference.md)
- [Troubleshooting & FAQ](Help.md)
