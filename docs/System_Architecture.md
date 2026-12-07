# Serialization-Benchmark: System Architecture

## 1. Executive Architectural Overview

**Serialization-Benchmark** is an empirical benchmarking, performance profiling, and decision-analysis suite for quantifying data serialization trade-offs in distributed systems.

Modern distributed architectures (cloud-native microservices, IoT telemetry meshes, edge-to-cloud gateways, and mobile applications) face a trade-off between:
- **Compute Cost**: The CPU cycles, instruction cache footprint, and memory allocations required to encode in-memory application objects into bytes and decode them upon arrival.
- **Network Transmission Cost**: The wire byte overhead, latency, packet serialization delay, and bandwidth costs incurred while transferring payloads across network links.

The interactive `BenchmarkPipeline` defaults to three canonical formats (`json`, `json_gzip`, `messagepack`), while `SerializerRegistry` and the research experiment suite (`code/scripts/run_full_experiments.py`) evaluate all six formats: `json`, `json_orjson`, `json_gzip`, `json_zstd`, `messagepack`, and `messagepack_gzip`.

To support portable, user-space evaluation without requiring root/administrator OS privileges (such as Linux `tc`/`netem` or Windows kernel packet-filter drivers; CI-tested on `ubuntu-latest` across Python 3.11–3.14 and locally verified on Windows 11, while macOS remains unverified), Serialization-Benchmark implements an **in-process, application-layer Token-Bucket Network Simulation Controller**, monotonic timing (`time.perf_counter_ns`), memory tracing (`tracemalloc`), process accounting (`psutil`), and a **3-Zone Decision Framework** backed by closed-form break-even mathematics and physical battery energy modeling.

---

## 2. End-to-End System Architecture

The following diagram maps every active subsystem, component, interface, and storage entity across Serialization-Benchmark:

```mermaid
flowchart TB
    subgraph Client_Layer ["Client & Interaction Layer"]
        UI["Web Dashboard UI<br/>(Vanilla HTML5 / CSS3 / ES6)<br/><i>dashboard/index.html & script.js</i>"]
        SWAGGER["Interactive OpenAPI Swagger UI<br/>(Clean White Theme)<br/><i>src/api/server.py (GET /docs)</i>"]
        CLI["Standalone CLI Experiment Runner<br/><i>experiments/run_experiment.py</i>"]
        REPRO["Scientific Reproducibility Runner<br/><i>experiments/reproduce.py</i>"]
    end

    subgraph API_Gateway ["API & Ingestion Gateway (FastAPI / Uvicorn - Port 8765)"]
        SERVER["FastAPI Lifespan Server<br/><i>src/api/server.py</i>"]
        CORS["CORSMiddleware<br/>(Wildcard Origin/Headers; GET/POST/DELETE/OPTIONS)"]
        ROUTER["REST API Router (37 Endpoints)<br/><i>src/api/routes.py</i>"]
        CLIENT["Async HTTP Benchmark Client<br/><i>src/api/client.py (HTTPX Engine)</i>"]
    end

    subgraph Orchestration_Engine ["Benchmark Orchestration Engine"]
        RUNNER["Benchmark Runner<br/><i>src/benchmark/runner.py</i>"]
        POOL["Worker Thread Pool<br/><i>concurrent.futures.ThreadPoolExecutor</i>"]
        MATRIX["Cartesian Matrix Builder<br/><i>src/benchmark/experiment.py</i>"]
        TIMER["Precision Monotonic Timer<br/><i>src/benchmark/timer.py (perf_counter_ns)</i>"]
    end

    subgraph Serialization_Subsystem ["Serialization Subsystem (Strategy Pattern)"]
        REGISTRY["Serializer Registry Factory<br/><i>src/serialization/registry.py</i>"]
        BASE["BaseSerializer Interface<br/><i>src/serialization/base.py</i>"]
        JSON_SER["JSONSerializer<br/><i>json_serializer.py</i>"]
        GZIP_SER["GzipJSONSerializer (Level 6)<br/><i>gzip_json.py</i>"]
        MSGPACK_SER["MessagePackSerializer<br/><i>messagepack_serializer.py</i>"]
    end

    subgraph Data_Synthesis ["Workload & Data Synthesis Subsystem"]
        WORKLOADS["30 Canonical Workload Presets<br/><i>src/data/workloads.py</i>"]
        GENERATOR["Seeded Synthetic Data Generator<br/><i>src/data/generator.py</i>"]
        CUSTOM["Custom Workload Ingestion<br/><i>POST /api/workloads/upload</i>"]
        VALIDATOR["Deep Semantic Round-Trip Validator<br/><i>src/data/validator.py</i>"]
    end

    subgraph Network_Simulation ["Application-Layer Network Simulation"]
        NET_CTRL["Network Controller Context Manager<br/><i>src/network/controller.py</i>"]
        PROFILES["Network Profile Registry<br/><i>src/network/profiles.py</i><br/>(FAST, MODERATE, SLOW, VERY_SLOW)"]
        TOKEN_BUCKET["_TokenBucket Rate Limiter<br/>(Thread-Safe Pacing)"]
        LATENCY_INJECT["Propagation Latency Injector<br/><i>time.sleep(latency_sec)</i>"]
        OVERHEAD["SimulationOverhead Tracker<br/>(Tracks & Isolates Sleep Delay)"]
    end

    subgraph Instrumentation_Layer ["Hardware Metrics & Profiling Pipeline"]
        COLLECTOR["Metrics Collector<br/><i>src/metrics/collector.py</i>"]
        LAT_REC["Latency Decomposer<br/><i>src/metrics/latency.py</i>"]
        SIZE_REC["Payload Size Analyzer<br/><i>src/metrics/size.py</i>"]
        RES_REC["CPU & RSS Resource Monitor<br/><i>src/metrics/resources.py (psutil)</i>"]
        HEAP_PROF["Heap & Allocation Profiler<br/><i>src/metrics/memory_profile.py (tracemalloc)</i>"]
    end

    subgraph Analytical_Engine ["Analytical Decision & Modeling Engine"]
        DECISION["3-Zone Decision Framework<br/><i>src/analysis/decision_model.py</i><br/>(Zone 1: <5%, Zone 2: 5-20%, Zone 3: >=20%)"]
        REGIME["Performance Regime Classifier<br/>(Network-Bound vs. CPU-Bound vs. Balanced)"]
        BREAKEVEN["Break-Even Bandwidth & Payload Engine<br/><i>src/analysis/breakeven.py (B_BE, S_BE)</i>"]
        ENERGY["Physical Energy & Battery Model<br/><i>src/analysis/energy_model.py (Joules, mAh)</i>"]
        SURFACE["3D Manifold & 5-Axis Radar Engine<br/><i>src/analysis/surface_radar.py</i>"]
        STATS["Statistical Significance Engine<br/><i>src/analysis/statistics.py (CI, Cohen's d)</i>"]
    end

    subgraph Storage_Layer ["Persistence, Reporting & Artifact Subsystem"]
        WRITER["Atomic Streaming Result Writer<br/><i>src/benchmark/result_writer.py</i>"]
        HIST["History Manager (RLock Guarded)<br/><i>src/benchmark/history.py</i>"]
        TABLE_GEN["Publication Tables Compiler (Tables 1-7)<br/><i>src/analysis/tables.py</i>"]
        PLOT_GEN["Automated Plotting Engine (Charts 1-10)<br/><i>src/analysis/plots.py (Headless Agg)</i>"]
        PDF_GEN["ReportLab PDF Manuscript Generator<br/><i>src/analysis/pdf_report.py</i>"]
        LATEX_GEN["IEEEtran LaTeX Manuscript Package<br/><i>src/analysis/latex_report.py</i>"]
        RAW_FILES[("Raw CSV & JSONL Results<br/><i>data/results/raw/</i>")]
        HIST_FILE[("History Database<br/><i>data/history/benchmark_history.json</i>")]
        TABLE_FILES[("CSV & Markdown Tables<br/><i>results/tables/</i>")]
        PLOT_FILES[("PNG Research Charts<br/><i>plots/</i>")]
    end

    %% Client Interactions
    UI -->|REST / JSON & Polling (250ms)| ROUTER
    SWAGGER -->|Interactive Schema Harness| ROUTER
    CLI -->|Direct In-Process Call| RUNNER
    REPRO -->|Reproducibility Suite| RUNNER

    %% Gateway to Orchestration
    SERVER --> CORS --> ROUTER
    ROUTER -->|Launch Session| RUNNER
    ROUTER -->|Ingest Payload POST /data| REGISTRY
    ROUTER -->|Query History| HIST
    ROUTER -->|Compute Decision & Break-Even| DECISION
    ROUTER -->|Model Battery Depletion| ENERGY
    ROUTER -->|Execute Memory Profiling| HEAP_PROF
    CLIENT -->|Simulated HTTP Requests| SERVER

    %% Runner Flow
    RUNNER --> MATRIX
    RUNNER --> POOL
    RUNNER --> TIMER
    RUNNER --> GENERATOR
    RUNNER --> REGISTRY
    RUNNER --> NET_CTRL
    RUNNER --> VALIDATOR
    RUNNER --> COLLECTOR
    RUNNER --> WRITER

    %% Subsystem Details
    REGISTRY --> BASE
    BASE --> JSON_SER
    BASE --> GZIP_SER
    BASE --> MSGPACK_SER
    GENERATOR --> WORKLOADS
    CUSTOM --> WORKLOADS
    NET_CTRL --> PROFILES
    NET_CTRL --> TOKEN_BUCKET
    NET_CTRL --> LATENCY_INJECT
    NET_CTRL --> OVERHEAD
    COLLECTOR --> LAT_REC
    COLLECTOR --> SIZE_REC
    COLLECTOR --> RES_REC

    %% Analysis and Storage
    WRITER --> RAW_FILES
    RUNNER --> HIST
    HIST --> HIST_FILE
    RAW_FILES --> TABLE_GEN
    RAW_FILES --> PLOT_GEN
    RAW_FILES --> DECISION
    RAW_FILES --> BREAKEVEN
    RAW_FILES --> PDF_GEN
    RAW_FILES --> LATEX_GEN
    DECISION --> REGIME
    DECISION --> STATS
    BREAKEVEN --> STATS
    TABLE_GEN --> TABLE_FILES
    PLOT_GEN --> PLOT_FILES
```

