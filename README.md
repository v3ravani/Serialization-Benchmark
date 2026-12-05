# Serialization Benchmark

An empirical benchmarking harness and interactive web dashboard evaluating JSON, Compressed JSON (GZIP), and MessagePack serialization across varied network profiles and workload structures.

---

## Repository Structure

- `code/` — Application source (`src/`), web dashboard (`dashboard/`), datasets, benchmarks (`experiments/`), and test suite (`tests/`).
- `research-paper/` — Compiled `final_paper.pdf`, LaTeX source, figures, tables, and experimental outputs.
- `docs/` — Architecture, API, setup, methodology, and troubleshooting documentation.

---

## How to Run & Setup

### 1. Get the Repository

#### Option A: Clone with Git
```bash
git clone https://github.com/v3ravani/Serialization-Benchmark.git
cd Serialization-Benchmark/code
```

#### Option B: Import as ZIP in Your IDE
1. On GitHub, click **Code** &rarr; **Download ZIP** (or download the ZIP file).
2. Extract the archive into a folder of your choice.
3. Open your IDE (e.g., VS Code, PyCharm, or Cursor).
4. Select **File &rarr; Open Folder...** and select the extracted `Serialization-Benchmark` directory.
5. Open an integrated terminal in your IDE at the project root.

---

### 2. Set Up a Virtual Environment (Recommended)

**Windows (PowerShell / Command Prompt):**
```bash
python -m venv venv
venv\Scripts\activate
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

---

### 3. Install All Dependencies

Install all project dependencies specified in `requirements.txt`:
```bash
pip install -r requirements.txt
```

---

### 4. Verify All Installations

Run this command in your terminal to verify that all dependencies are properly installed:
```bash
python -c "import fastapi, uvicorn, httpx, psutil, numpy, pandas, scipy, matplotlib, reportlab, msgpack, yaml; print('All dependencies installed successfully!')"
```

---

### 5. Run Pytest (Verify Everything Is Working)

Run the test suite to confirm that all components, serialization algorithms, network emulators, and API endpoints are working properly:
```bash
pytest
```
*Run from `code/` — all 477 tests should pass.*

---

### 6. Start the Server

Start the FastAPI application and backend server:
```bash
python -m uvicorn src.api.server:app --host 127.0.0.1 --port 8765 --reload
```

---

### 7. Go to Frontend

Once the server has started, open your web browser and go to:

👉 **http://127.0.0.1:8765**

- **Interactive Dashboard:** Configure workloads, run benchmarks, and view real-time latency graphs.
- **Break-Even & Decision Calculator:** Model payload sizes against bandwidth in real time.
- **API Documentation (Swagger UI):** Available at **http://127.0.0.1:8765/docs**
- **Technical Documentation:** Available at **http://127.0.0.1:8765/dashboard/docs.html**
