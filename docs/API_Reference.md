# SerialBench: REST API Reference

## 1. Overview

SerialBench exposes a high-performance REST API built on **FastAPI** running on port **8765** by default.

### 1.1 Base URL & Interactive Documentation
- **Base URL**: `http://127.0.0.1:8765`
- **Interactive Swagger UI**: `http://127.0.0.1:8765/docs`
- **OpenAPI 3.1 JSON Schema**: `http://127.0.0.1:8765/openapi.json`

### 1.2 Serialization Header Conventions
When dispatching binary or encoded payloads to transport endpoints (such as `POST /data`), the format must be specified via the `X-Serializer-Format` header:
- `X-Serializer-Format: json` $\to$ Text UTF-8 JSON
- `X-Serializer-Format: json_gzip` $\to$ Compressed JSON (RFC 1952 Gzip stream)
- `X-Serializer-Format: messagepack` $\to$ MessagePack binary buffer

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
│   ├── GET    /api/reports/latex
│   └── GET    /api/reports/latex/zip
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
    "server": "sterilization-benchmark",
    "serializers": ["json", "json_gzip", "messagepack"],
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
Receives a raw binary payload, deserializes it using the serializer specified in `X-Serializer-Format`, validates structure, and returns server-side deserialization timings.

- **Headers**:
  - `Content-Type`: `application/octet-stream` (or matching MIME type)
  - `X-Serializer-Format`: `json` | `json_gzip` | `messagepack` (Required)
- **Request Body**: Raw bytes.
- **Response**: `200 OK`
  ```json
  {
    "status": "received",
    "format": "messagepack",
    "payload_size_bytes": 7820,
    "t_deser_ms": 0.215,
    "t_decomp_ms": 0.0,
    "server_timestamp_ns": 1793382555200000000,
    "valid": true
  }
  ```
- **Error Responses**:
  - `400 Bad Request`: Missing or unsupported `X-Serializer-Format` header.
  - `422 Unprocessable Entity`: Payload corrupted or deserialization failed.

---

### 3.3 Configuration & Workload Catalog

#### `GET /api/options`
Returns available workloads, formats, network profiles, and default repetition parameters.

- **Response**: `200 OK`
  ```json
  {
    "workloads": ["flat_small_low", "flat_medium_high", "nested_small_low"],
    "formats": ["json", "json_gzip", "messagepack"],
    "profiles": {
      "FAST": {"bandwidth_mbps": 1000.0, "latency_ms": 1.0},
      "MODERATE": {"bandwidth_mbps": 100.0, "latency_ms": 15.0},
      "SLOW": {"bandwidth_mbps": 10.0, "latency_ms": 50.0},
      "VERY_SLOW": {"bandwidth_mbps": 1.0, "latency_ms": 150.0}
    },
    "default_repetitions": 10,
    "default_warmup": 2
  }
  ```

#### `GET /api/workloads`
Returns the complete metadata catalog for all 30 canonical workloads.

#### `GET /api/workloads/{workload_name}/dataset`
Generates and returns an interactive JSON preview of the synthesized workload dataset.
- **Path Parameter**: `workload_name` (e.g., `flat_small_low`).
- **Response**: `200 OK` (JSON representation of the dataset).

#### `POST /api/workloads/upload`
Uploads a user-supplied custom JSON dataset file to the benchmark environment.
- **Request**: Multipart Form Data (`file`: `.json` file).
- **Response**: `200 OK`
  ```json
  {
    "status": "success",
    "workload_name": "custom_ecommerce_order",
    "size_bytes": 1048576,
    "size_kb": 1024.0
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
    "concurrency": 4
  }
  ```
- **Response**: `202 Accepted`
  ```json
  {
    "status": "started",
    "experiment_id": "exp_20261031_162915_a8f9",
    "total_cells": 3,
    "total_runs": 9
  }
  ```

#### `POST /api/benchmark/stop`
Signals the active benchmark execution loop to abort immediately.
- **Response**: `200 OK` `{"status": "stopping", "message": "Abort flag set"}`