---

## 3. Subsystem Breakdown & Implementation Mechanics

### 3.1 Client & Presentation Layer

#### 3.1.1 Web Dashboard (`dashboard/index.html`, `dashboard/style.css`, `dashboard/script.js`)
- **Zero-Dependency Architecture**: Built using standard HTML5, CSS custom properties, and ES6 JavaScript without external packaging or runtime overhead.
- **State Machine & Execution Telemetry**:
  - Maintains state for selected workloads, formats, network profiles, and concurrency workers.
  - Interacts with `POST /api/benchmark/run` to initiate runs.
  - Automatically polls `GET /api/benchmark/status` and `GET /api/benchmark/logs` at 250ms intervals during execution.
  - Renders dynamic Git-DAG progress nodes, live console stream, and real-time ETA calculation.
- **Integrated Interactive Tooling**:
  - **Dynamic Break-Even Bandwidth Calculator**: Interactive sliders calculate $B_{BE}$ and render real-time crossover curves.
  - **3-Zone Decision Framework Viewer**: Displays format classification (No Switch, Evaluate, Switch) and regime bottlenecks.
  - **Physical Energy & Battery Simulator**: Visualizes power consumption and battery percentage depletion across device architectures and radio types.
  - **Memory & Heap Allocation Inspector**: Visualizes peak memory allocations and RSS growth.
  - **Publication Exporter**: 1-click downloads for raw CSV, Tables 1–7 (Markdown/CSV), Charts 1–10 (PNG), ReportLab PDF, and IEEE LaTeX packages.

#### 3.1.2 Custom OpenAPI Swagger Documentation (`src/api/server.py:SWAGGER_DOCS_HTML`)
- High-performance, clean white-mode documentation interface embedded directly at `/docs`.
- Features copyable terminal commands, schema inspectors, and live "Try it out" execution.

---

### 3.2 API Layer & Ingestion Harness (`src/api/`)

