# Serialization-Benchmark: Entity & Data Structure Relationships

## 1. Overview

**Serialization-Benchmark** does **not** employ a traditional relational SQL database (e.g., PostgreSQL, MySQL, SQLite) or an external key-value daemon. Instead, the architecture is built on Python dataclasses, immutable in-memory runtime objects, and thread-safe, atomic file persistence (columnar CSV, line-delimited JSON, persistent JSON history, Markdown tables, and binary plot images).

This document provides specifications for runtime entities, configuration objects, measurement containers, analytical models, and persistent storage files in the Serialization-Benchmark architecture.

---

## 2. Comprehensive Entity-Relationship & Data Flow Model

The Mermaid diagram below visualizes all structural associations connecting configuration entities, execution matrix cells, runtime measurement records, analytical containers, and persistent file entities:

```mermaid
erDiagram
    ExperimentConfig ||--|{ MatrixCell : "generates_cells"
    Workload ||--|{ MatrixCell : "defines_workload"
    NetworkProfile ||--|{ MatrixCell : "applies_link_constraints"
    BaseSerializer ||--|{ MatrixCell : "executes_format"

    MatrixCell ||--|{ MetricRecord : "produces_iterations"
    MetricRecord ||--|| LatencyRecord : "aggregates_timings"
    MetricRecord ||--|| SizeRecord : "aggregates_sizes"
    MetricRecord ||--|| ResourceRecord : "aggregates_hardware"
    MetricRecord ||--|| SimulationOverhead : "isolates_delays"

    ExperimentMatrix ||--|| RunSummary : "summarized_by"
    RunSummary ||--o{ MetricRecord : "references_count"

    MetricRecord }|--|| RawCSVFile : "streamed_to"
    MetricRecord }|--|| RawJSONLFile : "streamed_to"

    RawCSVFile ||--|{ FormatComparison : "parsed_into"
    FormatComparison ||--|| DecisionResult : "evaluated_by"
    FormatComparison ||--|| BreakEvenResult : "computed_by"

    RawCSVFile ||--|{ TableFile : "compiled_into"
    RawCSVFile ||--|{ ChartFile : "rendered_as"
    RawCSVFile ||--|| PDFReportFile : "published_as"
    RawCSVFile ||--|| LaTeXReportFile : "compiled_as"

    RunSummary ||--|| HistoryEntry : "persisted_as"
    CalculatorSimulation ||--|| HistoryEntry : "persisted_as"
    HistoryEntry }|--|| HistoryJSONFile : "stored_in"

    Workload {
        string name PK
        string structure
        float target_size_kb
        string redundancy
        int seed
        string description
    }

    NetworkProfile {
        string key PK
        string name
        float bandwidth_mbps
        float latency_ms
    }

    MatrixCell {
        string workload_name FK
        string format_name FK
        string network_profile FK
        int repetitions
    }

    MetricRecord {
        string experiment_id FK
        string workload_name FK
        string data_structure
        float target_size_kb
        string redundancy
        string network_profile FK
        string format_name FK
        int run_index
        int seed
        float t_ser_ms
        float t_comp_ms
        float t_net_ms
        float t_decomp_ms
        float t_deser_ms
        float t_e2e_ms
        float t_processing_ms
        int original_size_bytes
        int payload_size_bytes
        int json_baseline_bytes
        float compression_ratio
        float payload_reduction_pct
        int bytes_saved
        float peak_memory_mb
        float total_cpu_ms
        float ser_memory_mb
        float deser_memory_mb
        float ser_cpu_pct
        float deser_cpu_pct
        bool valid
    }

    RunSummary {
        string experiment_id PK
        int total_cells
        int total_runs
        int valid_runs
        int failed_runs
        int skipped_warmup
        float duration_sec
        string output_csv
        string output_json
        list error_messages
    }

    DecisionResult {
        string format_name
        string zone
        string regime
        float relative_gain_pct
        float network_time_saved_ms
        float compute_overhead_ms
        float payload_reduction_pct
        string recommendation
        string reasoning
    }

    BreakEvenResult {
        string pair
        float bandwidth_be_bps
        float bandwidth_be_mbps
        int payload_be_bytes
        string formula_used
        float size_diff_bytes
        float time_diff_ms
        bool is_valid
        string note
    }

    HistoryEntry {
        string id PK
        string type
        string title
        float created_at
        string timestamp
        json inputs
        json results
        json summary
    }
```

