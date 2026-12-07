# Serialization-Benchmark: REST API Reference

## 1. Overview

Serialization-Benchmark exposes a REST API built on **FastAPI** running on port **8765** by default.

### 1.1 Base URL & Interactive Documentation
- **Base URL**: `http://127.0.0.1:8765`
- **Interactive Swagger UI**: `http://127.0.0.1:8765/docs`
- **OpenAPI 3.1 JSON Schema**: `http://127.0.0.1:8765/openapi.json`

### 1.2 Serialization Header Conventions
When dispatching binary or encoded payloads to transport endpoints (such as `POST /data`), the optional `X-Serializer-Format` header defaults to `json`, or callers may explicitly provide another supported format. `SerializerRegistry` registers up to 6 formats depending on installed backends (`json`, `json_gzip`, `messagepack`, `messagepack_gzip`, `json_orjson`, `json_zstd`):
- `X-Serializer-Format: json` -> Text UTF-8 JSON
- `X-Serializer-Format: json_orjson` -> Native compiled `orjson` JSON
- `X-Serializer-Format: json_gzip` -> GZIP-compressed JSON (DEFLATE level 6)
- `X-Serializer-Format: json_zstd` -> Zstandard-compressed JSON (level 3)
- `X-Serializer-Format: messagepack` -> MessagePack binary buffer
- `X-Serializer-Format: messagepack_gzip` -> GZIP-compressed MessagePack (DEFLATE level 6)

---

## 2. API Endpoint Directory

```
├── System & Health
│   ├── GET    /health
│   └── GET    /docs
├── Transport & Ingestion Harness
│   └── POST   /data
├── Configuration & Workloads
│   ├── GET    /api/options
│   ├── GET    /api/workloads
│   ├── GET    /api/workloads/{workload_name}/dataset
│   ├── POST   /api/workloads/upload
│   └── GET    /api/workloads/custom
├── Benchmark Orchestration & Status
│   ├── POST   /api/benchmark/run
│   ├── POST   /api/benchmark/stop
│   ├── GET    /api/benchmark/status
│   └── GET    /api/benchmark/logs
├── Results & Tables
│   ├── GET    /api/results/latest
│   ├── GET    /api/results/export
│   ├── GET    /api/results/export/pdf
│   ├── GET    /api/tables/list
│   ├── GET    /api/tables/view/{table_name}
│   └── GET    /api/tables/download/{table_name}
├── Analytical Models & Calculators
│   ├── GET    /api/decision/calculate
│   ├── GET    /api/decision/surface
│   ├── GET    /api/decision/radar
│   ├── GET    /api/energy/calculate
│   ├── GET    /api/benchmark/memory-profile
│   └── GET    /api/benchmark/memory-profile/export/csv
├── Reporting & Visualizations
│   ├── GET    /api/plots/list
│   ├── POST   /api/reports/generate
│   ├── GET    /api/reports/pdf
│   ├── GET    /api/reports/research-paper
│   ├── GET    /api/reports/latex
│   └── GET    /api/reports/latex/zip
├── Research & Batch Testing
│   ├── POST   /api/research/benchmark-batch
│   ├── GET    /api/research/results
│   └── GET    /api/research/results/{result_id}
└── History Persistence
    ├── GET    /api/history
    ├── POST   /api/history
    ├── GET    /api/history/{entry_id}
    ├── DELETE /api/history/{entry_id}
    └── DELETE /api/history
```

---

## 3. Endpoint Specifications

### 3.1 System & Health

#### `GET /health`
Liveness check returning server status and registered serializers.

- **Request**: No parameters.
- **Response**: `200 OK`
  ```json
  {
    "status": "ok",
    "server": "serialization-benchmark",
    "serializers": ["json", "json_gzip", "json_orjson", "json_zstd", "messagepack", "messagepack_gzip"],
    "timestamp_ns": 1793382555120000000
  }
  ```
- **cURL Example**:
  ```bash
  curl -X GET http://127.0.0.1:8765/health
  ```

---

### 3.2 Transport & Serialization Harness

#### `POST /data`
Receives a raw binary payload, deserializes it using the serializer selected by `X-Serializer-Format` (optional, defaulting to `json`), and returns server-side deserialization timings, payload size, and top-level item count (`data_keys`).

- **Headers**:
  - `Content-Type`: Optional (`application/octet-stream` or `application/json`).
  - `X-Serializer-Format`: Optional (default: `"json"`). Accepts any registered format (`json`, `json_orjson`, `json_gzip`, `json_zstd`, `messagepack`, `messagepack_gzip`).
  - `X-Run-Index`: Optional integer run index for traceability (default: `0`).