#### 3.2.1 FastAPI Server & Lifespan Controller (`src/api/server.py`)
- Configured with non-blocking ASGI event loops via Uvicorn.
- **Lifespan Manager**: An asynchronous lifespan context manager initializes shared resources and detects whether the server is launched interactively. In interactive mode, it spawns a background thread that awaits server readiness and automatically launches the user's default browser to `http://127.0.0.1:8765/dashboard/`.
- **CORS Middleware**: Implements `CORSMiddleware` with `allow_origins=["*"]`, `allow_methods=["GET", "POST", "DELETE", "OPTIONS"]`, `allow_headers=["*"]`, and `allow_credentials=False` (Starlette default, omitted in config) to enable programmatic access from local dashboards or notebooks.
- **Dual Operating Modes**:
  1. *Standalone Mode*: Invoked via `python -m uvicorn src.api.server:app --port 8765 --reload`.
  2. *Programmatic Mode*: Invoked in Python code via the `BenchmarkServer` class as a context manager:
     ```python
     with BenchmarkServer(host="127.0.0.1", port=8765) as server:
         # Server runs in daemon thread
         client.post(server.base_url + "/data", ...)
     ```

#### 3.2.2 REST API Router (`src/api/routes.py`)
Houses 37 REST API endpoints covering experiment orchestration, status polling, workload inspection, memory profiling, battery modeling, table generation, and history persistence.

#### 3.2.3 Asynchronous HTTP Client (`src/api/client.py`)
- Employs `httpx.AsyncClient` with custom keep-alive connection pooling.
- Attaches the `X-Serializer-Format` header to outgoing binary streams and captures client-side transmission timings.

---

### 3.3 Benchmark Orchestration Engine (`src/benchmark/`)

#### 3.3.1 Benchmark Runner (`src/benchmark/runner.py`)
The primary execution orchestrator:
1. **Matrix Construction**: Computes the Cartesian product $\mathcal{W} \times \mathcal{F} \times \mathcal{N} \times \mathcal{R}$.
2. **Worker Concurrency**: Uses `concurrent.futures.ThreadPoolExecutor` to distribute matrix cells across configurable parallel worker threads (`1`, `2`, `4`, or `8`).
3. **Execution Pipeline per Cell**:
   - Executes $k$ warm-up iterations (discarded from metrics to eliminate cold-start cache skew).
   - Executes $N$ measured iterations.
   - Measures serialization duration via `PrecisionTimer`.
   - Passes bytes through the `NetworkController` context manager for bandwidth throttling and latency injection.
   - Deserializes bytes on the receiving boundary.
   - Validates round-trip data equality using `src/data/validator.py`.
   - Queries `psutil` for CPU percentage and RSS memory.
   - Constructs a unified `MetricRecord`.
   - Streams the record immediately to disk via `ResultWriter`.

#### 3.3.2 Precision Timer (`src/benchmark/timer.py`)
- Wraps Python's `time.perf_counter_ns()` monotonic performance counter.
- Uses the highest-resolution monotonic clock exposed by Python's timing implementation and the underlying OS/platform (rather than assuming a fixed hardware timer such as TSC or HPET).
- Provides monotonic elapsed-time measurement immune to wall-clock adjustments and NTP stepping, though OS scheduling delays and context switches still affect measured wall-clock durations.

---

### 3.4 Serialization Subsystem (`src/serialization/`)

The serialization subsystem implements the **Strategy Pattern** governed by an abstract base interface.

```mermaid
classDiagram
    class BaseSerializer {
        <<abstract>>
        +name: str*
        +serialize(data: dict|list) bytes*
        +deserialize(payload: bytes) dict|list*
    }
    class JSONSerializer {
        +name: str = "json"
        +serialize(data) bytes
        +deserialize(payload) dict|list
    }
    class GzipJSONSerializer {
        +name: str = "json_gzip"
        +compresslevel: int = 6
        +serialize(data) bytes
        +deserialize(payload) dict|list
    }
    class MessagePackSerializer {
        +name: str = "messagepack"
        +serialize(data) bytes
        +deserialize(payload) dict|list
    }
    class SerializerRegistry {
        -_serializers: dict
        +register(serializer)
        +get(name) BaseSerializer
        +list_serializers() list
    }

    BaseSerializer <|-- JSONSerializer
    BaseSerializer <|-- GzipJSONSerializer
    BaseSerializer <|-- MessagePackSerializer
    SerializerRegistry o-- BaseSerializer
```