---

## 3. Detailed Data Entities & Dataclass Schemas

### 3.1 Workload Entity (`src/data/workloads.py:Workload`)
Immutable definition of a benchmark dataset configuration.

```python
@dataclass(frozen=True)
class Workload:
    name:           str
    structure:      str
    target_size_kb: float
    redundancy:     str
    seed:           int = 42
    description:    str = ""
```

| Field | Type | Nullable | Default | Description | Constraints / Examples |
| :--- | :---: | :---: | :---: | :--- | :--- |
| `name` | `str` | No | - | Unique workload identifier | e.g., `"flat_small_low"`, `"nested_large_high"` |
| `structure` | `str` | No | - | Structural schema archetype | `"flat"`, `"nested"`, `"text_heavy"`, `"numeric"` |
| `target_size_kb` | `float`| No | - | Approximate target JSON payload size | `10.0` (Small), `500.0` (Medium), `5000.0` (Large) |
| `redundancy` | `str` | No | - | Compressibility / entropy level | `"low"` (pool=500), `"medium"` (pool=50), `"high"` (pool=5) |
| `seed` | `int` | No | `42` | Random generator seed | Integer for deterministic reproduction |
| `description` | `str` | No | `""` | Human-readable intent | e.g., `"Small flat dict, low redundancy"` |

---

### 3.2 NetworkProfile Entity (`src/network/profiles.py:NetworkProfile`)
Defines bandwidth and latency parameters for network simulation.

```python
@dataclass(frozen=True)
class NetworkProfile:
    key:            str
    name:           str
    bandwidth_mbps: float
    latency_ms:     float
```

| Field | Type | Nullable | Description | Constraints / Canonical Values |
| :--- | :---: | :---: | :--- | :--- |
| `key` | `str` | No | Short profile key identifier | `"FAST"`, `"MODERATE"`, `"SLOW"`, `"VERY_SLOW"` |
| `name` | `str` | No | Descriptive network label | e.g., `"Fast Local Network / LAN"` |
| `bandwidth_mbps`| `float` | No | Bandwidth throughput cap in Mbps | $> 0$ (e.g., `1000.0`, `100.0`, `10.0`, `1.0`) |
| `latency_ms` | `float` | No | Simulated one-way network latency (ms) | $\ge 0$ (e.g., `1.0`, `15.0`, `50.0`, `150.0`) |

---

### 3.3 MetricRecord Entity (`src/metrics/collector.py:MetricRecord`)
The atomic unit of benchmark output. Every single measured repetition emits one `MetricRecord`.

```python
@dataclass
class MetricRecord:
    experiment_id:         str   = ""
    workload_name:         str   = ""
    data_structure:        str   = ""
    target_size_kb:        float = 0.0
    redundancy:            str   = ""
    network_profile:       str   = ""
    format_name:           str   = ""
    run_index:             int   = 0
    seed:                  int   = 42
    t_ser_ms:              float = 0.0
    t_comp_ms:             float = 0.0
    t_net_ms:              float = 0.0
    t_decomp_ms:           float = 0.0
    t_deser_ms:            float = 0.0
    t_e2e_ms:              float = 0.0
    t_processing_ms:       float = 0.0
    original_size_bytes:   int   = 0
    payload_size_bytes:    int   = 0
    json_baseline_bytes:   int   = 0
    compression_ratio:     float = 1.0
    payload_reduction_pct: float = 0.0
    bytes_saved:           int   = 0
    peak_memory_mb:        float = 0.0
    total_cpu_ms:          float = 0.0
    ser_memory_mb:         float = 0.0
    deser_memory_mb:       float = 0.0
    ser_cpu_pct:           float = 0.0
    deser_cpu_pct:         float = 0.0
    valid:                 bool  = True
```

