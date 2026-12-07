# Serialization-Benchmark: Comprehensive End-to-End Data Flow

## 1. Overview

This document specifies the end-to-end data lifecycle within **Serialization-Benchmark**'s interactive `BenchmarkPipeline`. It details how benchmark configurations are transformed into execution matrices, how synthetic datasets are generated and scaled, how serialization and network emulation occur, how hardware metrics are sampled, and how raw measurements are validated, persisted, aggregated, and compiled into publication artifacts. (The research scripts under `code/scripts/run_full_experiments.py` run a separate high-repetition loop using per-experiment warmups and decoded `list`/`len` checks.)

---

## 2. Complete Benchmark Execution Sequence

The diagram below maps the complete execution sequence for a single benchmark cell ($\text{Workload} \times \text{Format} \times \text{Network Profile}$) across its warm-up and measured repetitions:

```mermaid
sequenceDiagram
    autonumber
    actor Client as User / Dashboard / CLI
    participant API as FastAPI Gateway (routes.py)
    participant Runner as BenchmarkRunner (runner.py)
    participant Pool as ThreadPoolExecutor
    participant Gen as Synthetic Generator (generator.py)
    participant Ser as Serializer Engine (JSON/GZIP/MsgPack)
    participant Net as NetworkController (controller.py)
    participant Val as RoundTrip Validator (validator.py)
    participant Met as MetricsCollector (collector.py)
    participant Res as Resource Monitor (psutil/tracemalloc)
    participant Disk as ResultWriter (result_writer.py)
    participant Hist as HistoryManager (history.py)

    Client->>API: POST /api/benchmark/run (Config JSON)
    API->>Runner: Initialize ExperimentMatrix
    Runner->>Pool: Distribute Cells to Worker Threads

    Note over Runner,Pool: Phase 1: Warm-Up Execution (Cold-Start Elimination)
    loop For k = 1..warmup_runs (Default: 1-2)
        Runner->>Gen: generate(workload, seed=seed+k)
        Gen-->>Runner: raw_data
        Runner->>Ser: serialize(raw_data)
        Ser-->>Runner: warmup_bytes
        Runner->>Ser: deserialize(warmup_bytes)
        Ser-->>Runner: _
        Note over Runner: Warmup timings and objects discarded
    end

    Note over Runner,Disk: Phase 2: Measured Benchmark Execution
    loop For rep = 1..repetitions (Default: 3-10)
        Runner->>Gen: generate(workload, seed=seed)
        Gen-->>Runner: original_data (Python Dict / List)

        Note over Runner,Ser: Step A: Serialization Timing
        Runner->>Res: Sample pre-run RSS & CPU times
        Runner->>Runner: timer.start()
        Runner->>Ser: serialize(original_data)
        Ser-->>Runner: payload_bytes
        Runner->>Runner: timer.stop() -> t_ser_ms

        Note over Runner,Net: Step B: Network Simulation & Pacing
        Runner->>Net: with controller.active(profile):
        Net->>Net: Injected latency: time.sleep(latency_sec)
        Net->>Net: Token bucket pacing: time.sleep(bytes * 8 / bps)
        Net-->>Runner: payload_bytes transmitted -> t_net_ms

        Note over Runner,Ser: Step C: Deserialization Timing
        Runner->>Runner: timer.start()
        Runner->>Ser: deserialize(payload_bytes)
        Ser-->>Runner: reconstructed_data
        Runner->>Runner: timer.stop() -> t_deser_ms
        Runner->>Res: Sample post-run RSS & CPU times

        Note over Runner,Val: Step D: Deep Semantic Round-Trip Validation
        Runner->>Val: validate(original_data, reconstructed_data)
        Val-->>Runner: valid = True / False

        Note over Runner,Met: Step E: Metric Assembly
        Runner->>Met: build_record(latencies, sizes, resources, valid)
        Met-->>Runner: MetricRecord (29 attributes)

        Note over Runner,Disk: Step F: Atomic Streaming Persistence
        Runner->>Disk: write_record(MetricRecord)
        Disk-->>Disk: Append to data/results/raw/{id}_{ts}.csv & .jsonl
    end

    Runner->>Hist: save_history_entry(RunSummary)
    Hist-->>Hist: Append to data/history/benchmark_history.json
    Runner-->>API: RunSummary (duration, valid_pct, cell_counts)
    API-->>Client: HTTP 200 OK / Live Progress Completed
```

