# Serialization-Benchmark (`docs/`)

Documentation directory for **Evaluating Serialization Formats Across Workload Scales and Analytic Network Models**.

See the [repository README](../README.md) for the project overview, [code/README.md](../code/README.md) for the implementation layout, and [research_paper.pdf](../research-paper/research_paper/research_paper.pdf) for the compiled paper.

## Contents

### Getting Started & Operations
- [Requirements.md](Requirements.md): System, Python, and dependency requirements.
- [Setup.md](Setup.md): Installation, FastAPI server startup, and `/health` verification.
- [Guide.md](Guide.md): CLI runners, interactive dashboard, and experiment reproduction guide.
- [Configuration_Reference.md](Configuration_Reference.md): YAML experiment and network profile settings.

### Architecture & API
- [Project_Structure.md](Project_Structure.md): Repository directory layout and module responsibilities.
- [System_Architecture.md](System_Architecture.md): Component architecture, serializer registry, and FastAPI harness.
- [Data_flow.md](Data_flow.md): End-to-end payload lifecycle across serialization, network simulation, and storage.
- [Entity-Relation.md](Entity-Relation.md): Dataset schemas, result records, and history entities.
- [API_Reference.md](API_Reference.md): REST API endpoints, request/response schemas, and serializer headers.

### Methodology, Metrics & Testing
- [Benchmark_Methodology.md](Benchmark_Methodology.md): Experimental design, timing protocols, and statistical analysis.
- [Metrics_Glossary.md](Metrics_Glossary.md): Metric definitions, units, and break-even bandwidth formulas.
- [Tests.md](Tests.md): Automated `pytest` suite structure and verification commands.

### Troubleshooting
- [Help.md](Help.md): Frequently asked questions and general troubleshooting.
- [Troubleshooting_Performance.md](Troubleshooting_Performance.md): Measurement noise, timing quantization, and performance tuning.