#### Detailed Field Specification:
| Field Name | Type | Unit | Description |
| :--- | :---: | :---: | :--- |
| `experiment_id` | `str` | - | Session identifier linking records from the same benchmark run. |
| `workload_name` | `str` | - | Workload preset name (e.g., `"flat_small_low"`). |
| `data_structure` | `str` | - | Data structure type (`"flat"`, `"nested"`, `"text_heavy"`, `"numeric"`). |
| `target_size_kb` | `float`| KB | Sizing target in kilobytes. |
| `redundancy` | `str` | - | Redundancy level (`"low"`, `"medium"`, `"high"`). |
| `network_profile` | `str` | - | Network profile key (`"FAST"`, `"MODERATE"`, `"SLOW"`, `"VERY_SLOW"`). |
| `format_name` | `str` | - | Evaluated serializer format (interactive default: `"json"`, `"json_gzip"`, `"messagepack"`; research suite also includes `"json_orjson"`, `"json_zstd"`, `"messagepack_gzip"`). |
| `run_index` | `int` | - | 1-based repetition index within the active cell. |
| `seed` | `int` | - | Random seed used to generate the dataset. |
| `t_ser_ms` | `float`| ms | Wall-clock stage duration (`time.perf_counter_ns()`) spent encoding the object to bytes. |
| `t_comp_ms` | `float`| ms | Isolated compression stage wall-clock duration (subcomponent of $T_{ser}$ where recorded separately). |
| `t_net_ms` | `float`| ms | Simulated one-way network transit time (pacing + `latency_ms`). |
| `t_decomp_ms` | `float`| ms | Isolated decompression stage wall-clock duration (subcomponent of $T_{deser}$ where recorded separately). |
| `t_deser_ms` | `float`| ms | Wall-clock stage duration (`time.perf_counter_ns()`) spent decoding bytes back into Python objects. |
| `t_e2e_ms` | `float`| ms | Total one-way end-to-end request-path latency ($T_{ser} + T_{net} + T_{deser}$). |
| `t_processing_ms` | `float`| ms | Summed wall-clock encode/decode stage duration ($T_{ser} + T_{deser}$). |
| `original_size_bytes`| `int` | Bytes | Baseline JSON UTF-8 byte length. |
| `payload_size_bytes` | `int` | Bytes | Transmitted wire payload length. |
| `json_baseline_bytes`| `int` | Bytes | Reference JSON size for comparison. |
| `compression_ratio` | `float`| Ratio | Ratio of transmitted size to baseline size ($S_{payload} / S_{\text{JSON}}$). |
| `payload_reduction_pct`|`float`| % | Percentage reduction in bandwidth footprint. |
| `bytes_saved` | `int` | Bytes | Absolute byte volume saved per request ($S_{\text{JSON}} - S_{payload}$). |
| `peak_memory_mb` | `float`| MB | Process Resident Set Size (RSS) during trial. |
| `total_cpu_ms` | `float`| ms | Total CPU user/system time consumed during trial. |
| `ser_memory_mb` | `float`| MB | Peak heap allocated during serialization. |
| `deser_memory_mb`| `float`| MB | Peak heap allocated during deserialization. |
| `ser_cpu_pct` | `float`| % | CPU utilization sampled during encoding. |
| `deser_cpu_pct` | `float`| % | CPU utilization sampled during decoding. |
| `valid` | `bool` | - | `True` if round-trip semantic validation passed. |

---

### 3.4 RunSummary Entity (`src/benchmark/runner.py:RunSummary`)
High-level summary container emitted when an experimental session concludes.

```python
@dataclass
class RunSummary:
    experiment_id:  str
    total_cells:    int   = 0
    total_runs:     int   = 0
    valid_runs:     int   = 0
    failed_runs:    int   = 0
    skipped_warmup: int   = 0
    duration_sec:   float = 0.0
    output_csv:     Optional[str] = None
    output_json:    Optional[str] = None
    error_messages: List[str] = field(default_factory=list)
```

---

### 3.5 DecisionResult Entity (`src/analysis/decision_model.py:DecisionResult`)
Container holding the output of the 3-Zone Decision Framework.

```python
@dataclass
class DecisionResult:
    format_name:            str
    zone:                   Zone
    regime:                 Regime
    relative_gain_pct:      float
    network_time_saved_ms:  float
    compute_overhead_ms:    float
    payload_reduction_pct:  float
    recommendation:         str
    reasoning:              str
```