---

## 3. Synthetic Workload Generation & Payload Sizing

### 3.1 Structural Data Archetypes
Serialization-Benchmark synthesizes data across four structural archetypes implemented in `src/data/generator.py`:

```mermaid
flowchart TD
    ARCH["Synthetic Data Archetypes"]
    ARCH --> FLAT["1. Flat Dictionary ('flat')<br/>Scalar key-value pairs (Typical REST API)"]
    ARCH --> NESTED["2. Nested Hierarchy ('nested')<br/>Multi-level trees with arrays (Document DB / Configs)"]
    ARCH --> TEXT["3. Text-Heavy ('text_heavy')<br/>Repetitive text corpora (Logs / Articles / Feeds)"]
    ARCH --> NUMERIC["4. Numeric Arrays ('numeric')<br/>Dense float64/int arrays (Telemetry / Sensor streams)"]
```

#### 1. Flat Dictionary (`flat`)
- **Structure**: Flat key-value map with scalar keys (`field_00000`, `field_00001`...).
- **Field Distribution**: 20% strings, 20% integers, 20% floats, 20% booleans, 20% composite tokens.
- **Representative JSON Output**:
  ```json
  {
    "field_00000": "alpha_bravo",
    "field_00001": 748291,
    "field_00002": 847.1924,
    "field_00003": true,
    "field_00004": "charlie_delta_109",
    "field_00005": "echo_foxtrot"
  }
  ```

#### 2. Nested Hierarchy (`nested`)
- **Structure**: Recursive branch trees containing `id`, `value`, `count`, `active`, `score`, `metadata` tags, and `children` arrays down to `max_depth = 4` with `breadth = 3`.
- **Representative JSON Output**:
  ```json
  {
    "id": "k8f9a2b1",
    "value": "sensor_node_west",
    "count": 4820,
    "active": true,
    "score": 98.421,
    "metadata": {
      "created_at": "2024-08-14",
      "tags": ["telemetry", "production", "gateway"],
      "priority": 1
    },
    "children": [
      {
        "id": "m1b7c4d9",
        "value": "sub_sensor_01",
        "count": 120,
        "active": true,
        "score": 45.120
      }
    ]
  }
  ```

#### 3. Text-Heavy Content (`text_heavy`)
- **Structure**: Simulates unstructured logging and document payloads with high textual repetition.
- **Representative JSON Output**:
  ```json
  {
    "document_id": "doc_928174",
    "paragraphs": [
      "The distributed serialization benchmark evaluates encoding efficiency across varied network constraints...",
      "Compression ratio increases significantly when string entropy decreases across structured payloads..."
    ],
    "word_count": 850
  }
  ```

#### 4. Numeric Arrays (`numeric`)
- **Structure**: High-density numeric structures containing IEEE 754 64-bit floating-point numbers and 64-bit integers.
- **Representative JSON Output**:
  ```json
  {
    "matrix_id": "sensor_grid_5",
    "timestamps": [1793380000, 1793380010, 1793380020],
    "readings": [14.829184719, 14.829184850, 14.829185102],
    "voltages": [3.8491, 3.8488, 3.8482]
  }
  ```

---

### 3.2 Redundancy & Entropy Control

Redundancy controls the vocabulary pool size from which string values are drawn:
- **Low Redundancy**: String pool contains **500 distinct tokens**. High entropy results in poor Gzip compression ratios ($\approx 1.1\times - 1.3\times$).
- **Medium Redundancy**: String pool contains **50 distinct tokens**. Standard commercial REST API entropy ($\approx 2.5\times - 4.0\times$).
- **High Redundancy**: String pool contains **5 distinct tokens**. Highly repetitive data resulting in extreme Gzip compression ($\approx 5.0\times - 15.0\times$).

---

### 3.3 Sizing Algorithm: Approximate vs. Exact Encoded Sizes

The dataset generator scales payload output to approximate target byte boundaries without corrupting JSON syntax:

```mermaid
flowchart TD
    INIT["target_bytes = int(target_size_kb * 1024)"] --> SAMPLE["Generate 1 Field / Record<br/>sample_bytes = len(json.dumps(sample))"]
    SAMPLE --> EST_BATCH["est_remaining = max(1, target_bytes // sample_bytes)<br/>Generate batch of records"]
    EST_BATCH --> MEASURE["current_size = len(json.dumps(data))"]
    MEASURE --> CHECK{"current_size < target_bytes?"}
    CHECK -- Yes --> CALC_STEP["remaining = target_bytes - current_size<br/>step = max(1, remaining // sample_bytes)"]
    CALC_STEP --> APPEND["Append 'step' fields to data"]
    APPEND --> MEASURE
    CHECK -- No --> RETURN["Return synthesized data object<br/>(Size meets or slightly exceeds target)"]
```

#### Why Approximate Sizing is Necessary:
In distributed systems, objects cannot be cut at arbitrary byte offsets (e.g., cutting a JSON string at byte 10,240 would truncate a field name mid-token, producing a syntax error). Serialization-Benchmark scales objects until the serialized size **meets or slightly exceeds** the configured target.

| Workload Tier | Target Sizing | Measured JSON Range | Measured MessagePack Range | Measured Gzip (Med) Range |
| :--- | :---: | :---: | :---: | :---: |
| **Small (Canonical)** | $10\text{ KB}$ | $10,240 - 10,800\text{ B}$ | $7,500 - 8,200\text{ B}$ | $2,500 - 3,500\text{ B}$ |
| **Medium (Canonical)** | $500\text{ KB}$ | $512,000 - 515,000\text{ B}$ | $380,000 - 410,000\text{ B}$ | $110,000 - 140,000\text{ B}$ |
| **Large (Canonical)** | $5000\text{ KB}$ (~5 MB) | $5,120,000 - 5,125,000\text{ B}$ | $3,850,000 - 4,100,000\text{ B}$ | $1,100,000 - 1,350,000\text{ B}$ |
| **Extended: 1 KB** | $1\text{ KB}$ | $1,024 - 1,150\text{ B}$ | $750 - 900\text{ B}$ | $450 - 650\text{ B}$ |
| **Extended: 1 MB** | $1000\text{ KB}$ | $1,024,000 - 1,030,000\text{ B}$ | $760,000 - 820,000\text{ B}$ | $220,000 - 270,000\text{ B}$ |
| **Extended: 10 MB** | $10000\text{ KB}$ | $10,240,000 - 10,260,000\text{ B}$ | $7,600,000 - 8,200,000\text{ B}$ | $2,200,000 - 2,700,000\text{ B}$ |
| **Extended: 100 MB** | $100000\text{ KB}$ | $102,400,000 - 102,600,000\text{ B}$ | $76,000,000 - 82,000,000\text{ B}$ | $21,000,000 - 26,000,000\text{ B}$ |

---

## 4. Latency Taxonomy & Timing Windows

Serialization-Benchmark establishes strict timing boundaries using `time.perf_counter_ns`. The diagram below illustrates the exact start and stop triggers for each latency component:

```
────────────────────────────────────────────────────────────────────────────────────────
TIMING WINDOWS FOR A SINGLE TRIAL:
────────────────────────────────────────────────────────────────────────────────────────
[ Client Memory ] ──▶ [ Encode Buffer ] ──▶ [ Simulated Network Link ] ──▶ [ Decode Buffer ] ──▶ [ Server Memory ]
   │                       │                       │                             │                    │
   ├─── T_ser (Encode) ────┤                       │                             ├─── T_deser (Decode)┤
   │                       │                       │                             │                    │
   │   (For Gzip):         │                       │                             │   (For Gzip):      │
   │   ├── T_json_dump ────┤                       │                             │   ├── T_decomp ────┤
   │   └── T_comp (Gzip) ──┤                       │                             │   └── T_json_load ─┤
   │                       │                       │                             │                    │
   │                       └─── T_net (Pacing + latency_ms) ──────────────────────┘                    │
   │                                                                                                  │
   └──────────────────────────────────── T_e2e (End-to-End Path) ────────────────────────────────────┘
   │                                                                                                  │
   └────────── T_processing (Client CPU + Server CPU) ────────────────────────────────────────────────┘
```

### 4.1 Latency Equations
1. **Serialization Time ($T_{ser}$)**:
   $$T_{ser} = \frac{t_{\text{ser\_stop}} - t_{\text{ser\_start}}}{1,000,000}\text{ ms}$$