#### 3.4.1 JSONSerializer (`src/serialization/json_serializer.py`)
- **Encoding**: Uses `json.dumps(data, separators=(',', ':'), ensure_ascii=False).encode('utf-8')`. Stripping whitespace delimiters produces the most compact valid textual representation.
- **Decoding**: Uses `json.loads(payload.decode('utf-8'))`.
- **Characteristics**: High CPU throughput, zero compression, universal interoperability.

#### 3.4.2 GzipJSONSerializer (`src/serialization/gzip_json.py`)
- **Encoding**: Produces compact UTF-8 JSON bytes, then compresses them via `gzip.compress(uncompressed_bytes, compresslevel=6)`.
- **Container Format**: Emits standard RFC 1952 binary headers:
  - Header Magic (`0x1F`, `0x8B`).
  - Compression Method (`0x08` for DEFLATE).
  - 10-byte header, compressed DEFLATE blocks, 32-bit CRC-32 checksum, and 32-bit uncompressed size trailer.
- **Decoding**: Decompresses using `gzip.decompress(payload)` and parses with `json.loads()`.
- **Level Selection**: Level 6 provides the optimal Pareto balance between CPU compression speed and byte reduction.

#### 3.4.3 MessagePackSerializer (`src/serialization/messagepack_serializer.py`)
- **Encoding**: Invokes C-accelerated `msgpack.packb(data, use_bin_type=True)`.
- **Format Structure**:
  - Replaces JSON textual field keys with length-prefixed binary strings (`fixstr`, `str 8/16/32`).
  - Directly encodes numeric integers and floats into compact binary bit patterns (e.g., `positive fixint` 1 byte, `float 64` 9 bytes) without converting to decimal ASCII strings.
- **Decoding**: Invokes `msgpack.unpackb(payload, raw=False)` reconstructing native Python types.

#### 3.4.4 Serializer Registry (`src/serialization/registry.py`)
Thread-safe singleton factory enabling dynamic lookup by format name (`json`, `json_gzip`, `messagepack`, `messagepack_gzip`, `json_orjson`, `json_zstd`) or MIME type (`application/json`, `application/gzip`, `application/x-msgpack`, `application/zstd`).

---

### 3.5 Network Simulation Subsystem (`src/network/`)

To support portable execution across platforms without requiring OS-level kernel modules or root access (tested in CI on Ubuntu Linux and verified locally on Windows 11), Serialization-Benchmark implements an **application-layer token-bucket simulation engine**.

```mermaid
flowchart TD
    START["Enter with controller.active(profile):"] --> INJECT_LAT["Latency Injection Phase<br/>time.sleep(profile.latency_sec)"]
    INJECT_LAT --> RECORD_LAT["overhead.total_latency_injected_sec += latency_sleep"]
    RECORD_LAT --> SEND["throttle_send(payload_bytes)"]

    subgraph Token_Bucket_Loop ["Token-Bucket Rate Limiter"]
        TIME_CHECK["Query time.perf_counter()"] --> CALC_REFILL["Refill tokens: elapsed * rate_bytes_per_sec"]
        CALC_REFILL --> CAP["Cap tokens at max_tokens (1-sec burst)"]
        CAP --> CHECK_TOKENS{"tokens >= payload_bytes?"}
        CHECK_TOKENS -- Yes --> CONSUME["tokens -= payload_bytes<br/>Return sleep_sec = 0"]
        CHECK_TOKENS -- No --> DEFICIT["deficit = payload_bytes - tokens<br/>sleep_sec = deficit / rate_bytes_per_sec"]
        DEFICIT --> SLEEP["time.sleep(sleep_sec)"]
        SLEEP --> RESET_TOKENS["tokens = 0<br/>Return sleep_sec"]
    end

    SEND --> Token_Bucket_Loop
    CONSUME --> RECORD_THROTTLE["overhead.total_throttle_sleep_sec += sleep_sec"]
    RESET_TOKENS --> RECORD_THROTTLE
    RECORD_THROTTLE --> EXIT["Exit context manager: normal unthrottled state restored"]
```