- **Request Body**: Raw serialized bytes or JSON payload (required; empty body returns `400`).
- **Response**: `200 OK`
  ```json
  {
    "status": "ok",
    "format": "messagepack",
    "run_index": 0,
    "payload_bytes": 7820,
    "t_decomp_ms": 0.0,
    "t_deser_ms": 0.215,
    "server_ts_ns": 1793382555200000000,
    "data_keys": 42
  }
  ```
- **Error Responses**:
  - `400 Bad Request`: Empty request body or unsupported `X-Serializer-Format` value.
  - `422 Unprocessable Entity`: Payload decompression or deserialization failed.

---

### 3.3 Configuration & Workload Catalog

#### `GET /api/options`
Returns the 10 curated workloads, all registered serializer formats (`list_serializers()`), and the 3 interactive dashboard network profiles.

- **Response**: `200 OK`
  ```json
  {
    "status": "ok",
    "workloads": [
      "flat_small_low", "flat_medium_high", "flat_large_medium",
      "nested_small_medium", "nested_medium_low", "nested_large_high",
      "text_small_high", "text_medium_medium",
      "numeric_small_low", "numeric_medium_medium"
    ],
    "formats": ["json", "json_gzip", "json_orjson", "json_zstd", "messagepack", "messagepack_gzip"],
    "profiles": ["FAST", "MODERATE", "SLOW"]
  }
  ```

#### `GET /api/workloads`
Returns the metadata catalog and sample preview for the 10 curated workloads.

#### `GET /api/workloads/{workload_name}/dataset`
Generates and returns an interactive JSON preview of the synthesized workload dataset.
- **Path Parameter**: `workload_name` (e.g., `flat_small_low`).
- **Response**: `200 OK` (JSON representation of the dataset).

#### `POST /api/workloads/upload`
Uploads a user-supplied custom JSON dataset file (multipart form `file` or raw JSON body) to the benchmark environment.
- **Response**: `200 OK`
  ```json
  {
    "status": "ok",
    "message": "Custom workload 'custom_ecommerce_order' successfully registered.",
    "workload": {
      "name": "custom_ecommerce_order",
      "filename": "ecommerce_order.json",
      "structure": "nested",
      "target_size_kb": 1024.0,
      "size_label": "1024.0 KB",
      "item_count": 500
    }
  }
  ```

#### `GET /api/workloads/custom`
Lists all uploaded custom workload datasets.

---

### 3.4 Benchmark Orchestration & Status

#### `POST /api/benchmark/run`
Launches an asynchronous benchmark execution session across the selected matrix.

- **Request Body**:
  ```json
  {
    "workloads": ["flat_small_low"],
    "formats": ["json", "json_gzip", "messagepack"],
    "profiles": ["SLOW"],
    "repetitions": 3,
    "warmup_runs": 1,
    "workers": 4,
    "quick": false,
    "generate_reports": true
  }
  ```
- **Response**: `200 OK`
  ```json
  {
    "status": "started",
    "message": "Benchmark execution started in background."
  }
  ```

#### `POST /api/benchmark/stop`
Signals the active benchmark execution loop to abort immediately.
- **Response**: `200 OK` `{"status": "stopping", "message": "Cancellation requested."}`

#### `GET /api/benchmark/status`
Returns real-time execution progress, current cell, percent completion, and ETA.
- **Response**: `200 OK`
  ```json
  {
    "status": "running",
    "progress_pct": 66.7,
    "current_cell": 2,
    "total_cells": 3,
    "elapsed_sec": 0.18,
    "eta_sec": 0.09,
    "description": "[2/3] flat_small_low | json | SLOW"
  }
  ```

#### `GET /api/benchmark/logs`
Returns recent execution console log lines and status (takes no query parameters).
- **Response**: `200 OK` `{"status": "idle", "logs": ["[SYSTEM] Engine initialized...", "[33%] Cell 1/3..."]}`

---

### 3.5 Results & Tables

#### `GET /api/results/latest`
Returns summary metadata (including `total_cells` and `repetitions`), aggregated format metrics, sample records, decisions, generated plots, tables, and logs from the latest completed run (`{"status": "no_results", ...}` when empty).

#### `GET /api/tables/list`
Lists generated publication tables (`table1` through `table7` plus `records.csv`) available in `results/tables/`.