2. **Network Transit Time ($T_{net}$)** *(with one-way propagation `latency_ms`)*:
   $$T_{net} = \text{latency\_ms} + \left( \frac{S_{payload} \times 8}{\text{Bandwidth (bps)}} \right) \times 1000\text{ ms}$$
3. **Deserialization Time ($T_{deser}$)**:
   $$T_{deser} = \frac{t_{\text{deser\_stop}} - t_{\text{deser\_start}}}{1,000,000}\text{ ms}$$
4. **Processing Time ($T_{processing}$)**:
   $$T_{processing} = T_{ser} + T_{deser}$$
5. **End-to-End Latency ($T_{e2e}$)**:
   $$T_{e2e} = T_{ser} + T_{net} + T_{deser}$$

---

## 5. Network Simulation Pacing Flow

The network simulation occurs within `src/network/controller.py` using a thread-safe token bucket rate limiter:

```mermaid
flowchart TD
    CALL["throttle_send(payload_bytes)"] --> ACQUIRE["Acquire bucket lock (threading.Lock)"]
    ACQUIRE --> NOW["now = time.perf_counter()"]
    NOW --> ELAPSED["elapsed = now - last_refill"]
    ELAPSED --> REFILL["tokens += elapsed * rate_bytes_per_sec"]
    REFILL --> CAP["tokens = min(max_tokens, tokens)"]
    CAP --> UPDATE_TIME["last_refill = now"]
    UPDATE_TIME --> EVAL{"tokens >= payload_bytes?"}

    EVAL -- "Yes (Tokens Available)" --> DEDUCT["tokens -= payload_bytes<br/>sleep_sec = 0.0"]
    EVAL -- "No (Deficit)" --> DEFICIT["deficit = payload_bytes - tokens<br/>sleep_sec = deficit / rate_bytes_per_sec<br/>tokens = 0.0"]

    DEDUCT --> RELEASE["Release bucket lock"]
    DEFICIT --> RELEASE
    RELEASE --> SLEEP_CHECK{"sleep_sec > 0?"}
    SLEEP_CHECK -- Yes --> DO_SLEEP["time.sleep(sleep_sec)"]
    SLEEP_CHECK -- No --> FINISH["Return sleep_sec"]
    DO_SLEEP --> FINISH
```

---

## 6. Round-Trip Semantic Validation Pipeline

In the interactive `BenchmarkPipeline`, every trial undergoes deep semantic equality verification in `src/data/validator.py`:

```mermaid
flowchart TD
    SUBMIT["validate(original_data, reconstructed_data)"] --> TYPE_CHECK{"isinstance(original, type(reconstructed))?"}
    TYPE_CHECK -- No --> FAIL_TYPE["Fail: Type mismatch (e.g. dict vs list)"]

    TYPE_CHECK -- Yes --> DICT_CHECK{"isinstance(original, dict)?"}
    DICT_CHECK -- Yes --> KEY_CHECK{"original.keys() == reconstructed.keys()?"}
    KEY_CHECK -- No --> FAIL_KEYS["Fail: Missing or extra keys"]
    KEY_CHECK -- Yes --> LOOP_VALS["Compare each value recursively"]

    DICT_CHECK -- No --> LIST_CHECK{"isinstance(original, list)?"}
    LIST_CHECK -- Yes --> LEN_CHECK{"len(original) == len(reconstructed)?"}
    LEN_CHECK -- No --> FAIL_LEN["Fail: List length mismatch"]
    LEN_CHECK -- Yes --> LOOP_ELEMS["Compare each element recursively"]

    LOOP_VALS --> FLOAT_CHECK{"isinstance(val, float)?"}
    LOOP_ELEMS --> FLOAT_CHECK
    FLOAT_CHECK -- Yes --> EPSILON{"math.isclose(a, b, rel_tol=1e-5)?"}
    EPSILON -- No --> FAIL_FLOAT["Fail: Float precision drift"]
    EPSILON -- Yes --> PASS_ELEM["Element matches"]

    FLOAT_CHECK -- No --> EXACT{"a == b?"}
    EXACT -- No --> FAIL_EXACT["Fail: Value mismatch"]
    EXACT -- Yes --> PASS_ELEM

    PASS_ELEM --> ALL_CHECK{"All fields checked?"}
    ALL_CHECK -- Yes --> PASS["Return valid = True"]
    FAIL_TYPE --> RECORD_FAIL["Set valid = False<br/>Log error message"]
    FAIL_KEYS --> RECORD_FAIL
    FAIL_LEN --> RECORD_FAIL
    FAIL_FLOAT --> RECORD_FAIL
    FAIL_EXACT --> RECORD_FAIL
```

