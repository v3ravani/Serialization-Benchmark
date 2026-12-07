# Serialization-Benchmark: Troubleshooting & Frequently Asked Questions (FAQ)

## 1. Overview

This document provides technical troubleshooting diagnostics, remediation procedures, and answers to frequently asked questions regarding **Serialization-Benchmark**.

---

## 2. Troubleshooting Matrix

### 2.1 Installation & Startup Failures

#### Issue: Port 8765 Already in Use
- **Symptoms**: Running `python -m uvicorn src.api.server:app --port 8765` fails immediately with `[Errno 10048] error while attempting to bind on address ('127.0.0.1', 8765): only one usage of each socket address is normally permitted`.
- **Likely Cause**: A previous Uvicorn background process was not terminated, or another local development service is bound to port 8765.
- **Diagnostic Steps**:
  - Windows: Run `netstat -ano | findstr :8765` to identify the owning Process ID (PID).
  - Linux/macOS: Run `lsof -i :8765` or `fuser 8765/tcp`.
- **Solution**:
  - Kill the process:
    - Windows: `taskkill /PID <PID> /F`
    - Linux/macOS: `kill -9 <PID>`
  - Alternatively, launch Serialization-Benchmark on an alternative port (from `code/`):
    ```bash
    python -m uvicorn src.api.server:app --host 127.0.0.1 --port 8766 --reload
    ```

#### Issue: C++ Build Tools Missing During `pip install`
- **Symptoms**: Installation of `msgpack` or `psutil` fails with `error: Microsoft Visual C++ 14.0 or greater is required`.
- **Likely Cause**: Outdated version of `pip` attempting to compile packages from source (sdist) instead of using pre-built binary wheels.
- **Diagnostic Steps**: Run `pip --version` to check your pip release.
- **Solution**:
  1. Upgrade packaging utilities: `python -m pip install --upgrade pip`
  2. Re-run `pip install -e ".[dev]"` (or `pip install -r requirements.txt` on Python 3.14). Pre-compiled binary wheels are available for Python 3.11, 3.12, 3.13, and 3.14.

---

### 2.2 Benchmark Execution Issues

#### Issue: High Variance in Serialization Timings ($T_{ser}$) Across Repetitions
- **Symptoms**: Timing measurements for small workloads show noticeable variation ($\pm 30\%$) across consecutive runs.
- **Likely Causes**:
  1. CPU power management, dynamic frequency scaling (Intel SpeedStep / AMD Cool'n'Quiet), or thermal throttling.
  2. Python garbage collection cycles triggering during an active measurement window.
  3. Background operating system threads contending for CPU execution cores.
- **Diagnostic Steps**:
  - Inspect `psutil.cpu_percent()` logs during the run.
  - Verify whether warm-up iterations were enabled.
- **Solution**:
  1. Ensure at least `1` or `2` warm-up iterations are configured so that memory arenas and CPU instruction caches stabilize.
  2. Increase repetitions to `10` to allow the statistical aggregator to report 95% confidence intervals and trimmed means.
  3. Ensure the host laptop is plugged into AC power with the OS performance profile set to "High Performance".

#### Issue: In-Process Token-Bucket Network Throttling Sleeps Longer than Expected on Windows
- **Symptoms**: Under the `SLOW` profile, measured network transit times are slightly longer than the theoretical minimum.
- **Likely Cause**: On Windows, OS timer and sleep granularity depends on the Windows version, active multimedia timer requests, and power settings, so `time.sleep()` calls can overshoot short sub-millisecond or millisecond intervals.
- **Diagnostic Steps**: Check if `controller.py` overhead tracking records sleep discrepancy.
- **Solution**:
  - Serialization-Benchmark's `PrecisionTimer` and `NetworkController` utilize `time.perf_counter_ns()`, which accesses the highest-resolution monotonic performance counter exposed by Python's timing implementation and the underlying OS/platform (typically sub-microsecond resolution).
  - `SimulationOverhead` tracks exact sleep overhead and subtracts it from pure computation timings.

#### Issue: Benchmark Fails or Aborts with Large 100 MB Payloads
- **Symptoms**: Memory allocation error (`MemoryError`) or system freeze when attempting to benchmark custom workloads exceeding 50 MB.
- **Likely Cause**: Python's `json.dumps()` and `json.loads()` require contiguous memory buffers up to $4\times - 6\times$ the payload size during string conversion and deep tree construction.
- **Solution**:
  - Restrict large payload testing to the canonical Large tier (~5000 KB / 5 MB), which executes comfortably within standard 4 GB RAM boundaries.
  - If 50 MB+ payloads must be tested, run in single-worker mode (`--workers 1`) to prevent multiple large buffers from coexisting across threads.

---

### 2.3 Reporting & Visualization Issues