#### 3.5.1 Token-Bucket Mechanics (`_TokenBucket`)
- **Rate Calculation**: Profile bandwidth $B_{\text{Mbps}}$ is converted to bytes per second:
  $$\text{rate\_bytes\_per\_sec} = \frac{B_{\text{Mbps}} \times 1,000,000}{8}$$
- **Bucket Capacity**: Initialized to 1 second worth of transmission tokens to model standard network interface burst tolerance.
- **Token Consumption**: When $S$ payload bytes are sent:
  1. Elapsed time since last refill replenishes tokens:
     $$\text{tokens} = \min(\text{max\_tokens}, \text{tokens} + \Delta t \times \text{rate})$$
  2. If tokens $\ge S$, tokens are deducted immediately with zero sleep.
  3. If tokens $< S$, the deficit is calculated, and the calling thread sleeps:
     $$\Delta t_{\text{sleep}} = \frac{S - \text{tokens}}{\text{rate}}$$
- **Overhead Accounting**: `SimulationOverhead` tracks exact sleep durations, ensuring simulation latency is cleanly isolated from pure CPU serialization execution times.

---

### 3.6 Metrics & Hardware Profiling Subsystem (`src/metrics/`)

Serialization-Benchmark collects fine-grained telemetry through four specialized collectors aggregated by `MetricsCollector`:

1. **Latency Tracker (`src/metrics/latency.py`)**: Records $T_{ser}$, $T_{comp}$, $T_{net}$, $T_{decomp}$, $T_{deser}$, and $T_{e2e}$.
2. **Size Tracker (`src/metrics/size.py`)**: Measures raw payload bytes, uncompressed baseline bytes, compression ratio, byte savings, and payload reduction percentage.
3. **Resource Monitor (`src/metrics/resources.py`)**: Samples OS-level CPU user/kernel seconds and process resident set size (RSS) via `psutil`.
4. **Memory Profiler (`src/metrics/memory_profile.py`)**:
   - Uses Python's native `tracemalloc` to record peak heap allocations and allocation counts during isolated encoding and decoding phases.
   - Enforces explicit garbage collection (`gc.collect()`) before and after profiling passes to establish a clean memory baseline.

---

### 3.7 Analytical Decision & Modeling Engine (`src/analysis/`)

```mermaid
flowchart TD
    RAW_METRICS["Raw MetricRecord Stream"] --> STATS_ENG["Statistical Aggregator<br/>(Mean, Median, 95% CI, Cohen's d)"]
    STATS_ENG --> COMP["Format Comparison Pairings<br/>(JSON vs. MsgPack / JSON vs. GZIP)"]

    subgraph Analytical_Trio ["Three-Pillar Analysis Engine"]
        COMP --> DEC_FRAME["3-Zone Decision Framework<br/><i>src/analysis/decision_model.py</i>"]
        COMP --> BREAK_EVEN["Break-Even Bandwidth Engine<br/><i>src/analysis/breakeven.py</i>"]
        COMP --> BATTERY_MOD["Battery & Energy Model<br/><i>src/analysis/energy_model.py</i>"]
    end

    DEC_FRAME --> CLASSIFY_ZONE{"Relative Gain (%)"}
    CLASSIFY_ZONE -- "< 5%" --> ZONE1["Zone 1: NO SWITCH<br/>(Stay with JSON)"]
    CLASSIFY_ZONE -- "5% - 20%" --> ZONE2["Zone 2: EVALUATE<br/>(Check Workload Regime)"]
    CLASSIFY_ZONE -- ">= 20%" --> ZONE3["Zone 3: SWITCH<br/>(Switch to Alternative)"]

    ZONE2 --> REGIME_CHECK{"Compare Time Saved vs. CPU Overhead"}
    REGIME_CHECK -- "|Net Saved| > |CPU Overhead| * 2" --> REG_NET["Network-Bound Regime<br/>(Recommend Switch)"]
    REGIME_CHECK -- "|CPU Overhead| > |Net Saved| * 2" --> REG_CPU["CPU-Bound Regime<br/>(Stay with JSON)"]
    REGIME_CHECK -- "Else" --> REG_BAL["Balanced Regime<br/>(Context-Dependent)"]
```