---

## 7. Result Persistence & Analytical Artifact Compilation

```mermaid
flowchart LR
    subgraph Execution_Persistence ["Streaming Persistence"]
        METRIC["MetricRecord"] --> WRITER["ResultWriter"]
        WRITER --> RAW_CSV[("data/results/raw/{id}_{ts}.csv")]
        WRITER --> RAW_JSONL[("data/results/raw/{id}_{ts}.jsonl")]
        RUNNER["Runner Completion"] --> HIST["save_history_entry()"]
        HIST --> HFILE[("data/history/benchmark_history.json")]
    end

    subgraph Analytical_Engines ["Analytical Transformations"]
        RAW_CSV --> TGEN["TableGenerator (tables.py)"]
        RAW_CSV --> PGEN["PlotGenerator (plots.py)"]
        RAW_CSV --> DEC["DecisionFramework (decision_model.py)"]
        RAW_CSV --> BE["BreakEvenAnalyzer (breakeven.py)"]
        RAW_CSV --> PDF["PDFReportGenerator (pdf_report.py)"]
        RAW_CSV --> LATEX["LaTeXReportGenerator (latex_report.py)"]
    end

    subgraph Final_Artifacts ["Publication Artifacts"]
        TGEN --> TABLES["results/tables/ (Tables 1-7 CSV & MD)"]
        PGEN --> PLOTS["plots/ (Charts 1-10 PNG)"]
        PDF --> PDF_DOC["results/reports/benchmark_report_<id>.pdf"]
        LATEX --> TEX_DOC["results/reports/serialization_benchmark_paper.tex"]
    end
```

---

## 8. Directly Measured vs. Derived Metrics Matrix

| Metric Name | Directly Measured | Derived / Calculated | Measurement Window / Calculation Formula |
| :--- | :---: | :---: | :--- |
| **$T_{ser}$** | Yes | No | Start: before `serialize()`, Stop: after bytes returned |
| **$T_{deser}$** | Yes | No | Start: before `deserialize()`, Stop: after object reconstructed |
| **$S_{payload}$** | Yes | No | `len(serialized_bytes)` |
| **$S_{\text{JSON}}$** | Yes | No | `len(json.dumps(obj).encode('utf-8'))` |
| **Peak Heap** | Yes | No | `tracemalloc.get_traced_memory()[1]` |
| **Process RSS** | Yes | No | `psutil.Process().memory_info().rss` |
| **$T_{net}$** | Simulated | Yes | $\text{latency\_ms} + \frac{S_{payload} \times 8}{\text{Bandwidth (bps)}} \times 1000\text{ ms}$ |
| **$T_{e2e}$** | No | Yes | $T_{ser} + T_{net} + T_{deser}$ |
| **$T_{processing}$** | No | Yes | $T_{ser} + T_{deser}$ |
| **Compression Ratio** | No | Yes | $\frac{S_{\text{JSON}}}{S_{payload}}$ |
| **Payload Reduction %**| No | Yes | $\left(1 - \frac{S_{payload}}{S_{\text{JSON}}}\right) \times 100\%$ |
| **Relative Gain %** | No | Yes | $\frac{T_{e2e,\text{JSON}} - T_{e2e,\text{alt}}}{T_{e2e,\text{JSON}}} \times 100\%$ |
| **Break-Even Bandwidth**| No | Yes | $B_{BE}\text{ (Mbps)} = \frac{(S_{\text{JSON}} - S_{\text{alt}}) \times 8}{\Delta T_{cpu} \times 1{,}000{,}000}$ ($\Delta T_{cpu}$ in s; summed stage duration `t_cpu_ms` diff in research scripts, isolated $T_{comp}+T_{decomp}$ for GZIP in interactive API) |
| **Battery Energy** | No | Yes (Model) | $E_{cpu} + E_{radio} + E_{tail}$ |

---

## 9. Cross-References

- [System Architecture](System_Architecture.md)
- [Entity & Structure Relationships](Entity-Relation.md)
- [Metrics Glossary](Metrics_Glossary.md)
- [Benchmark Methodology](Benchmark_Methodology.md)
- [User Guide](Guide.md)
