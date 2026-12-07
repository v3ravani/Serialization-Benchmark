# Serialization-Benchmark: Configuration Reference

## 1. Overview

Serialization-Benchmark execution behavior, experimental parameters, network emulation topologies, and analytical decision thresholds are declared via YAML configuration files located in `code/config/`.

This document specifies all configuration keys, accepted data types, default values, valid ranges, and operational impacts.

---

## 2. Experiment Configuration (`config/experiment.yaml`)

The primary configuration file controlling the benchmark matrix:

```yaml
experiment:
  name: "serialization_tradeoff_benchmark"
  version: "1.0"
  repetitions: 10
  warmup_runs: 2

workloads:
  sizes:
    small_kb: 10
    medium_kb: 500
    large_kb: 5000
  redundancy_levels:
    - "low"
    - "medium"
    - "high"
  data_structures:
    - "flat"
    - "nested"
    - "text_heavy"
    - "numeric"

serializers:
  - "json"
  - "json_gzip"
  - "messagepack"

gzip:
  compression_level: 6

analysis:
  thresholds:
    no_switch: 0.05
    switch: 0.20
```

### 2.1 Schema & Field Reference

| Section | Parameter | Type | Default | Valid Range | Description & Operational Impact |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `experiment` | `name` | string | `"serialization_tradeoff_benchmark"` | Non-empty string | Experiment session name used in headers and output logs. |
| `experiment` | `version` | string | `"1.0"` | Semver string | Experiment schema specification version. |
| `experiment` | `repetitions` | integer | `10` | $1 \le N \le 100$ | Number of measured trials recorded per Cartesian cell. Higher values increase statistical confidence. |
| `experiment` | `warmup_runs` | integer | `2` | $0 \le k \le 10$ | Number of unrecorded priming runs executed prior to measurement to warm CPU instruction caches and memory pools. |
| `workloads.sizes` | `small_kb` | float | `10.0` | $> 0$ | Target uncompressed JSON size for the Small workload tier in KB. |
| `workloads.sizes` | `medium_kb`| float | `500.0` | $> 0$ | Target uncompressed JSON size for the Medium workload tier in KB. |
| `workloads.sizes` | `large_kb` | float | `5000.0`| $> 0$ | Target uncompressed JSON size for the Large workload tier in KB (~5 MB). |
| `workloads` | `redundancy_levels` | list | `["low", "medium", "high"]` | Subsets of `low`, `medium`, `high` | Entropy levels controlling string pool sizes (500 tokens for low, 50 for medium, 5 for high). |
| `workloads` | `data_structures` | list | `["flat", "nested", "text_heavy", "numeric"]` | Subsets of archetypes | Schemas included in the benchmark matrix. |
| `serializers` | `serializers` | list | `["json", "json_gzip", "messagepack"]` | Registered names | Formats evaluated in the benchmark. |
| `gzip` | `compression_level` | integer | `6` | $1 \le L \le 9$ | Gzip zlib DEFLATE compression level. Level 6 represents the industry standard Pareto optimum. |
| `analysis.thresholds` | `no_switch` | float | `0.05` | $0.0 \le T < \text{switch}$ | Upper bound threshold for Zone 1 (5% gain). Latency gains below this recommend staying with JSON. |
| `analysis.thresholds` | `switch` | float | `0.20` | $> \text{no\_switch}$ | Lower bound threshold for Zone 3 (20% gain). Latency gains at or above this recommend switching formats. |

---

## 3. Network Profiles Configuration (`config/network_profiles.yaml`)

Defines canonical link parameters for application-layer network simulation:

```yaml
profiles:
  FAST:
    name: "Fast Local Network / LAN"
    bandwidth_mbps: 1000.0
    latency_ms: 1.0
  MODERATE:
    name: "Moderate Broadband"
    bandwidth_mbps: 100.0
    latency_ms: 15.0
  SLOW:
    name: "Slow Broadband / 4G Cellular"
    bandwidth_mbps: 10.0
    latency_ms: 50.0
  VERY_SLOW:
    name: "Restricted Mobile / 3G Network"
    bandwidth_mbps: 1.0
    latency_ms: 150.0
```

