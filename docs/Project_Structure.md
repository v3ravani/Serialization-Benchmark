# SerialBench: Project Directory & Codebase Structure

## 1. Overview

This document provides a comprehensive structural walkthrough of the **SerialBench** repository. It details the purpose, architectural role, and inter-dependencies of all directories, source packages, modules, assets, configuration files, and scripts.

---

## 2. Repository Directory Tree

```
SerialBench/
├── config/                          # Declarative system configuration files
│   ├── experiment.yaml              # Experiment matrix, formats, thresholds, and repetitions
│   └── network_profiles.yaml        # Bandwidth and latency network emulation profiles
│
├── dashboard/                       # Single-Page Web Application (Frontend)
│   ├── assets/                      # Logos, branding icons, and favicons
│   │   ├── Serialization_Benchmark_Logo.png
│   │   ├── logo.png
│   │   ├── favicon.png
│   │   └── favicon.ico
│   ├── docs.html                    # Embedded documentation viewer
│   ├── index.html                   # Main dashboard UI structure
│   ├── script.js                    # UI interactivity, WebSocket/polling telemetry, and charts
│   └── style.css                    # Design system, responsive layouts, and dark theme
│
├── data/                            # Persistent runtime benchmark data
│   ├── history/                     # History persistence directory
│   │   └── benchmark_history.json   # Thread-safe JSON history of suite and calculator runs
│   └── results/                     # Persistent experiment outputs
│       └── raw/                     # Raw MetricRecord CSV and JSONL files
│
├── docs/                            # Complete technical documentation suite
│   ├── System_Architecture.md       # High-level architecture, components, and diagrams
│   ├── Setup.md                     # Installation, prerequisites, and startup guide
│   ├── Data_flow.md                 # End-to-end data lifecycle and latency taxonomy
│   ├── Entity-Relation.md           # Data structures, schemas, and file relationships
│   ├── Requirements.md              # Functional and non-functional requirements matrix
│   ├── Tests.md                     # Test strategy, test suites catalog, and verification
│   ├── Guide.md                     # User and operator walkthrough guide
│   ├── Help.md                      # Troubleshooting diagnostics and FAQ
│   ├── API_Reference.md             # REST API endpoint specifications and schemas
│   ├── Benchmark_Methodology.md     # Academic research protocol and mathematical proofs
│   ├── Metrics_Glossary.md          # Exhaustive dictionary of measurement metrics
│   ├── Configuration_Reference.md   # Reference for YAML keys and CLI arguments
│   ├── Project_Structure.md         # This repository structure guide
│   └── Troubleshooting_Performance.md# Deep-dive on performance jitter, timers, and memory
│
├── experiments/                     # CLI execution harnesses and publication scripts
│   ├── generate_reports.py          # Batch compiles Tables 1-7, Charts 1-10, PDF, and LaTeX
│   ├── reproduce.py                 # Academic reproducibility runner for baseline numbers
│   └── run_experiment.py            # CLI entry point to execute the Cartesian benchmark matrix
│
├── plots/                           # Generated research figures (PNG format)
│   ├── breakeven/                   # Charts 7, 9, and 10 (Break-even & decision boundaries)
│   ├── payload/                     # Chart 1 (Payload size vs. original size)
│   ├── performance/                 # Charts 2, 3, 4, 5, and 8 (Latency & relative gain)
│   └── resources/                   # Chart 6 (CPU & memory usage)
│
├── results/                         # Generated research tables and manuscripts
│   ├── reports/                     # Compiled PDF manuscripts and LaTeX bundles
│   │   ├── SerialBench_Report.pdf
│   │   └── serialbench_manuscript.tex
│   └── tables/                      # Structured benchmark tables (CSV and Markdown)
│       ├── table1_config_summary.csv & .md
│       ├── table2_encoding_decoding.csv & .md
│       ├── table3_payload_transmission.csv & .md
│       ├── table4_e2e_relative_gain.csv & .md
│       ├── table5_workload_network_comparative.csv & .md
│       ├── table6_breakeven_tradeoffs.csv & .md
│       └── table7_decision_framework_recommendations.csv & .md
│
├── src/                             # Core Python application source code
│   ├── __init__.py                  # Package root
│   │
│   ├── analysis/                    # Statistical analysis, modeling, and reporting
│   │   ├── __init__.py
│   │   ├── breakeven.py             # Closed-form break-even bandwidth & payload engine
│   │   ├── comparison.py            # Format pairwise comparative metrics
│   │   ├── decision_model.py        # 3-Zone Framework and performance regime classifier
│   │   ├── empirical_probe.py       # Real-time empirical serialization probe with caching
│   │   ├── energy_model.py          # Device CPU wattage & RF radio battery drain model
│   │   ├── latex_report.py          # IEEEtran-compliant LaTeX manuscript compiler
│   │   ├── pdf_report.py            # ReportLab multi-page publication PDF generator
│   │   ├── plots.py                 # Automated Matplotlib plotting engine (10 charts)
│   │   ├── statistics.py            # Descriptive statistics, 95% CIs, and Cohen's d
│   │   ├── surface_radar.py         # 3D decision manifold mesh and 5-axis radar data
│   │   └── tables.py                # Automated compiler for Tables 1-7 (.csv & .md)
│   │
│   ├── api/                         # REST API layer (FastAPI & HTTPX)
│   │   ├── __init__.py
│   │   ├── client.py                # Asynchronous HTTP client for benchmark dispatch
│   │   ├── routes.py                # Router implementing 36 REST endpoints
│   │   └── server.py                # FastAPI app, Swagger template, lifespan, and server class
│   │
│   ├── benchmark/                   # Benchmark execution engine
│   │   ├── __init__.py
│   │   ├── experiment.py            # Experiment matrix builder and cell definition
│   │   ├── history.py               # Thread-safe atomic persistence for history
│   │   ├── research.py              # Isolated 5-record batch research benchmark engine
│   │   ├── result_writer.py         # Atomic streaming CSV/JSONL result persistence
│   │   ├── runner.py                # Central orchestrator with ThreadPoolExecutor
│   │   └── timer.py                 # High-resolution monotonic hardware clock timer
│   │
│   ├── data/                        # Workload catalog and synthetic generation
│   │   ├── __init__.py
│   │   ├── generator.py             # Seeded synthetic generator for 4 data structures
│   │   ├── validator.py             # Deep semantic equality round-trip validator
│   │   └── workloads.py             # Catalog of 30 canonical workload presets
│   │
│   ├── metrics/                     # Instrumentation and profiling
│   │   ├── __init__.py
│   │   ├── collector.py             # Aggregator building unified MetricRecord instances
│   │   ├── latency.py               # Detailed timing breakdown container
│   │   ├── memory_profile.py        # tracemalloc heap allocations and psutil RSS profiler
│   │   ├── resources.py             # Process CPU and memory sampling
│   │   └── size.py                  # Payload byte measurements and reduction metrics
│   │
│   ├── network/                     # Application-layer network emulation
│   │   ├── __init__.py
│   │   ├── controller.py            # Token-bucket rate limiter and latency injector
│   │   └── profiles.py              # Canonical network link profile registry
│   │
│   └── serialization/               # Serialization format implementations
│       ├── __init__.py              # Format export and convenience helpers
│       ├── base.py                  # Abstract BaseSerializer interface contract
│       ├── gzip_json.py             # GzipJSONSerializer (JSON + GZIP level 6)
│       ├── json_serializer.py       # JSONSerializer (UTF-8 JSON baseline)
│       ├── messagepack_serializer.py# MessagePackSerializer (Binary MessagePack)
│       └── registry.py              # Thread-safe SerializerRegistry factory
│
├── tests/                           # Complete test suite (471 automated tests)
│   ├── __init__.py
│   ├── conftest.py                  # Shared Pytest fixtures and mock objects
│   ├── test_dashboard_api.py        # FastAPI endpoints and control lifecycle (9 tests)
│   ├── test_data.py                 # Workload catalog and synthetic generators (97 tests)
│   ├── test_decision_model.py       # 3-Zone model and break-even math (82 tests)
│   ├── test_history.py              # Atomic history persistence (2 tests)
│   ├── test_integration.py          # Full end-to-end publishing pipelines (29 tests)
│   ├── test_network.py              # Token-bucket pacer and latency injection (68 tests)
│   ├── test_new_features.py         # Memory profiler, battery model, uploads (14 tests)
│   ├── test_pipeline.py             # Execution matrix, timers, result writer (122 tests)
│   ├── test_plots.py                # Automated plot generation (3 tests)
│   ├── test_serialization.py        # Serializer contracts and fidelity (43 tests)
│   └── test_tables.py               # Table generation verification (2 tests)
│
├── .gitignore                       # Git ignore exclusions
├── pyproject.toml                   # Standard Python packaging and build configuration
├── pyrightconfig.json               # Static type-checking configuration
├── README.md                        # Project landing page (Untouched)
└── requirements.txt                 # Pinned project dependencies
```