| Field | Type / Enum | Description |
| :--- | :--- | :--- |
| `format_name` | `str` | Alternative format evaluated against JSON (`"json_gzip"`, `"messagepack"`). |
| `zone` | `Zone` | `NO_SWITCH` (<5%), `EVALUATE` (5-20%), `SWITCH` ($\ge 20\%$). |
| `regime` | `Regime` | `NETWORK_BOUND`, `CPU_BOUND`, `BALANCED`. |
| `relative_gain_pct` | `float` | Percentage latency improvement over JSON baseline. |
| `network_time_saved_ms`| `float`| Time saved on network transit ($T_{net,\text{JSON}} - T_{net,\text{alt}}$). |
| `compute_overhead_ms` | `float`| Additional CPU compute time ($T_{proc,\text{alt}} - T_{proc,\text{JSON}}$). |
| `payload_reduction_pct`| `float`| Percentage byte reduction on wire. |
| `recommendation` | `str` | Action directive (e.g., `"SWITCH to messagepack"`). |
| `reasoning` | `str` | Detailed multi-sentence justification for the decision. |

---

### 3.6 BreakEvenResult Entity (`src/analysis/breakeven.py:BreakEvenResult`)
Container storing closed-form break-even bandwidth and crossover calculations.

```python
@dataclass
class BreakEvenResult:
    pair:               str
    bandwidth_be_bps:   Optional[float]
    bandwidth_be_mbps:  Optional[float]
    payload_be_bytes:   Optional[int]
    formula_used:       str
    size_diff_bytes:    float
    time_diff_ms:       float
    is_valid:           bool
    note:               str = ""
```

---

### 3.7 HistoryEntry Entity (`src/benchmark/history.py`)
Persisted structure stored in `data/history/benchmark_history.json`.

```json
{
  "id": "hist_a8f9102b4c12",
  "created_at": 1793382555.12,
  "timestamp": "2026-10-31T11:09:15.120000+00:00",
  "type": "benchmark_suite",
  "title": "Full Benchmark Suite (1 Workloads, 3 Formats, 1 Profiles)",
  "inputs": {
    "workloads": ["flat_small_low"],
    "formats": ["json", "json_gzip", "messagepack"],
    "profiles": ["SLOW"],
    "repetitions": 3,
    "warmup_runs": 1,
    "concurrency": 4
  },
  "results": {
    "total_runs": 9,
    "valid_runs": 9,
    "duration_sec": 0.26
  },
  "summary": {
    "total_cells": 3,
    "valid_pct": 100.0,
    "best_format": "messagepack",
    "avg_gain_pct": 18.4
  }
}
```

---

## 4. File-Based Storage Entities & Formats

Serialization-Benchmark manages its persistence across four dedicated directory trees:

```
data/
├── history/
│   └── benchmark_history.json      # Thread-safe JSON array of HistoryEntry objects
└── results/
    └── raw/
        ├── {exp_id}_{ts}.csv       # Columnar wide CSV (30 columns per MetricRecord)
        └── {exp_id}_{ts}.jsonl     # Line-delimited JSON (1 MetricRecord per line)

results/
├── reports/
│   ├── benchmark_report_<id>.pdf           # Compiled ReportLab PDF report
│   └── serialization_benchmark_paper.tex   # IEEEtran-compliant LaTeX manuscript
└── tables/
    ├── table1_config_dataset_summary.csv & .md
    ├── table2_encoding_decoding_compression.csv & .md
    ├── table3_payload_network_transmission.csv & .md
    ├── table4_e2e_relative_gain.csv & .md
    ├── table5_workload_network_comparative.csv & .md
    ├── table6_breakeven_computational_tradeoffs.csv & .md
    └── table7_decision_framework_recommendations.csv & .md

plots/
├── payload/                        # Chart 1: Payload Size vs. Original Data Size
├── performance/                    # Charts 2, 3, 4, 5, 8: Latency, Bandwidth, and Gain
├── resources/                      # Chart 6: CPU and Memory Usage
└── breakeven/                      # Charts 7, 9, 10: Break-Even Crossovers & 2D Boundaries
```

---

## 5. Cross-References

- [System Architecture](System_Architecture.md)
- [End-to-End Data Flow](Data_flow.md)
- [Metrics Glossary](Metrics_Glossary.md)
- [Configuration Reference](Configuration_Reference.md)
- [REST API Reference](API_Reference.md)