#### `GET /api/tables/view/{table_name}`
Returns parsed table headers, rows, Markdown representation, title, and CSV download link as JSON (returns `404` if missing).
- **Path Parameter**: `table_name` (`table1` through `table7`, filename stem, or `records`).

#### `GET /api/tables/download/{table_name}`
Downloads the specified table directly as a `text/csv` attachment (`404` if not found; takes no `format` query parameter).

#### `GET /api/results/export`
Packages and streams `tables/*`, `plots/*/*.png`, raw CSVs under `data/results/*.csv`, and `summary.json` as a ZIP archive.

#### `GET /api/results/export/pdf`
Generates and streams a publication-grade ReportLab PDF containing executive summary, tables, and empirical plots.

---

### 3.6 Analytical Models & Calculators

#### `GET /api/decision/calculate`
Computes the 3-Zone Decision and break-even crossover speed for the interactive 3-format calculator (`json`, `json_gzip`, `messagepack`; distinct from the 6-format offline research study) using empirical stage measurements.
- **Query Parameters**:
  - `payload_kb`: float (finite values clamped server-side to `10.0 - 10000.0`, default: `250.0`)
  - `bandwidth_mbps`: float (finite values clamped server-side to `1.0 - 1000.0`, default: `50.0`)
  - `rtt_ms`: float (finite values clamped server-side to `0.1 - 500.0`, default: `15.0`; divided by 2 internally for one-way propagation delay)
  - `structure`: `nested` | `flat` | `text` | `text_heavy` | `numeric` (default: `nested`; unknown values normalize to `nested`)
  - *Note*: Non-finite numeric inputs (`nan`, `inf`, `-inf`) are rejected with `422 Unprocessable Entity`.
- **Response**: `200 OK`
  ```json
  {
    "status": "ok",
    "inputs": {
      "payload_kb": 250.0,
      "payload_bytes": 256140,
      "bandwidth_mbps": 50.0,
      "rtt_ms": 15.0,
      "structure": "nested"
    },
    "zone": "ZONE_3",
    "zone_label": "Zone 3: Switch",
    "zone_badge": "SWITCH",
    "zone_desc": "Substantial latency gain (38.5%). Strongly recommended switching to JSON + GZIP.",
    "regime": "NETWORK_BOUND",
    "regime_label": "Network-Bound",
    "regime_desc": "Network transfer time dominates. Smaller wire payloads yield substantial latency savings.",
    "best_performance_format": "json_gzip",
    "recommended_format": "json_gzip",
    "best_gain_pct": 38.5,
    "formats": {"json": {}, "json_gzip": {}, "messagepack": {}},
    "breakeven": {"bbe_json_vs_mp_mbps": 48.25, "bbe_json_vs_gzip_mbps": 120.4}
  }
  ```
  - `breakeven` fields (`bbe_json_vs_mp_mbps`, `bbe_json_vs_gzip_mbps`) are `float | null`. They return `null` when no valid positive crossover bandwidth exists (i.e., zero size or CPU time delta, opposite-sign deltas where one format dominates in both size and CPU time, or non-finite values).
- **Error Responses**:
  - `422 Unprocessable Entity`: Non-finite numeric query parameter (`nan`, `inf`, `-inf`).

#### `GET /api/decision/surface`
Generates a 12x12 mesh grid across payload sizes ($10 - 5000\text{ KB}$) and bandwidths ($1 - 250\text{ Mbps}$) for 3D decision manifold rendering.
- **Query Parameter**: `rtt_ms` (`0.0 - 500.0`, default: `15.0`; divided by 2 internally for one-way propagation delay).

#### `GET /api/decision/radar`
Returns 5-axis normalized scores (0-100 across Serialization Speed, Deserialization Speed, Wire Compression, Memory Efficiency, Battery Efficiency) comparing `json`, `json_gzip`, and `messagepack`.
- **Query Parameters**: `payload_kb` (`1.0 - 10000.0`, default: `250.0`), `bandwidth_mbps` (`0.1 - 1000.0`, default: `50.0`), `rtt_ms` (`0.0 - 500.0`, default: `15.0`; divided by 2 internally).

#### `GET /api/energy/calculate`
Calculates electrical energy (Joules) and battery depletion percentage.
- **Query Parameters**:
  - `payload_kb`: float (1 - 10000, default: `250.0`)
  - `bandwidth_mbps`: float (0.1 - 1000, default: `50.0`)
  - `device_profile`: `mobile_arm` | `iot_sensor` | `edge_x86`
  - `radio_profile`: `5g` | `4g_lte` | `wifi`
  - `requests_count`: int (default: `100000`)
  - `structure`: `flat` | `nested` | `text_heavy` | `numeric`
