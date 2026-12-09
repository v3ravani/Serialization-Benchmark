# Benchmark Environment & Scope Disclaimer

This document records the exact hardware, software, and modeling assumptions under which the **Serialization-Benchmark (`v1.0.0`)** paper results were collected, along with important scope limitations for interpreting and reproducing those measurements.

---

## 1. Reference Testbed Specifications

All authoritative experimental outputs in `research-paper/research_experiment_outputs/` were recorded on the following reference machine (`environment_parameters.json`, recorded `2026-12-05T17:11:12Z`):

| Component | Specification |
| :--- | :--- |
| **Operating System** | Windows 11 (`Windows-11-10.0.26200-SP0`, 64-bit) |
| **CPU** | AMD Ryzen 5 5500U (`AMD64 Family 23 Model 104 Stepping 1, AuthenticAMD`, 12 logical cores) |
| **System Memory (RAM)** | 7.33 GB |
| **Python Runtime** | CPython `3.14.6` |
| **Core Libraries** | `orjson 3.13.0`, `msgpack 1.2.2`, `compression.zstd` (Python stdlib), `gzip`/`zlib` (stdlib) |
| **Analysis & Server Stack** | `numpy 2.5.1`, `scipy 1.18.1`, `pandas 3.0.3`, `matplotlib 3.11.0`, `fastapi 0.139.0`, `uvicorn 0.50.0`, `httpx 0.28.1`, `psutil 7.2.2` |

---

## 2. Modeling & Scope Disclaimers

1. **Analytic Network Profiles (Not Physical WAN Links):**
   - End-to-end latency across `FAST` (1000 Mbps / 1 ms), `MODERATE` (100 Mbps / 15 ms), `SLOW` (10 Mbps / 50 ms), and `VERY_SLOW` (1 Mbps / 150 ms) combines **measured in-process serialization/compression wall-clock time** with an **analytic one-way transmission + propagation model** ($T_t = S_{\text{wire}} / B + L$), complemented by local FastAPI `POST /data` HTTP ingestion verification (`600/600` checks).
   - Real production networks introduce TCP slow-start, congestion, TLS handshakes, packet loss, and proxy hops not modeled by $T_t$.

2. **Hardware-Dependent Timing Variance:**
   - **Deterministic quantities** (`raw_bytes`, `wire_bytes`, `compression_ratio`, `reduction_pct`, `t_t_ms`, and network `Regime` classifications) are **100% invariant** across machines and runs.
   - **Wall-clock CPU timings** (`t_s_ms`, `t_c_ms`, `t_dc_ms`, `t_d_ms`, `t_e2e_ms`) and timing-derived boundary ties (`table_05`, `table_06`, `table_07`) naturally vary across CPUs, OS schedulers, and background load. In an independent full re-run on the reference testbed (`v1.0.0`), `Table 04` `Mean_E2E_ms` showed a **0.07% median difference**, **37/37 (100%)** paired hypothesis-test direction and significance agreement, and **28/28 (100%)** network regime agreement.

3. **Synthetic Dataset Scope:**
   - The 100 benchmark datasets (`500` records, `458.69 KB`, Shannon entropy `4.9871–5.2231 bits/byte`) are synthetically generated enterprise/healthcare-like JSON payloads designed for controlled structural and compressibility evaluation. Workloads with substantially higher entropy (e.g., pre-encrypted blobs or binary media) or different nesting schemas will exhibit different compression ratios.

4. **Single-Process Python Measurements:**
   - CPU, memory (`tracemalloc` peak heap and `psutil` RSS), and throughput metrics reflect CPython `3.14.6` single-process execution and may differ under PyPy, multi-process workers, or non-Python runtimes.

---

## 3. Intended Use

This repository and accompanying manuscript are provided **for research, educational, and architectural benchmarking purposes**. Before making production serialization changes, validate candidate formats against your own production payloads, target runtime, and live network conditions.