#### 3.7.1 The 3-Zone Decision Framework
Classifies format comparisons against the JSON baseline into three definitive zones:
- **Zone 1: No Switch** (Relative Gain $< 5\%$): Latency savings are negligible ($< 5\%$). Uncompressed JSON is recommended to preserve human readability and zero CPU compression overhead.
- **Zone 2: Evaluate** ($5\% \le \text{Relative Gain} < 20\%$): Trade-off depends on system bottleneck:
  - *Network-Bound*: Bandwidth savings dominate ($|T_{net,\text{saved}}| > |T_{cpu,\text{overhead}}| \times 2$); format switch is recommended.
  - *CPU-Bound*: Encoding overhead dominates ($|T_{cpu,\text{overhead}}| > |T_{net,\text{saved}}| \times 2$); stay with JSON.
  - *Balanced*: Neither bottleneck dominates; context-dependent.
- **Zone 3: Switch** ($\text{Relative Gain} \ge 20\%$): Significant latency and throughput advantage ($\ge 20\%$); format switch is strongly recommended.

#### 3.7.2 Break-Even Bandwidth Engine
Computes the exact network speed threshold $B_{BE}$ (in Mbps, with payload sizes in bytes and $\Delta T_{cpu} = \Delta T_{cpu,\text{ms}} / 1000$ in seconds) where network transfer savings equal CPU overhead:

$$B_{BE}\text{ (Mbps)} = \frac{(S_{\text{JSON}} - S_{\text{alt}}) \times 8}{\Delta T_{cpu} \times 1{,}000{,}000}$$

- In `scripts/run_statistical_analysis.py`, $\Delta T_{cpu}$ is the difference in medians of summed stage processing time `t_cpu_ms` (`t_s_ms + t_c_ms + t_dc_ms + t_d_ms` measured via `time.perf_counter_ns()`), distinct from `psutil` process CPU time (`total_cpu_ms`).
- In `src/api/routes.py` (`/api/decision/calculate`), $\Delta T_{cpu}$ uses $(T_{ser,\text{MP}} + T_{deser,\text{MP}}) - (T_{ser,\text{JSON}} + T_{deser,\text{JSON}})$ for `JSON vs. MessagePack` and isolated $(T_{comp,\text{GZIP}} + T_{decomp,\text{GZIP}})$ for `JSON vs. GZIP`.
- In `src/analysis/breakeven.py`, `compute_breakeven_json_vs_gzip` uses `GzipJSONSerializer`'s folded $(T_{ser,\text{GZIP}} + T_{deser,\text{GZIP}})$.

- **Case A ($S_{\text{JSON}} > S_{\text{alt}}$ and $\Delta T_{cpu} > 0$, smaller & slower):** Below $B_{BE}$, network transfer dominates (**Alternative is faster**); above $B_{BE}$, CPU compute dominates (**JSON is faster**).
- **Case B ($S_{\text{JSON}} < S_{\text{alt}}$ and $\Delta T_{cpu} < 0$, larger & faster):** Above $B_{BE}$, faster CPU processing outweighs the larger wire payload (**Alternative is faster**); below $B_{BE}$, **JSON is faster**.
- **No Valid Crossover (`None` / `null`):** Returned when either delta is zero, deltas have opposite signs (strict dominance), or inputs are non-finite.

#### 3.7.3 Physical Energy & Battery Simulator
Combines CPU processing power and RF transceiver electrical dissipation across device architectures:
- **Device Profiles**:
  - *Mobile Smartphone* (ARM Cortex-A55 / A78, 1.4W CPU, 4000 mAh battery @ 3.85V = 55,440 J).
  - *IoT Edge Sensor* (Low-Power ARM Cortex-M, 0.25W CPU, 1200 mAh battery @ 3.7V = 15,984 J).
  - *Edge Gateway* (Intel/AMD x86_64, 15W CPU, 20000 mAh battery @ 11.1V = 799,200 J).
- **Radio Interfaces**:
  - *5G NR*: 1.8W TX power, 0.6W tail power, 80ms RRC connected tail duration.
  - *4G / LTE*: 1.2W TX power, 0.45W tail power, 200ms RRC tail duration.
  - *Wi-Fi 6*: 0.55W TX power, 0.10W tail power, 20ms tail duration.

---

