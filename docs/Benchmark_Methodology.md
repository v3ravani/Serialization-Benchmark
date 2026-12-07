# Serialization-Benchmark: Scientific Benchmark Methodology

## 1. Overview & Research Objective

In distributed architectures (microservices, IoT edge computing, cloud-native RPC, mobile backends), serialization format selection involves a trade-off between **processing overhead** (wall-clock time spent serializing, compressing, decompressing, and deserializing) and **network transmission cost** (latency and bandwidth consumption over physical links).

**Serialization-Benchmark** implements a reproducible experimental methodology designed to characterize this trade-off under controlled conditions across both interactive `BenchmarkPipeline` runs and the full research suite (`code/scripts/run_full_experiments.py`).

---

## 2. Experimental Design

The benchmark evaluates an exhaustive multi-factorial Cartesian matrix:

$$\mathcal{M} = \mathcal{W} \times \mathcal{F} \times \mathcal{N} \times \mathcal{R}$$

Where:
- $\mathcal{W}$: Workload configurations (30 synthetic catalog presets in `src/data/workloads.py` + custom uploads for interactive runs; 100 enterprise-record datasets in `code/dataset-research/batches/` for Experiment A and 7 scaling tiers $T_1$–$T_7$ for Experiment B).
- $\mathcal{F}$: Serialization formats (`json`, `json_gzip`, `messagepack` by default in `config/experiment.yaml`; all 6 formats including `json_orjson`, `json_zstd`, and `messagepack_gzip` in `SerializerRegistry` and `scripts/run_full_experiments.py`).
- $\mathcal{N}$: 4 Network Profiles (`FAST`, `MODERATE`, `SLOW`, `VERY_SLOW`).
- $\mathcal{R}$: Measured repetitions per cell ($N = 5$ for Experiment A; $N = 50$ for Experiment B and the compression-level sweep).

```mermaid
flowchart TD
    subgraph Independent_Variables ["Independent Variables (Controlled Factors)"]
        F["Serialization Format<br/>(Interactive default: JSON, GZIP-JSON, MessagePack;<br/>Research suite: + orjson, Zstd-JSON, MessagePack+GZIP)"]
        S["Data Structure Type<br/>(Flat, Nested, Text-Heavy, Numeric)"]
        Z["Target Payload Size<br/>(10 KB, 500 KB, 5000 KB)"]
        E["Data Redundancy / Entropy<br/>(Low, Medium, High)"]
        B["Network Bandwidth<br/>(1000, 100, 10, 1 Mbps)"]
        L["One-Way Network Latency<br/>(1, 15, 50, 150 ms)"]
    end

    subgraph Benchmark_Harness ["Experimental Execution Harness"]
        MATRIX["Cartesian Matrix Scheduler"]
        WARMUP["Warm-Up Discard Phase (k=1..2)"]
        MEASURE["Measured Trials (N=3..10)"]
    end

    subgraph Dependent_Variables ["Dependent Variables (Observed Metrics)"]
        TSER["T_ser (Serialization Stage Duration)"]
        TDESER["T_deser (Deserialization Stage Duration)"]
        SIZE["Payload Wire Size (Bytes)"]
        TNET["T_net (Network Transfer Time)"]
        TE2E["T_e2e (End-to-End Latency)"]
        CPU["Process CPU Time & % (psutil)"]
        MEM["Heap Peak Allocation & RSS"]
        ENERGY["Physical Energy (Joules)"]
    end

    Independent_Variables --> MATRIX
    MATRIX --> WARMUP --> MEASURE --> Dependent_Variables
```

---

## 3. Variable Definitions

### 3.1 Independent Variables
1. **Serialization Format ($\mathcal{F}$)**:
   - `json`: Uncompressed UTF-8 JSON text baseline (`ensure_ascii=False`, compact separators).
   - `json_orjson`: Native compiled `orjson` UTF-8 JSON serializer.
   - `json_gzip`: Standard RFC 1952 DEFLATE compression at level 6 applied to UTF-8 JSON bytes.
   - `json_zstd`: Zstandard compression at level 3 applied to UTF-8 JSON bytes.
   - `messagepack`: Schema-free binary format utilizing type tags and binary byte enforcement.
   - `messagepack_gzip`: DEFLATE compression at level 6 applied to packed MessagePack bytes.
2. **Data Structure ($\mathcal{S}$)**:
   - `flat`: Scalar key-value pairs (simulating REST APIs).
   - `nested`: Deeply branched tree structures with metadata arrays.
   - `text_heavy`: High-density text corpora.
   - `numeric`: High-density arrays of IEEE 754 64-bit floats and integers.
3. **Payload Size Tier ($\mathcal{Z}$)**:
   - Small ($10\text{ KB}$), Medium ($500\text{ KB}$), Large ($5000\text{ KB}$).
4. **Redundancy Level ($\mathcal{E}$)**:
   - Low (vocabulary pool $= 500$ tokens), Medium (pool $= 50$), High (pool $= 5$).
