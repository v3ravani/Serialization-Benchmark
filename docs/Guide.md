# Serialization-Benchmark: User & Operator Guide

## 1. Introduction

Welcome to **Serialization-Benchmark**, an empirical benchmarking, performance profiling, and decision-analysis suite for evaluating data serialization formats (**JSON**, **orjson**, **GZIP-JSON**, **Zstd-JSON**, **MessagePack**, and **MessagePack+GZIP**; with `json`, `json_gzip`, and `messagepack` selected by default in the interactive dashboard).

This user manual provides operational instructions for launching the application, configuring experimental matrices, monitoring live execution telemetry, interpreting performance metrics, utilizing analytical calculators, and exporting research artifacts.

---

## 2. Launching Serialization-Benchmark

### 2.1 Starting the Interactive Web Dashboard
From the `code/` directory, execute:

```bash
python -m uvicorn src.api.server:app --host 127.0.0.1 --port 8765 --reload
```

#### Startup Lifecycle:
1. Uvicorn initializes the ASGI application and binds to `http://127.0.0.1:8765`.
2. The server lifespan handler detects interactive mode, verifies port binding, and **automatically launches your default browser** directly to:
   ```
   http://127.0.0.1:8765/dashboard/
   ```
3. Interactive Swagger documentation is immediately accessible at:
   ```
   http://127.0.0.1:8765/docs
   ```

---

## 3. Web Dashboard Layout & Interface Architecture

The Serialization-Benchmark web dashboard is divided into three functional zones:

```
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│ [LOGO] SERIALIZATION-BENCHMARK | Serialization Benchmark Suite     [Status: Connected]    │
│ [Dashboard] [Tables 1-7] [3-Zone Decision] [Break-Even] [Battery] [Memory] [History] [Docs]    │
├───────────────────────────────────┬─────────────────────────────────────────────────────────────┤
│ 1. EXPERIMENT CONFIGURATION PANEL │ 2. LIVE EXECUTION & TELEMETRY PANEL                         │
│                                   │                                                             │
│ ── Workload Presets (10 Curated) ── │ ── Git-DAG Execution Progress ───────────────────────────── │
│ [x] flat_small_low    (10 KB)     │ (o) [1/3] flat_small_low | msgpack | SLOW ──▶ (DONE)        │
│ [ ] flat_medium_high  (500 KB)    │ (o) [2/3] flat_small_low | json    | SLOW ──▶ (RUNNING)     │
│ [ ] nested_medium_low (500 KB)    │ (o) [3/3] flat_small_low | gzip    | SLOW ──▶ (PENDING)     │
│ [ Upload Custom JSON Workload ]   │                                                             │
│                                   │ ── Live Telemetry Console ───────────────────────────────── │
│ ── Serialization Formats (6) ──── │ [16:29:15] [SYSTEM] 10 curated workloads catalog ready.     │
│ [x] JSON (Baseline)               │ [16:29:15] Cartesian matrix built: 3 cells (9 runs).        │
│ [x] JSON + orjson                 │ [16:29:15] [67%] Cell 2/3: flat_small_low | json | SLOW     │
│ [x] JSON + GZIP (Level 6)         │                                                             │
│ [ ] JSON + Zstd (Level 3)         │ ── Progress & Action Bar ────────────────────────────────── │
│ [x] MessagePack (Binary)          │ [==========================>          ] 67% | ETA: 0.1s     │
│ [ ] MessagePack + GZIP            │                                                             │
│                                   │ [ START BENCHMARK ]               [ STOP EXECUTION ]        │
│ ── Network Profiles (Interactive) │                                                             │
│ [ ] FAST      (1000 Mbps, 1ms)    │                                                             │
│ [ ] MODERATE  (100 Mbps, 15ms)    │                                                             │
│ [x] SLOW      (10 Mbps, 50ms)     │                                                             │
│                                   │                                                             │
│                                   │                                                             │
│ ── Execution Controls ─────────── │                                                             │
│ Repetitions: [ 3 ]  Warmup: [ 1 ] │                                                             │
│ Worker Threads (Concurrency): [4] │                                                             │
├───────────────────────────────────┴─────────────────────────────────────────────────────────────┤
│ 3. ANALYTICAL SUITE & INTERACTIVE VISUALIZATION TABS                                            │
│                                                                                                 │
│  [ Tables 1-7 ]   [ 3-Zone Decision ]   [ Break-Even ]   [ Battery ]   [ Memory ]   [ Export ]  │
│                                                                                                 │
│  - Tabular Data Views with 1-Click CSV/Markdown Downloads                                       │
│  - 3D Decision Manifold Mesh & 5-Axis Trade-Off Radar Canvas                                    │
│  - Interactive Break-Even Bandwidth & Payload Sliders                                           │
│  - Device Battery Drain Simulator (Mobile ARM, IoT Sensor, Edge x86 across 5G/4G/Wi-Fi)         │
│  - Python Heap Peak Allocation & OS RSS Delta Inspector                                         │
│  - One-Click PDF Research Manuscript & IEEEtran LaTeX Package Exporters                         │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Step-by-Step Practical Tutorials

### Tutorial 1: Running Your First 3-Cell Benchmark
1. In the **Workload Preset** dropdown, select `flat_small_low` (10 KB flat dictionary, low redundancy).
2. Under **Serialization Formats**, select the formats to compare (for example: `JSON (Baseline)`, `JSON + GZIP`, and `MessagePack (Binary)`).
3. Under **Network Profile**, select `SLOW (10 Mbps, 50ms latency)` (10.0 Mbps bandwidth, 50.0 ms one-way propagation latency `latency_ms` in `src/network/profiles.py`, injected by `NetworkController` on the simulated send path).
4. Set **Repetitions** to `3` and **Warmup** to `1`.
5. Set **Worker Threads** to `4`.
6. Click the green **Start Benchmark** button.
7. Observe the **Live Telemetry Console**:
   - The engine automatically runs 1 unrecorded warm-up iteration.
   - The engine computes the 3 Cartesian cells:
     - `flat_small_low` | `messagepack` | `SLOW`
     - `flat_small_low` | `json` | `SLOW`
     - `flat_small_low` | `json_gzip` | `SLOW`
   - The progress bar completes at 100%, and the Git-DAG progress nodes turn green.
8. The metric cards update immediately displaying throughput, end-to-end latency, and relative gain.

---

### Tutorial 2: Uploading & Benchmarking a Custom JSON Dataset
1. In the **Workloads** panel, click **Upload Custom Workload**.
2. In the file picker dialog, select your proprietary JSON file (e.g., an e-commerce order payload or IoT sensor telemetry log up to 50 MB).
3. The server validates the JSON syntax via `POST /api/workloads/upload` and measures its baseline size:
   ```json
   {
     "status": "ok",
     "message": "Custom workload 'custom_telemetry_batch' successfully registered.",
     "workload": {
       "name": "custom_telemetry_batch",
       "filename": "telemetry_batch.json",
       "target_size_kb": 845.2,
       "size_label": "845.2 KB"
     }
   }
   ```
4. The custom workload automatically appears selected in the workload list.
5. Select your desired network profiles (e.g., `MODERATE` and `SLOW`), set repetitions to `5`, and click **Start Benchmark**.
6. Serialization-Benchmark evaluates your actual production data against JSON, Gzip, and MessagePack under exact network link constraints.

---

### Tutorial 3: Using the Interactive Break-Even Calculator
1. Click the **Break-Even** tab in the analytical suite.
2. Adjust the **Payload Size Slider** (from 10 KB to 5000 KB).
3. Adjust the **Network Bandwidth Slider** (from 1 Mbps to 1000 Mbps).
4. The interactive calculator (`GET /api/decision/calculate` in `src/api/routes.py`) computes the closed-form **Break-Even Bandwidth ($B_{BE}$ in Mbps, with payload sizes in bytes and times in seconds)**:
   - For `JSON vs. MessagePack` (full encode/decode CPU difference):
     $$B_{BE}\text{ (Mbps)} = \frac{(S_{\text{JSON}} - S_{\text{MP}}) \times 8}{\left((T_{ser,\text{MP}} + T_{deser,\text{MP}}) - (T_{ser,\text{JSON}} + T_{deser,\text{JSON}})\right) \times 1{,}000{,}000}$$
   - For `JSON vs. Gzip` (isolated compression and decompression stages `t_comp_g + t_decomp_g`):
     $$B_{BE}\text{ (Mbps)} = \frac{(S_{\text{JSON}} - S_{\text{GZIP}}) \times 8}{(T_{comp,\text{GZIP}} + T_{decomp,\text{GZIP}}) \times 1{,}000{,}000}$$
   *(Note: the offline research analysis in `scripts/run_statistical_analysis.py` uses medians of the summed stage processing time `t_cpu_ms` = `t_s_ms + t_c_ms + t_dc_ms + t_d_ms` measured via `time.perf_counter_ns()`, rather than `psutil` process CPU time `total_cpu_ms`.)*
5. **How to Interpret the Result**:
   - **Smaller & Slower alternative** ($S_{\text{JSON}} > S_{\text{alt}}$ and $\Delta T_{cpu} > 0$, e.g., GZIP or slower binary encoding): Below $B_{BE}$, network transmission dominates and the alternative is faster; above $B_{BE}$, CPU overhead dominates and JSON is faster.
   - **Larger & Faster alternative** ($S_{\text{JSON}} < S_{\text{alt}}$ and $\Delta T_{cpu} < 0$): Above $B_{BE}$, faster CPU processing outweighs the larger wire payload and the alternative is faster; below $B_{BE}$, JSON is faster.
   - **`None` / `null` (No Valid Crossover)**: When either delta is zero, when one format is strictly better in both wire size and CPU time, or when inputs are non-finite, no positive crossover bandwidth exists.

---

### Tutorial 4: Modeling Battery Drain for Mobile & IoT Devices
1. Click the **Battery** tab in the analytical suite.
2. Select a **Target Device Architecture**:
   - `Mobile Smartphone (ARM Cortex-A55 / A78)`: 1.4W CPU, 4000 mAh battery @ 3.85V (55,440 Joules).
   - `IoT Edge Sensor (Low-Power ARM Cortex-M)`: 0.25W CPU, 1200 mAh battery @ 3.7V (15,984 Joules).
   - `Edge Gateway (Intel/AMD x86_64)`: 15.0W CPU, 20000 mAh battery @ 11.1V (799,200 Joules).
3. Select an **RF Radio Network Profile**:
   - `5G NR Mobile`: 1.8W TX active power, 0.6W tail power, 80ms RRC connected tail state.
   - `4G / LTE Cellular`: 1.2W TX active power, 0.45W tail power, 200ms RRC tail state.
   - `Wi-Fi 6 (802.11ax)`: 0.55W TX active power, 0.10W tail power, 20ms tail state.
4. Set the **Request Transaction Count** (e.g., `100,000` requests).
5. Inspect the comparative output:
   - Total electrical energy consumed per format in Joules (J).
   - Energy density in micro-Watt-hours ($\mu Wh$).
   - Projected battery percentage loss across the batch.
   - Notice how Gzip saves battery on 5G/4G by keeping the radio active for a shorter duration, despite consuming slightly more CPU power.

---

### Tutorial 5: Profiling Python Heap Memory & RSS Footprint
1. Click the **Memory** tab in the analytical suite.
2. Click **Run Heap Profile**.
3. The server triggers `GET /api/benchmark/memory-profile`, executing isolated memory profiling passes via `tracemalloc` and `psutil`:
   - Enforces `gc.collect()` to establish an unpolluted baseline.
   - Measures peak heap bytes allocated during `serialize()`.
   - Measures peak heap bytes allocated during `deserialize()`.
   - Records OS process Resident Set Size (RSS) deltas.
4. Compare peak heap consumption across formats:
   - MessagePack typically demonstrates the lowest peak heap footprint due to direct binary buffer writing.
   - Gzip exhibits a momentary memory spike during zlib compression window allocation.

---

### Tutorial 6: Exporting Publication Deliverables
Serialization-Benchmark allows 1-click generation of academic publication deliverables:

#### 1. Download Structured Tables (Tables 1–7)
- Click **Export Tables** to download CSV or Markdown versions of:
  - `Table 1`: Experimental Configuration & Dataset Summary.
  - `Table 2`: Encoding, Decoding & Compression Benchmark.
  - `Table 3`: Payload and Network Transmission Benchmark.
  - `Table 4`: End-to-End Performance & Relative Gain Benchmark.
  - `Table 5`: Workload & Network Condition Comparative Benchmark.
  - `Table 6`: Break-Even and Computational Trade-Off Results.
  - `Table 7`: Final Decision Framework Results & Recommendations.

#### 2. Download Research Figures (Charts 1–10)
- Click **Export Plots** to download high-resolution PNG charts:
  - `Chart 1`: Payload Size vs. Original Data Size (`plots/payload/`).
  - `Chart 2`: Serialization/Deserialization Time vs. Payload Size (`plots/performance/`).
  - `Chart 3`: End-to-End Latency vs. Payload Size (`plots/performance/`).
  - `Chart 4`: End-to-End Latency vs. Network Bandwidth (`plots/performance/`).
  - `Chart 5`: End-to-End Latency vs. Network Latency (`plots/performance/`).
  - `Chart 6`: CPU & Memory Usage vs. Payload Size (`plots/resources/`).
  - `Chart 7`: Network Time Saved vs. Additional CPU Cost (`plots/breakeven/`).
  - `Chart 8`: Relative Gain vs. Payload Size with Decision Thresholds (`plots/performance/`).
  - `Chart 9`: Break-Even Crossover Plot (`plots/breakeven/`).
  - `Chart 10`: 2D Decision Boundary Contour (`plots/breakeven/`).

#### 3. Download PDF Report & IEEE LaTeX Package
- Click **Download PDF Report** to download the compiled ReportLab PDF report (`benchmark_report_<id>.pdf`).
- Click **Download LaTeX Package** to download a single `.tex` file (`serialization_benchmark_paper.tex`) or an IEEEtran-compliant ZIP archive (`main.tex`, `references.bib`, tables, and figures).

---

### Tutorial 7: Running Headless CLI Benchmarks & Academic Reproductions
For automated CI/CD pipelines, remote SSH servers, or headless clusters:

#### 1. Run the Full Matrix from CLI (from `code/`)
```bash
python experiments/run_experiment.py --reps 10 --warmup 2 --analyze
```

#### 2. Generate Reports from Existing Raw Results
```bash
python experiments/generate_reports.py --quick
```

#### 3. Reproduce a Single Configuration
```bash
python experiments/reproduce.py --workload flat_medium_high --format messagepack --profile SLOW --reps 5
```

---

## 5. Interpreting Performance Metrics & Architectural Decisions

### 5.1 Throughput vs. Latency
- **End-to-End Latency ($T_{e2e}$)**: Measures the total one-way end-to-end request-path latency (client encode, simulated link transit, and server decode):
  $$T_{e2e} = T_{ser} + T_{net} + T_{deser}$$
- **Throughput**: Maximum sequential transaction capacity for a single client thread:
  $$\text{Throughput} = \frac{1000}{T_{e2e\text{ (ms)}}}\text{ requests/sec}$$

### 5.2 Relative Gain (%)
Measures the percentage latency reduction achieved over the uncompressed JSON baseline:

$$\text{Relative Gain (\%)} = \frac{T_{e2e,\text{JSON}} - T_{e2e,\text{alt}}}{T_{e2e,\text{JSON}}} \times 100\%$$

- **Positive Gain ($> 0\%$)**: The alternative format is faster than JSON.
- **Negative Gain ($< 0\%$)**: The alternative format is slower than JSON (e.g., Gzip on 1 Gbps LAN where CPU compression overhead dominates).

### 5.3 Acting on the 3-Zone Decision Framework
The **3-Zone Decision Framework** translates benchmark numbers into concrete architectural recommendations:

| Decision Zone | Relative Gain Range | Practical Architectural Recommendation |
| :--- | :---: | :--- |
| **Zone 1: No Switch** | Gain $< 5\%$ | **Stay with JSON**. The performance improvement is negligible. Retain JSON to benefit from human readability, schema flexibility, and zero CPU compression overhead. |
| **Zone 2: Evaluate** | $5\% \le \text{Gain} < 20\%$ | **Context-Dependent Decision**: Check the workload regime:<br/>- *Network-Bound*: Bandwidth savings dominate; switch format.<br/>- *CPU-Bound*: Compute overhead dominates; stay with JSON.<br/>- *Balanced*: Balance bandwidth costs against server CPU core licensing. |
| **Zone 3: Switch** | Gain $\ge 20\%$ | **Switch Format**. Unambiguous performance advantage. Adopt MessagePack (for binary simplicity) or Gzip (for text compressibility). |

---

## 6. Managing Historical Experiments

- Click the **History** tab in the navigation bar to review past benchmark runs.
- Every entry stores the timestamp, workload list, format list, network profiles, valid run count, and total duration.
- **Restore Configuration**: Click **Restore** on any historical run to reload its exact parameters into the active configuration panel for reproducible re-testing.
- **Delete Records**: Remove individual historical records or purge the history file via the delete buttons.

---

## 7. Cross-References

- [System Architecture](System_Architecture.md)
- [End-to-End Data Flow](Data_flow.md)
- [Entity & Structure Relationships](Entity-Relation.md)
- [Troubleshooting & Help](Help.md)
- [REST API Reference](API_Reference.md)