### 3.8 Storage & Artifact Generation Layer (`src/analysis/`, `src/benchmark/`)

1. **Atomic Result Writer (`src/benchmark/result_writer.py`)**:
   - Streams `MetricRecord` rows to disk immediately upon completion.
   - Writes to a temporary file (`.tmp_xxx`) before executing an atomic rename (`os.replace`), guaranteeing zero partial file corruption in the event of an interruption.
   - Emits wide columnar CSV (`data/results/raw/{exp_id}_{ts}.csv`) and line-delimited JSON (`{exp_id}_{ts}.jsonl`).
2. **History Persistence (`src/benchmark/history.py`)**:
   - Manages calculation history in `data/history/benchmark_history.json`.
   - Guarded by a process-wide reentrant lock (`threading.RLock`) to guarantee thread-safe read-modify-write cycles.
3. **Automated Table Generator (`src/analysis/tables.py`)**:
   - Compiles Tables 1 through 7 simultaneously as CSV and GitHub-flavored Markdown in `results/tables/`.
4. **Plotting Engine (`src/analysis/plots.py`)**:
   - Generates Charts 1 through 10 in `plots/` under the non-interactive `Agg` Matplotlib backend.
5. **Publication Compilers (`src/analysis/pdf_report.py`, `latex_report.py`)**:
   - Compiles full multi-page PDF research manuscripts via ReportLab.
   - Generates IEEEtran-compliant LaTeX manuscript bundles (`main.tex` / `serialization_benchmark_paper.tex` with embedded tables and BibTeX citations).

---

## 4. Concurrency Model & Thread Safety

| Boundary | Synchronization Mechanism | Architectural Guarantee |
| :--- | :--- | :--- |
| **Worker Threads** | `concurrent.futures.ThreadPoolExecutor` | Distributes matrix cells across 1–8 worker threads. |
| **History Storage** | `threading.RLock` in `history.py` | Prevents race conditions during concurrent benchmark or calculator history writes. |
| **Token-Bucket Pacer** | `threading.Lock` in `_TokenBucket` | Prevents clock skew and token corruption during concurrent byte consumption. |
| **Raw Result Files** | Atomic File Replacement (`tempfile` $\to$ `os.replace`) | Guarantees readers never encounter partial or corrupt CSV/JSONL records. |
| **Headless Plotting** | `matplotlib.use("Agg")` | Prevents GUI main-thread assertions in multi-threaded API contexts. |

---

## 5. Directly Measured vs. Derived / Estimated Metrics

Serialization-Benchmark maintains strict boundaries between physical observations and mathematical models:

| Classification | Metrics Included | Measurement Technique |
| :--- | :--- | :--- |
| **Directly Measured** | $T_{ser}$, $T_{deser}$ (stage wall-clock durations), Payload Bytes, Original Bytes, Peak Heap Memory, Process RSS, OS Process CPU Time (`total_cpu_ms`) | High-resolution monotonic clocks (`time.perf_counter_ns`), `tracemalloc`, and OS process probes (`psutil`) |
| **Simulated (Direct)**| $T_{net}$ (Network Delay) | Application-layer token-bucket byte pacing + injected sleep latency |
| **Derived / Calculated** | $T_{e2e}$, $T_{proc}$, Relative Gain (%), Compression Ratio, Bytes Saved | Mathematical summation, ratios, and percentages |
| **Mathematical Models** | Break-Even Bandwidth ($B_{BE}$), Break-Even Payload ($S_{BE}$) | Closed-form calculus balancing compute cost against network transit |
| **Physical Hardware Models** | Energy (Joules), Energy Density ($\mu Wh$), Battery Depletion (%) | Parametric hardware models combining measured time with device/radio electrical profiles |
| **Algorithmic Classification** | Decision Zone (1, 2, 3), Workload Regime (Network, CPU, Balanced) | Rule-based decision framework evaluating relative gain and compute-to-network ratios |

---

## 6. Cross-References

- [End-to-End Data Flow](Data_flow.md)
- [Entity & Structure Relationships](Entity-Relation.md)
- [User Guide](Guide.md)
- [REST API Reference](API_Reference.md)
- [Benchmark Methodology](Benchmark_Methodology.md)
- [Metrics Glossary](Metrics_Glossary.md)