5. **Network Profile ($\mathcal{N}$)** *(one-way propagation `latency_ms`)*:
   - `FAST`: $1000.0\text{ Mbps}$, $1.0\text{ ms}$ one-way latency.
   - `MODERATE`: $100.0\text{ Mbps}$, $15.0\text{ ms}$ one-way latency.
   - `SLOW`: $10.0\text{ Mbps}$, $50.0\text{ ms}$ one-way latency.
   - `VERY_SLOW`: $1.0\text{ Mbps}$, $150.0\text{ ms}$ one-way latency.

### 3.2 Dependent Variables
- **$T_{ser}$**: Serialization wall-clock stage duration via `time.perf_counter_ns()` (ms).
- **$T_{deser}$**: Deserialization wall-clock stage duration via `time.perf_counter_ns()` (ms).
- **$S_{payload}$**: Wire payload size (bytes).
- **$T_{net}$**: Simulated network transit latency (ms).
- **$T_{e2e}$**: End-to-end latency ($T_{ser} + T_{net} + T_{deser}$) (ms).
- **Relative Gain**: Percentage latency reduction compared to JSON baseline (%).
- **Peak Heap Memory**: Peak byte allocations measured via `tracemalloc` (KB).
- **Process RSS**: Resident set size measured via `psutil` (MB).
- **Energy**: Total physical electrical consumption (Joules).

---

## 4. Controlled Variables & Experimental Rigor

To minimize confounding variables and experimental bias, Serialization-Benchmark enforces these controls:

| Controlled Factor | Experimental Control Mechanism |
| :--- | :--- |
| **Object Uniformity** | All serializers receive the exact same in-memory Python object generated from the identical random seed. |
| **Cold-Start Elimination** | Warm-up iterations are executed and discarded before statistics (Exp A: 1, Exp B: 5, Sweep: 5, Exp C: 3; interactive `BenchmarkPipeline`: configurable, default 2). |
| **Clock Stability** | High-resolution monotonic clock (`time.perf_counter_ns`) is used exclusively to eliminate system clock step drift. |
| **Simulation Isolation** | Injected network sleeps and token-bucket delays are measured separately and never added to stage serialization/deserialization durations. |
| **Deserialization Verification** | `BenchmarkPipeline` checks deep semantic equality (`validate_data()`); the hot loop in `run_full_experiments.py` checks decoded `list` type and record count (`len`), while full `==` round-trip equality is verified in the test suite. |
| **Headless Visualization** | Matplotlib is locked to the non-GUI `Agg` backend to avoid display server thread contention. |

---

## 5. Mathematical Formulations

### 5.1 End-to-End Latency
$$T_{e2e} = T_{ser} + T_{net} + T_{deser}$$

Where (with one-way propagation `latency_ms`):
$$T_{net} = \text{latency\_ms} + \left( \frac{S_{payload} \times 8}{\text{Bandwidth (bps)}} \right) \times 1000\text{ ms}$$

### 5.2 Relative Latency Gain
$$\text{Relative Gain (\%)} = \frac{T_{e2e,\text{JSON}} - T_{e2e,\text{alt}}}{T_{e2e,\text{JSON}}} \times 100\%$$

### 5.3 Break-Even Bandwidth ($B_{BE}$)
The break-even network bandwidth represents the exact transmission speed at which the network transit time difference between JSON and an alternative format exactly offsets their CPU encoding/decoding time difference:

$$\Delta T_{net} = \Delta T_{cpu}$$

$$\frac{S_{\text{JSON}} - S_{\text{alt}}}{B_{BE}} = (T_{ser,\text{alt}} + T_{deser,\text{alt}}) - (T_{ser,\text{JSON}} + T_{deser,\text{JSON}})$$

Solving for $B_{BE}$ in bytes per second and converting to megabits per second (with payload sizes in bytes and $\Delta T_{cpu} = \Delta T_{cpu,\text{ms}} / 1000$ in seconds):

$$B_{BE}\text{ (bytes/s)} = \frac{S_{\text{JSON}} - S_{\text{alt}}}{\Delta T_{cpu}}, \qquad B_{BE}\text{ (Mbps)} = \frac{(S_{\text{JSON}} - S_{\text{alt}}) \times 8}{\Delta T_{cpu} \times 1{,}000{,}000}$$

*Implementation conventions for $\Delta T_{cpu}$:*
- **Research statistical analysis (`scripts/run_statistical_analysis.py`):** Uses the difference between medians of the summed stage processing time stored in `t_cpu_ms` ($t_s + t_c + t_{dc} + t_d$, measured via `time.perf_counter_ns()`), which represents summed wall-clock stage durations rather than `psutil` process CPU time (`total_cpu_ms`).
- **Interactive API (`GET /api/decision/calculate` in `src/api/routes.py`):** Uses $(T_{ser,\text{MP}} + T_{deser,\text{MP}}) - (T_{ser,\text{JSON}} + T_{deser,\text{JSON}})$ for `JSON vs. MessagePack`, and isolated $(T_{comp,\text{GZIP}} + T_{decomp,\text{GZIP}})$ for `JSON vs. GZIP`.
- **Pipeline batch analyzer (`src/analysis/breakeven.py`):** Uses mean $(T_{ser} + T_{deser})$ differences for `JSON vs. MessagePack`, and `GzipJSONSerializer`'s folded $(T_{ser,\text{GZIP}} + T_{deser,\text{GZIP}})$ for `JSON vs. GZIP`.

