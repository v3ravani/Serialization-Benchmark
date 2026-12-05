# Experimental Verification & Audit Report (Revised)

**Project:** Sterilization-Benchmark  
**Authors:** Prithvi Kharje, Viraj Ravani  
**Audit Date:** 2026-12-05  

---

## 1. Reconciliation of the 6 Identified Numerical & Methodological Inconsistencies

1. **Workload-Scaling Run Counts (420 vs. 1,680):**
   - *Finding:* The previous Abstract stated "420 scaling runs" (from an earlier 5-repetition run: $7 \times 3 \times 4 \times 5 = 420$) even after Experiment B was upgraded to 20 repetitions.
   - *Correction:* Clarified the exact two-level execution structure everywhere in `main.tex`:
     - **Experiment A:** $100 \times 3 \times 5 = \mathbf{1,500}$ physical serialize/deserialize executions, evaluated across 4 network profiles = **6,000** factorial observations (+ 300 HTTP `POST /data` checks).
     - **Experiment B:** $7 \times 3 \times 20 = \mathbf{420}$ physical serialize/deserialize executions, evaluated across 4 network profiles = **1,680** scaling observations.
     - **Experiment C:** $3 \times 3 = \mathbf{9}$ CPU/heap resource profiles.

2. **Payload Reduction Aggregation Method (65.27% vs. 65.55% and 5.43% vs. 5.38%):**
   - *Finding:* `table_04` reported the **mean of per-dataset percentage reductions** ($65.27\% \pm 3.28\%$ SD for GZIP-JSON; $5.43\% \pm 0.69\%$ SD for MessagePack), whereas `hypothesis_tests_paired_100_datasets.csv` reported the **aggregate byte-sum reduction** $1 - \sum S_{\text{wire}} / \sum S_{\text{orig}}$ ($65.55\%$ and $5.38\%$).
   - *Correction:* Explicitly defined the unweighted mean of per-dataset percentage reductions as the primary metric in Section IV-C and Table IV, and reported both values in Section V-A for full transparency.

3. **Dataset Sizes vs. Scaling-Tier Payload Sizes (KB vs. KiB & -99 B Wrapper Offset):**
   - *Finding:* $T_1$ (`4.26 KiB` = 4,366 B, `batch_001.json` alone) differed from the 100-dataset mean (`4,697.0 B` = `4.59 KiB`), and $T_6$ (`469,599 B` = `458.59 KiB`) was 99 B smaller than the sum of 100 separate batches (`469,698 B` = `458.69 KiB`).
   - *Correction:* Standardized on binary **KiB** ($1\,\text{KiB} = 1024\,\text{B}$) across text, tables, and Figure 7, and explicitly documented that $T_1$ uses `batch_001.json` and $T_6$ merges 100 separate JSON array wrappers (`[...]`) into one array (saving 99 bytes).

4. **MODERATE Network Profile Winner Difference (Experiment A vs. Experiment B):**
   - *Finding:* Under `MODERATE` (100 Mbps, 15 ms), Experiment A showed MessagePack winning 80/100 datasets (mean `15.4102 ms` vs. GZIP `15.4833 ms`), whereas Experiment B $T_1$ (`batch_001`) showed GZIP-JSON (`15.3630 ms`) ahead of MessagePack (`15.3641 ms`).
   - *Correction:* Verified raw timing cells in `exp_a_100_datasets_cell_means.csv` and `exp_b_workload_scaling.csv`. On $T_1$, GZIP-JSON and MessagePack differ by only **0.0011 ms (1.1 microseconds)** — a statistical tie right at $T_1$'s empirical crossover ($B_{BE} = 100.55\text{ Mbps}$). Across all 100 datasets in Experiment A, the mean crossover is $75.58\text{ Mbps}$, so at 100 Mbps MessagePack wins 80/100 datasets by a narrow 0.47% margin. Both facts are now explicitly explained in Section V-C and labeled `"GZIP / MP Tie"` in Figure 7.

5. **Break-Even Bandwidth Revalidation (`B_BE`):**
   - *Finding:* `main.tex` previously cited stale 5-repetition Experiment B values (`148.00 Mbps` and `77.05 Mbps`).
   - *Correction:* Recalculated $B_{BE}$ from the verified 20-repetition Experiment B dataset (`167.79–285.26 Mbps` for JSON vs. GZIP across $T_1$–$T_6$; `100.55–147.54 Mbps` for MessagePack vs. GZIP across $T_1$–$T_7$) and from the 100-dataset Experiment A means (`125.95 Mbps` for JSON vs. GZIP; `75.58 Mbps` for MessagePack vs. GZIP). Updated `main.tex`, Table V, and Figure 9 accordingly.

6. **One-Way Transfer vs. Request-Response Roundtrip:**
   - *Finding:* Equations (1) and (2) use $1 \times L$ (one-way propagation latency), whereas "end-to-end latency" could be misread as a 2-way HTTP roundtrip ($2 \times L$).
   - *Correction:* Explicitly clarified in the Abstract, Methodology (Section IV-C), Table IV, Figure 8, and Conclusions that $T_t$ and $T_{E2E}$ represent **one-way** client-encode $\rightarrow$ network-transfer $\rightarrow$ server-decode latency.

---

## 2. Visual & Presentation Improvements

- **Figure 7 (`fig7_heatmap.png`):** Updated all tier labels to `KiB` and labeled `5 rec / MODERATE` as `GZIP / MP Tie (-0.9% vs JSON)`.
- **Figure 8 (`fig8_pareto.png`):** Converted from a cramped 1$\times$4 horizontal strip to a large, legible **2$\times$2 grid** with explicit `One-Way E2E Latency (ms)` y-axes.
- **Figure 9 (`fig9_breakeven.png`):** Added vertical reference lines and direct text annotations for the exact verified $B_{BE}$ crossover thresholds (`100.5` / `285.3 Mbps` for $T_1$; `123.2` / `257.5 Mbps` for $T_6$).
- **Author Attribution:** Updated to **Prithvi Kharje** and **Viraj Ravani**.

---

## 3. Unresolved / Explicitly Bounded Limitations

1. **Windows `psutil.cpu_times()` Timer Granularity:** On Small (5 records) MessagePack loops, CPU time fell below the 15.6 ms OS kernel tick resolution (wall-clock timing resolved 0.0478 ms/op).
2. **At $T_7$ (2,000 records) in Experiment B:** GZIP-JSON exhibited 3.09 ms lower mean CPU time than plain JSON due to Python 1.8 MiB string/object allocation variance during `json.loads`, so `B_BE` for JSON vs. GZIP at $T_7$ is not applicable (`DOMINANT_B`).
3. **Deterministic Network Model:** $T_t$ models 0% packet loss and zero TCP slow-start/jitter; real-world WAN variability is left to future work.
