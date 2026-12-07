# Serialization-Benchmark: Comprehensive Metrics Glossary

## 1. Overview

This document provides specifications for every physical measurement, derived metric, statistical aggregation, and decision threshold utilized across **Serialization-Benchmark**.

---

## 2. Latency & Timing Metrics

All latency components are recorded in milliseconds (**ms**) using integer nanosecond elapsed-time deltas from `time.perf_counter_ns()` (actual underlying clock resolution is platform-dependent).

| Metric Symbol / Key | Display Name | Unit | Measurement Method | Mathematical Definition / Calculation | Practical Interpretation |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `t_ser_ms` | **Serialization Time** ($T_{ser}$) | ms | Monotonic clock (`time.perf_counter_ns()`) before/after `serialize()` | $\frac{t_{stop} - t_{start}}{1,000,000}$ | Wall-clock duration required to encode the Python object into wire bytes. For Gzip/Zstd serializers, includes compression. |
| `t_comp_ms` | **Compression Time** ($T_{comp}$) | ms | Monotonic clock around Gzip compression | $\frac{t_{comp\_stop} - t_{comp\_start}}{1,000,000}$ | Pure compression phase time within Gzip serializer. Zero for JSON and MessagePack. |
| `t_net_ms` | **Network Transit Time** ($T_{net}$) | ms | Simulated via Token-Bucket byte pacing + sleep | $\text{latency\_ms} + \left( \frac{S_{payload} \times 8}{\text{Bandwidth}} \right) \times 1000$ | Simulated one-way link propagation (`latency_ms`) and wire transmission delay. |
| `t_decomp_ms` | **Decompression Time** ($T_{decomp}$) | ms | Monotonic clock around Gzip decompression | $\frac{t_{decomp\_stop} - t_{decomp\_start}}{1,000,000}$ | Pure Gzip inflation time before JSON parsing. Zero for uncompressed formats. |
| `t_deser_ms` | **Deserialization Time** ($T_{deser}$) | ms | Monotonic clock (`time.perf_counter_ns()`) before/after `deserialize()` | $\frac{t_{stop} - t_{start}}{1,000,000}$ | Wall-clock duration required to decode wire bytes back into an in-memory Python object. |
| `t_processing_ms` | **Processing Time** ($T_{proc}$) | ms | Derived sum (`BenchmarkPipeline`) | $T_{ser} + T_{deser}$ | Summed encode and decode stage wall-clock duration (`time.perf_counter_ns()`) excluding network delay. |
| `t_cpu_ms` | **Summed Stage Processing Time** ($T_{\text{CPU}}$) | ms | Derived sum (`run_full_experiments.py`) | $t_s + t_c + t_{dc} + t_d$ | Sum of measured stage wall-clock durations (`time.perf_counter_ns()`); distinct from `total_cpu_ms`. |
| `t_e2e_ms` | **End-to-End Latency** ($T_{e2e}$) | ms | Derived sum | $T_{ser} + T_{net} + T_{deser}$ | Total one-way end-to-end request-path latency (client encode, one-way link transit, and decode). |
| `duration_sec` | **Total Run Duration** | s | Wall-clock elapsed time | $t_{session\_end} - t_{session\_start}$ | Total duration to execute the Cartesian matrix and warm-up cycles. |

---

## 3. Size & Compression Metrics

Payload sizes are measured in physical **bytes** (B).

| Metric Key | Display Name | Unit | Measurement Method | Mathematical Definition / Calculation | Practical Interpretation |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `original_size_bytes` | **Original Data Size** | Bytes | `len(json.dumps().encode('utf-8'))` | UTF-8 JSON byte length | Baseline data size representing uncompressed JSON text. |
| `payload_size_bytes` | **Wire Payload Size** ($S_{payload}$) | Bytes | `len(serialized_bytes)` | Physical length of byte array | Exact count of bytes sent across the network link. |
| `compression_ratio` | **Compression Ratio** ($CR$) | Ratio | Derived quotient | $\frac{S_{payload}}{S_{\text{JSON}}}$ | Measures relative wire footprint. $CR < 1.0$ indicates compression; $CR = 1.0$ indicates baseline. |
| `payload_reduction_pct` | **Payload Reduction** | % | Derived percentage | $\left(1 - \frac{S_{payload}}{S_{\text{JSON}}}\right) \times 100\%$ | Percentage reduction in bandwidth footprint compared to JSON. |
| `bytes_saved` | **Bytes Saved** | Bytes | Derived difference | $S_{\text{JSON}} - S_{payload}$ | Absolute byte volume saved per request. |

---

## 4. Hardware Resource & Memory Metrics

Resource metrics track operating system page allocations and Python virtual machine memory arenas.