---

## 3. Package Responsibilities

### 3.1 `src/serialization/`
Implements the core strategy pattern for serialization. All serializers implement `BaseSerializer`. Adding a new format (such as Protobuf or Avro) requires only implementing `BaseSerializer` and registering it with `SerializerRegistry`.

### 3.2 `src/network/`
Provides cross-platform, unprivileged network simulation. Uses a token-bucket rate limiter to throttle bandwidth to the profile's bps cap and injects one-way propagation delay without touching kernel network drivers.

### 3.3 `src/benchmark/`
The execution engine. Manages matrix generation, monotonic timing, multi-threading, warm-up run isolation, and crash-safe streaming persistence to disk.

### 3.4 `src/analysis/`
The scientific brain. Converts raw metric records into academic deliverables:
- Computes closed-form break-even limits.
- Evaluates the 3-Zone Decision Framework.
- Simulates physical battery consumption across mobile and IoT hardware.
- Emits CSV tables, Markdown summaries, publication charts, ReportLab PDFs, and LaTeX source files.

### 3.5 `src/api/`
The communication interface. Exposes 33 endpoints via FastAPI, mounts the web dashboard, provides an embedded Swagger UI, and handles binary payload benchmarking.

---

## 4. Cross-References

- [System Architecture](System_Architecture.md)
- [Setup & Installation](Setup.md)
- [API Reference](API_Reference.md)
- [Configuration Reference](Configuration_Reference.md)