#### `GET /api/benchmark/status`
Returns real-time execution progress, current cell, percent completion, and ETA.
- **Response**: `200 OK`
  ```json
  {
    "status": "running",
    "experiment_id": "exp_20261031_162915_a8f9",
    "current_cell": 2,
    "total_cells": 3,
    "percent_complete": 66.7,
    "elapsed_sec": 0.18,
    "eta_sec": 0.09,
    "current_description": "[2/3] flat_small_low | json | SLOW"
  }
  ```

#### `GET /api/benchmark/logs`
Streams recent execution console log lines.
- **Query Parameter**: `limit` (default: 100).
- **Response**: `200 OK` `{"logs": ["[SYSTEM] Engine initialized...", "[33%] Cell 1/3..."]}`

---

### 3.5 Results & Tables

#### `GET /api/results/latest`
Returns aggregated statistical results from the most recently completed experiment run.

#### `GET /api/tables/list`
Lists all generated publication tables available in `results/tables/`.

#### `GET /api/tables/view/{table_name}`
Returns HTML/Markdown table view for web rendering.
- **Path Parameter**: `table_name` (`table1` through `table7`).

#### `GET /api/tables/download/{table_name}`
Downloads the specified table as a CSV attachment.
- **Query Parameter**: `format` (`csv` or `md`).

#### `GET /api/results/export`
Downloads all raw MetricRecord rows as a single consolidated CSV file.

---

### 3.6 Analytical Models & Calculators

#### `GET /api/decision/calculate`
Computes the 3-Zone Decision and break-even crossover speed for arbitrary parameters.
- **Query Parameters**:
  - `payload_kb`: float (e.g., `500.0`)
  - `bandwidth_mbps`: float (e.g., `10.0`)
  - `redundancy`: `low` | `medium` | `high` (default: `medium`)
- **Response**: `200 OK`
  ```json
  {
    "breakeven_bandwidth_mbps": 48.25,
    "json_vs_msgpack": {
      "zone": "SWITCH",
      "regime": "NETWORK_BOUND",
      "relative_gain_pct": 24.8,
      "recommendation": "SWITCH to MessagePack"
    },
    "json_vs_gzip": {
      "zone": "SWITCH",
      "regime": "NETWORK_BOUND",
      "relative_gain_pct": 38.5,
      "recommendation": "SWITCH to JSON + Gzip"
    }
  }
  ```

#### `GET /api/decision/surface`
Generates a 2D mesh grid across payload sizes ($10 - 5000\text{ KB}$) and bandwidths ($1 - 1000\text{ Mbps}$) for 3D decision manifold rendering.

#### `GET /api/decision/radar`
Returns 5-axis normalized scores (Compression, Encode Speed, Decode Speed, Memory, Battery) comparing JSON, JSON + Gzip, and MessagePack.

#### `GET /api/energy/calculate`
Calculates electrical energy (Joules) and battery depletion percentage.
- **Query Parameters**:
  - `device_profile`: `mobile_arm` | `iot_sensor` | `edge_x86`
  - `radio_profile`: `5g` | `4g_lte` | `wifi`
  - `requests_count`: int (default: 100000)
  - `payload_bytes`: int
  - `bandwidth_mbps`: float
- **Response**: `200 OK`
  ```json
  {
    "device": "Mobile Smartphone (ARM Cortex-A55 / A78)",
    "radio": "5G NR Mobile Network",
    "requests": 100000,
    "formats": {
      "json": {"total_joules": 28.5, "battery_drain_pct": 0.051},
      "json_gzip": {"total_joules": 18.2, "battery_drain_pct": 0.033},
      "messagepack": {"total_joules": 22.1, "battery_drain_pct": 0.040}
    }
  }
  ```

#### `GET /api/benchmark/memory-profile`
Runs isolated Python heap profiling via `tracemalloc` and process RSS monitoring across formats.

---

### 3.7 Reporting & Artifact Generation

#### `POST /api/reports/generate`
Triggers immediate compilation of all 7 tables and 10 research charts from raw results.

#### `GET /api/reports/pdf`
Streams the compiled ReportLab PDF publication manuscript (`SerialBench_Report.pdf`).

#### `GET /api/reports/latex`
Returns the raw IEEEtran LaTeX source code (`serialbench_manuscript.tex`).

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

## 4. Cross-References

- [System Architecture](System_Architecture.md)
- [User Guide](Guide.md)
- [Metrics Glossary](Metrics_Glossary.md)
- [Configuration Reference](Configuration_Reference.md)