### 3.1 Network Profile Parameters

| Profile Key | Bandwidth (`bandwidth_mbps`) | One-Way Latency (`latency_ms`) | Typical Real-World Network Scenario |
| :--- | :---: | :---: | :--- |
| `FAST` | $1000.0\text{ Mbps}$ (1 Gbps) | $1.0\text{ ms}$ | Data center interconnect, localhost microservices, Gigabit LAN. |
| `MODERATE` | $100.0\text{ Mbps}$ | $15.0\text{ ms}$ | High-speed residential fiber broadband, low-latency metropolitan Wi-Fi. |
| `SLOW` | $10.0\text{ Mbps}$ | $50.0\text{ ms}$ | 4G LTE cellular, congested public Wi-Fi, cross-region cloud WAN. |
| `VERY_SLOW` | $1.0\text{ Mbps}$ | $150.0\text{ ms}$ | 3G mobile cellular, remote satellite internet, edge sensor links. |

---

## 4. Command-Line Interface (CLI) Arguments

Run all CLI scripts from the `code/` directory.

### 4.1 `experiments/run_experiment.py`
Executes benchmark sessions from the terminal:

| Flag | Type | Default | Description |
| :--- | :---: | :--- | :--- |
| `--config` | Path | `config/experiment.yaml` | Path to custom YAML experiment configuration. |
| `--output` | Path | `data/results` | Root destination directory for raw CSV/JSONL records. |
| `--quick` | flag | `False` | Run only small workloads with reduced repetitions (smoke test). |
| `--reps` | int | `10` (or YAML value) | Override repetition count per cell. |
| `--warmup` | int | `2` (or YAML value) | Override warm-up count per cell. |
| `--dataset` | Path | `None` | Path to a custom JSON dataset file to benchmark across all formats and profiles. |
| `--analyze` | flag | `False` | Run statistical analysis on results after the experiment completes. |
| `--verbose` | flag | `False` | Enable DEBUG logging. |
| `--no-progress` | flag | `False` | Disable progress bar output. |

### 4.2 `experiments/generate_reports.py`
Compiles all 7 tables and 10 plots:

| Flag | Type | Default | Description |
| :--- | :---: | :--- | :--- |
| `--input` | Path | `None` | Path to raw `.jsonl` or `.csv` results file. If omitted, runs quick benchmark. |
| `--quick` | flag | `False` | Run a quick benchmark before generating reports. |
| `--plots-dir` | Path | `plots` | Destination directory for Charts 1–10. |
| `--tables-dir` | Path | `results/tables` | Destination directory for Tables 1–7. |
| `--verbose` | flag | `False` | Enable verbose DEBUG logging. |

### 4.3 `experiments/reproduce.py`
Single-configuration verification runner:

| Flag | Type | Default | Description |
| :--- | :---: | :--- | :--- |
| `--workload` | str | *(required)* | Workload catalog name (e.g., `flat_medium_high`). |
| `--format` | str | *(required)* | Registered serializer format (`json`, `json_orjson`, `json_gzip`, `json_zstd`, `messagepack`, `messagepack_gzip`). |
| `--profile` | str | *(required)* | Network profile (`FAST`, `MODERATE`, `SLOW`, `VERY_SLOW`). |
| `--reps` | int | `5` | Number of measured repetitions. |
| `--warmup` | int | `1` | Number of warmup iterations. |
| `--save` | flag | `False` | Save results to `data/results/raw/` as CSV + JSONL. |
| `--output` | Path | `data/results` | Root directory for saved results. |
| `--verbose` | flag | `False` | Enable DEBUG logging. |

---

## 5. Cross-References

- [System Architecture](System_Architecture.md)
- [Setup & Installation](Setup.md)
- [Benchmark Methodology](Benchmark_Methodology.md)
- [API Reference](API_Reference.md)