| Metric Key | Display Name | Unit | Measurement Method | Practical Interpretation |
| :--- | :--- | :---: | :--- | :--- |
| `peak_memory_mb` | **Peak Process Memory** | MB | `psutil.Process().memory_info().rss` | Peak Resident Set Size of the benchmark process allocated by the OS. |
| `ser_memory_mb` | **Serialization Heap Delta** | MB | `tracemalloc.get_traced_memory()[1]` | Peak Python heap allocation during `serialize()` execution. |
| `deser_memory_mb` | **Deserialization Heap Delta**| MB | `tracemalloc.get_traced_memory()[1]` | Peak Python heap allocation during `deserialize()` execution. |
| `total_cpu_ms` | **Process CPU Time Consumed** | ms | `psutil.Process().cpu_times()` | Cumulative OS user and system kernel CPU time spent executing the trial (distinct from `t_cpu_ms` wall-clock stage sum). |
| `ser_cpu_pct` | **Serialization CPU %** | % | `psutil.cpu_percent()` sample | Instantaneous CPU core utilization during encoding phase. |
| `deser_cpu_pct` | **Deserialization CPU %** | % | `psutil.cpu_percent()` sample | Instantaneous CPU core utilization during decoding phase. |

---

## 5. Physical Energy & Battery Metrics

Models electrical energy consumption combining processor draw and RF transceiver power.

| Metric | Unit | Calculation Formula | Practical Interpretation |
| :--- | :---: | :--- | :--- |
| **CPU Energy ($E_{cpu}$)** | Joules (J) | $P_{cpu} \times \left( \frac{T_{ser} + T_{deser}}{1000} \right)$ | Work performed by the host device CPU during encoding and decoding. |
| **Radio TX Energy ($E_{tx}$)** | Joules (J) | $P_{tx} \times \left( \frac{S_{payload} \times 8}{\text{Bandwidth (bps)}} \right)$ | Active RF radio transmission energy across 5G, 4G, or Wi-Fi. |
| **Radio Tail Energy ($E_{tail}$)** | Joules (J) | $P_{tail} \times T_{tail}$ | Energy dissipated during the RRC connected tail state after transmission ends. |
| **Total Energy per Request ($E_{req}$)** | Joules (J) | $E_{cpu} + E_{tx} + E_{tail}$ | Total electrical energy consumed by a single transaction. |
| **Energy Density** | $\mu Wh$ | $\left( \frac{E_{req}}{3600} \right) \times 1,000,000$ | Standard electrical energy in micro-Watt-hours. |
| **Battery Drain %** | % | $\left( \frac{E_{total\_batch}}{E_{battery\_joules}} \right) \times 100\%$ | Projected battery depletion across $N$ requests on target device. |

---

## 6. Comparative & Decision Metrics

Metrics that govern architectural format selection.

| Metric | Unit | Mathematical Definition | Decision Significance |
| :--- | :---: | :--- | :--- |
| **Relative Gain** | % | $\frac{T_{e2e,\text{JSON}} - T_{e2e,\text{alt}}}{T_{e2e,\text{JSON}}} \times 100\%$ | Key decision variable. $> 0\%$ means alternative is faster; $< 0\%$ means JSON is faster. |
| **Break-Even Bandwidth ($B_{BE}$)** | Mbps | $\frac{(S_{\text{JSON}} - S_{\text{alt}}) \times 8}{\Delta T_{cpu} \times 1{,}000{,}000}$ ($\Delta T_{cpu}$ in s; or $\times 1{,}000$ for ms) | Crossover speed when both deltas are non-zero with matching sign: if smaller & slower ($\Delta S > 0, \Delta T_{cpu} > 0$), alternative is faster below $B_{BE}$; if larger & faster ($\Delta S < 0, \Delta T_{cpu} < 0$), alternative is faster above $B_{BE}$; `None`/`null` when no crossover exists. Research analysis (`run_statistical_analysis.py`) sets $\Delta T_{cpu}$ from medians of `t_cpu_ms`; the interactive API (`routes.py`) uses isolated $T_{comp} + T_{decomp}$ for `JSON vs. GZIP`. |
| **Break-Even Payload ($S_{BE}$)** | Bytes | Linear interpolation to 5% gain | Minimum payload size needed for format switch to be justified. |
| **Decision Zone** | Enum | Thresholds: $<5\%$, $5-20\%$, $\ge 20\%$ | Zone 1 (No Switch), Zone 2 (Evaluate), Zone 3 (Switch). |
| **Workload Regime** | Enum | $|T_{net,\text{saved}}| \text{ vs } |T_{cpu,\text{overhead}}| \times 2$ | Classifies bottleneck as Network-Bound, CPU-Bound, or Balanced. |
| **Throughput** | req/s | $\frac{1000}{T_{e2e\text{ (ms)}}}$ | Theoretical maximum sequential transaction rate per client thread. |

---

## 7. Cross-References

- [System Architecture](System_Architecture.md)
- [Benchmark Methodology](Benchmark_Methodology.md)
- [Data Flow](Data_flow.md)
- [API Reference](API_Reference.md)
