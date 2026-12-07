# Serialization-Benchmark: Project Directory & Codebase Structure

## 1. Overview

This document provides a structural walkthrough of the **Serialization-Benchmark** repository. It details the purpose, architectural role, and inter-dependencies of all directories, source packages, modules, assets, configuration files, and scripts.

---

## 2. Repository Directory Tree

```
Serialization-Benchmark/
├── code/                            # Application, webapp, datasets, benchmarks & tests
│   ├── assets/                      # Root branding assets
│   ├── config/                      # Declarative system configuration files
│   │   ├── experiment.yaml          # Experiment matrix, formats, thresholds, and repetitions
│   │   └── network_profiles.yaml    # Bandwidth and latency network emulation profiles
│   ├── dashboard/                   # Single-Page Web Application (Frontend)
│   │   ├── assets/                  # Logos, branding icons, and favicons
│   │   ├── docs.html                # Embedded documentation viewer
│   │   ├── index.html               # Main dashboard UI structure
│   │   ├── script.js                # UI interactivity, polling telemetry, and charts
│   │   └── style.css                # Design system and responsive layouts
│   ├── data/                        # Persistent runtime benchmark data
│   │   ├── history/                 # benchmark_history.json
│   │   └── results/raw/             # Raw MetricRecord CSV and JSONL files
│   ├── dataset-research/            # 500 synthetic research records & 100 5-record batches
│   ├── datasets/                    # Input and custom dataset directories
│   ├── experiments/                 # CLI execution harnesses and report generators
│   ├── plots/                       # Generated research figures (PNG format)
│   ├── research-results/            # 100 batch benchmark JSON results & manifest.json
│   ├── results/                     # Local dashboard/CLI tables (.csv/.md) and reports
│   ├── scripts/                     # Research experiment, statistical analysis, and figure scripts
│   ├── src/                         # Core Python application source code (analysis, api, benchmark, data, metrics, network, serialization)
│   ├── tests/                       # Complete test suite (546 automated tests across 13 modules)
│   ├── pyproject.toml               # Local dependency metadata, editable install, and pytest configuration
│   ├── pyrightconfig.json           # Static type-checking configuration
│   ├── README.md                    # Component README for local setup and usage
│   └── requirements.txt             # Pinned project dependencies
│
├── research-paper/                  # Research paper manuscripts, figures, tables & outputs
│   ├── research_paper/              # Compiled research_paper.pdf, main.tex, references.bib, figures/, tables/
│   └── research_experiment_outputs/ # Dataset profiles, experimental CSVs, figures & statistical reports
│
├── docs/                            # Complete technical documentation suite
│   ├── README.md
│   ├── System_Architecture.md
│   ├── Setup.md
│   ├── Data_flow.md
│   ├── Entity-Relation.md
│   ├── Requirements.md
│   ├── Tests.md
│   ├── Guide.md
│   ├── Help.md
│   ├── API_Reference.md
│   ├── Benchmark_Methodology.md
│   ├── Metrics_Glossary.md
│   ├── Configuration_Reference.md
│   ├── Project_Structure.md
│   └── Troubleshooting_Performance.md
│
├── .gitignore                       # Git ignore exclusions
└── README.md                        # Project landing page and quickstart
```

---

## 3. Internal Module Responsibilities

### 3.1 `src/serialization/`
Implements the core strategy pattern for serialization. All serializers implement `BaseSerializer`. Adding a new format (such as Protobuf or Avro) requires only implementing `BaseSerializer` and registering it with `SerializerRegistry`.

### 3.2 `src/network/`
Provides portable, unprivileged user-space network simulation. Uses a token-bucket rate limiter to throttle bandwidth to the profile's bps cap and injects one-way propagation delay without touching kernel network drivers.

### 3.3 `src/benchmark/`
The execution engine. Manages matrix generation, monotonic timing, multi-threading, warm-up run isolation, and crash-safe streaming persistence to disk.

### 3.4 `src/analysis/`
The scientific brain. Converts raw metric records into academic deliverables:
- Computes closed-form break-even limits.
- Evaluates the 3-Zone Decision Framework.
- Simulates physical battery consumption across mobile and IoT hardware.
- Emits CSV tables, Markdown summaries, publication charts, ReportLab PDFs, and LaTeX source files.

### 3.5 `src/api/`
The communication interface. Exposes 37 router endpoints via FastAPI (`src/api/routes.py`) plus 4 application-level UI/redirect routes (`/`, `/docs`, `/style.css`, `/favicon.ico`) and 4 static directory mounts (`/dashboard`, `/assets`, `/plots`, `/results`) in `src/api/server.py` (41 route decorators total, excluding static mounts and FastAPI auto-generated OpenAPI routes), provides an embedded Swagger UI, and handles binary payload benchmarking.

---

## 4. Cross-References

- [System Architecture](System_Architecture.md)
- [Setup & Installation](Setup.md)
- [API Reference](API_Reference.md)
- [Configuration Reference](Configuration_Reference.md)