- **Response**: `200 OK`
  ```json
  {
    "status": "ok",
    "results": {
      "device_profile": {"name": "Mobile Smartphone (ARM Cortex-A55 / A78)"},
      "radio_profile": {"name": "5G NR Mobile Network"},
      "requests_count": 100000,
      "formats": {
        "json": {"total_energy_joules_batch": 28.5, "battery_drain_pct": 0.051},
        "json_gzip": {"total_energy_joules_batch": 18.2, "battery_drain_pct": 0.033},
        "messagepack": {"total_energy_joules_batch": 22.1, "battery_drain_pct": 0.040}
      }
    }
  }
  ```

#### `GET /api/benchmark/memory-profile`
Runs isolated Python heap profiling via `tracemalloc` and process RSS monitoring across `json`, `json_gzip`, and `messagepack`.
- **Query Parameters**: `workload_name` (default: `"flat_medium_medium"`), `payload_kb` (optional float override).

#### `GET /api/benchmark/memory-profile/export/csv`
Profiles heap allocations and streams the resulting CSV report (`memory_profile.csv`). Accepts `workload_name` and `payload_kb`.

---

### 3.7 Reporting & Artifact Generation

#### `GET /api/plots/list`
Returns metadata, URLs, file sizes, and availability flags for all 10 Matplotlib charts.

#### `POST /api/reports/generate`
Triggers immediate compilation of all 7 tables and 10 research charts from in-memory, `results/tables/records.csv`, or `data/results/*.csv` measurements (running a quick matrix if none exist).

#### `GET /api/reports/pdf`
Streams the compiled ReportLab PDF report (`benchmark_report_<id>.pdf`).

#### `GET /api/reports/research-paper`
Streams the compiled 12-page IEEE research manuscript PDF (`research-paper/research_paper/research_paper.pdf`). Supports `?download=true` for attachment download.

#### `GET /api/reports/latex`
Returns JSON (`{"status": "ok", "latex_source": ..., "length_chars": ...}`) by default, or streams the raw IEEEtran LaTeX source file (`serialization_benchmark_paper.tex`) when `?download=true` is passed.

#### `GET /api/reports/latex/zip`
Downloads a complete ZIP bundle containing the LaTeX source, embedded CSV tables, and BibTeX citations ready for Overleaf or `pdflatex`.

---

### 3.8 Experiment History Management

#### `GET /api/history`
Returns an array of all persisted historical benchmark runs and calculator simulations.

#### `POST /api/history`
Persists a new entry into `data/history/benchmark_history.json`.

#### `GET /api/history/{entry_id}`
Retrieves a specific history record by its UUID.

#### `DELETE /api/history/{entry_id}`
Deletes a specific history record.

#### `DELETE /api/history`
Clears the entire history database.

---

### 3.9 Research & Batch Testing

#### `POST /api/research/benchmark-batch`
Accepts a JSON body with a batch of exactly 5 records, measures serialization, decompression (for `json_gzip`), deserialization, and simulated network latency, and optionally persists the structured result to `research-results/`.
- **Request Body Fields**:
  - `records`: list of exactly 5 JSON object dictionaries (required).
  - `format`: string (default: `"json"`). Resolved via `get_serializer()`, accepting registered serializer formats (`json`, `json_gzip`, `messagepack`, and `messagepack_gzip` are registered by default; optional `json_orjson` and `json_zstd` are registered when their backend dependencies are installed, as provided by the standard project dependency configuration).
  - `network_profile`: `"FAST"` | `"MODERATE"` | `"SLOW"` | `"VERY_SLOW"` (default: `"MODERATE"`).
  - `batch_id`, `dataset_name`, `result_id`: optional provenance strings.
  - `save_result`: boolean (default: `true`).

#### `GET /api/research/results`
Lists saved research benchmark results from `research-results/` (optional `limit` query parameter).

#### `GET /api/research/results/{result_id}`
Retrieves the complete JSON result for a specific saved `result_id` (e.g., `result_001`).

---

## 4. Cross-References

- [System Architecture](System_Architecture.md)
- [User Guide](Guide.md)
- [Metrics Glossary](Metrics_Glossary.md)
- [Configuration Reference](Configuration_Reference.md)