A positive break-even bandwidth exists in two valid crossover regimes:
- **Case A (Smaller payload, higher CPU cost: $S_{\text{JSON}} > S_{\text{alt}}$ and $\Delta T_{cpu} > 0$):**
  - When actual bandwidth $B < B_{BE}$: The network link is slow; payload reduction dominates; **Alternative format is faster**.
  - When actual bandwidth $B > B_{BE}$: The network link is fast; CPU compute dominates; **Uncompressed JSON is faster**.
- **Case B (Larger payload, lower CPU cost: $S_{\text{JSON}} < S_{\text{alt}}$ and $\Delta T_{cpu} < 0$):**
  - When actual bandwidth $B > B_{BE}$: The network link is fast enough that faster CPU processing outweighs the larger wire payload; **Alternative format is faster**.
  - When actual bandwidth $B < B_{BE}$: The network link is too slow for the larger payload; **Uncompressed JSON is faster**.
- **No Valid Crossover (`None` / `null`):** When either delta is zero, when the deltas have opposite signs (strict dominance in both wire size and CPU time), or when any input is non-finite, no positive crossover exists and $B_{BE}$ is reported as `None` (`null` in JSON).

---

## 6. The 3-Zone Decision Framework

```
                          RELATIVE LATENCY GAIN OVER JSON (%)
 0%                      5%                                  20%                    100%
 ┌───────────────────────┬───────────────────────────────────┬─────────────────────────┐
 │   ZONE 1: NO SWITCH   │        ZONE 2: EVALUATE           │     ZONE 3: SWITCH      │
 │  Gain < 5%            │   5% <= Gain < 20%                │   Gain >= 20%           │
 │  Stay with JSON       │   Depends on Bottleneck Regime    │   Switch to Alternative │
 └───────────────────────┴───────────────────────────────────┴─────────────────────────┘
```

### 6.1 Regime Classification in Zone 2
When performance falls in the marginal evaluation zone (5% to 20%), the decision hinges on the dominant bottleneck:
- **Network-Bound Regime**:
  $$|T_{net,\text{saved}}| > |T_{cpu,\text{overhead}}| \times 2$$
  *Recommendation*: **Switch**. Network bandwidth savings outweigh CPU overhead.
- **CPU-Bound Regime**:
  $$|T_{cpu,\text{overhead}}| > |T_{net,\text{saved}}| \times 2$$
  *Recommendation*: **Stay with JSON**. Serialization computation degrades server throughput.
- **Balanced Regime**:
  $$\text{Neither condition holds}$$
  *Recommendation*: **Context-dependent** based on infrastructure cost profile.

---

## 7. Statistical Aggregation Protocol

For each experimental cell across $N$ measured repetitions ($x_1, x_2, \dots, x_N$):

1. **Sample Mean ($\bar{x}$)**:
   $$\bar{x} = \frac{1}{N} \sum_{i=1}^{N} x_i$$
2. **Sample Standard Deviation ($s$)**:
   $$s = \sqrt{\frac{1}{N-1} \sum_{i=1}^{N} (x_i - \bar{x})^2}$$
3. **95% Confidence Interval ($CI_{95}$)**:
   $$CI_{95} = \bar{x} \pm t_{crit} \left( \frac{s}{\sqrt{N}} \right)$$
   Where $t_{crit}$ is the two-tailed Student's t-value with $N-1$ degrees of freedom.
4. **Effect Size (Cohen's $d$)**:
   Quantifies the standardized difference between format $A$ and JSON:
   $$d = \frac{\bar{x}_{\text{JSON}} - \bar{x}_{\text{alt}}}{s_{pooled}}$$

---

## 8. Threats to Validity

### 8.1 Internal Validity
- **OS Clock Resolution**: On Windows, default scheduler and timer tick granularity can be coarse (historically ~15.6 ms on unconfigured hosts, depending on OS version, multimedia timer resolution, and power settings). Serialization-Benchmark mitigates this for elapsed-time measurement by using `time.perf_counter_ns()`, which provides integer nanosecond units from Python's monotonic high-resolution timing interface; actual clock resolution and measurement accuracy depend on the underlying platform rather than guaranteeing sub-microsecond accuracy on every system.
- **CPython Global Interpreter Lock (GIL)**: Concurrent multi-threading shares the GIL. Serialization-Benchmark benchmarks each cell within thread workers while isolating CPU counters via `psutil`.

### 8.2 External Validity
- **Synthetic vs. Production Data**: Synthetic structures approximate real workloads. Serialization-Benchmark mitigates this by providing custom JSON dataset uploads (`POST /api/workloads/upload`).
- **Application-Layer vs. Kernel Pacing**: Token-bucket pacing accurately models link transit times without requiring Linux root permissions, but does not simulate OS TCP stack retransmissions.

---

## 9. Cross-References

- [System Architecture](System_Architecture.md)
- [Metrics Glossary](Metrics_Glossary.md)
- [Requirements](Requirements.md)
- [Tests & Verification](Tests.md)