#### Issue: Matplotlib Crash: `UserWarning: Starting a Matplotlib GUI outside of the main thread`
- **Symptoms**: Calling plot generation endpoints throws GUI-related thread errors or crashes the server.
- **Likely Cause**: Matplotlib defaulting to an interactive desktop backend (e.g., Qt, TkAgg) that requires execution on the main operating system thread.
- **Solution**:
  - Serialization-Benchmark explicitly sets `matplotlib.use("Agg")` at the top of `src/analysis/plots.py`.
  - Never import `matplotlib.pyplot` in custom scripts before configuring the non-interactive `Agg` backend.

#### Issue: ReportLab PDF Compilation Throws `LayoutError: Flowable exceeds available frame height`
- **Symptoms**: `GET /api/reports/pdf` returns an error during rendering of large experimental matrices.
- **Likely Cause**: A generated table contains more rows than can fit on a single page frame without pagination splits.
- **Solution**:
  - Serialization-Benchmark's `PDFReportGenerator` dynamically paginates tables across pages. Ensure ReportLab is updated to version 5.0.0 or higher.
  - As an immediate alternative, use `GET /api/reports/latex/zip` to obtain the full LaTeX manuscript package, which compiles seamlessly via `pdflatex`.

---

## 3. Frequently Asked Questions (FAQ)

### Q1: Why does Serialization-Benchmark simulate the network in-process instead of using Linux `tc` or clumsy?
**Answer**:
OS-level network emulation tools like Linux `tc/netem` require root permissions and are platform-dependent (Linux only). Windows alternatives require unsigned kernel filtering drivers that conflict with modern secure boot.

Serialization-Benchmark's in-process **Token-Bucket Controller** provides three practical advantages:
1. **Cross-Platform User-Space Design**: Runs in unprivileged user space using pure Python standard-library primitives (verified in CI on Ubuntu Linux across Python 3.11–3.14 and locally on Windows 11; macOS is supported in principle via pure Python but not tested in CI).
2. **Zero Privileges**: Runs in unprivileged user space without requiring administrator rights.
3. **Exact Accounting**: Tracks exact injected sleep delays and paces bytes cleanly, allowing pure CPU computation to be isolated from simulated network latency.

### Q2: Why is JSON + Gzip slower than uncompressed JSON on high-speed LAN networks?
**Answer**:
On a 1 Gbps LAN (`FAST` profile), network transmission time is virtually instantaneous ($< 1\text{ ms}$). In this regime, the system is strictly **CPU-Bound** (processing overhead dominates). The wall-clock processing time required to compress data via Gzip DEFLATE ($15 - 50\text{ ms}$ on larger payloads) and decompress it on the receiver vastly exceeds the negligible fraction of a millisecond saved on the network link. Gzip only becomes advantageous when network bandwidth drops below the break-even threshold ($B_{BE}$).

### Q3: When should an engineering team switch to MessagePack over JSON?
**Answer**:
According to Serialization-Benchmark's **3-Zone Decision Framework**:
- **Switch to MessagePack** when:
  1. Payloads contain substantial numeric data (floats, integers, telemetry), where MessagePack avoids expensive ASCII float string formatting.
  2. The workload is in **Zone 3** ($\ge 20\%$ relative gain) or is **Network-Bound** in **Zone 2**.
  3. Schema simplicity is required without the maintenance overhead of Protocol Buffer IDL compilation.
- **Stay with JSON** when:
  1. Payloads are small ($< 10\text{ KB}$) and network bandwidth is high ($> 100\text{ Mbps}$), placing the workload in **Zone 1** ($< 5\%$ gain).
  2. Direct human inspectability and web browser debugging are critical requirements.

### Q4: Why is Gzip compression level 6 used by default?
**Answer**:
Gzip level 6 is the standard default across the software industry (including NGINX, Apache, and the Python standard library). Empirical benchmarks demonstrate that levels 7–9 yield marginal size reductions ($< 2\%$) while doubling CPU compression time, whereas levels 1–3 sacrifice substantial compression ratio. Level 6 represents the optimal Pareto frontier between compute cost and compression density.

### Q5: How does Serialization-Benchmark guarantee that comparisons are fair and unbiased?
**Answer**:
Serialization-Benchmark enforces four experimental controls:
1. **Identical Source Data**: All active serializers process the exact same in-memory Python dictionary or list generated from the same random seed.
2. **Warm-Up Exclusion**: Warm-up iterations are executed to prime CPU branch predictors and memory caches before statistical collection begins (interactive `BenchmarkPipeline` defaults to 1-2 warmups; research scripts use 1 for Exp A, 5 for Exp B and the compression sweep, and 3 for Exp C).
3. **Deserialization Verification**: Interactive `BenchmarkPipeline` runs check deep semantic equality (`validate_data()`); research scripts check decoded `list` type and record count (`len`) in the hot timing loop while full `==` round-trip equality is verified in the test suite.
4. **Isolated Hardware Accounting**: Serialization time is measured strictly across the encode/decode boundary using hardware monotonic timers, preventing network simulation code from corrupting compute timings.

---

## 4. Cross-References

- [System Architecture](System_Architecture.md)
- [Setup & Installation](Setup.md)
- [User Guide](Guide.md)
- [Metrics Glossary](Metrics_Glossary.md)
- [Troubleshooting Performance](Troubleshooting_Performance.md)
