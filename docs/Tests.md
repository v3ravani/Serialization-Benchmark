# Serialization-Benchmark: Testing Strategy & Test Suite Specification

## 1. Overview & Verification Summary

Serialization-Benchmark features a multi-layered test suite comprising **564 automated tests** across **14 test modules** inside `code/tests/`. The suite validates serialization correctness, synthetic payload generation, network simulation precision, timing accuracy, hardware resource accounting, analytical decision boundaries, automated reporting, REST API endpoints, dashboard/calculator behavior, paper reproducibility checks, visuals schema compatibility, and end-to-end integration workflows.

### 1.1 Verified Test Execution Status
All 564 tests have been executed and verified from `code/` (`Python 3.14.6` on Windows 64-bit):

```text
564 passed
```

| Test Module | Test Count | Category | Primary Focus | Status |
| :--- | :---: | :--- | :--- | :---: |
| `tests/test_serialization.py` | 45 | Unit | Serializer contracts, Zstd stdlib/fallback, binary packing, round-trip fidelity | **PASS** |
| `tests/test_data.py` | 98 | Unit | Workload catalog, synthetic generator types, entropy scaling, strict int/float validation | **PASS** |
| `tests/test_network.py` | 71 | Unit / Component | Token-bucket pacer, single-send pacing, latency injection, overhead isolation | **PASS** |
| `tests/test_pipeline.py` | 129 | Integration | Cartesian matrix execution, YAML workload resolution, HTTP `t_net_ms` isolation, crash safety | **PASS** |
| `tests/test_decision_model.py` | 95 | Unit / Analytical | 3-Zone framework, regime boundaries & speedup copy, break-even math, strict JSON sanitization | **PASS** |
| `tests/test_tables.py` | 3 | Integration | Automated generation of Tables 1-7 in CSV and Markdown | **PASS** |
| `tests/test_plots.py` | 4 | Integration | Automated generation of Charts 1-10 in PNG format | **PASS** |
| `tests/test_history.py` | 2 | Unit | Thread-safe atomic history persistence and retrieval | **PASS** |
| `tests/test_dashboard_api.py` | 34 | API / Integration | FastAPI endpoints, upload/GZIP caps, 6-format `/data` harness, JS chart/winner/XSS checks, `/docs` parity | **PASS** |
| `tests/test_new_features.py` | 15 | Integration | Memory profiler, battery energy model, custom workload upload | **PASS** |
| `tests/test_research_api.py` | 8 | API / Integration | Research 5-record batch API and saved results retrieval | **PASS** |
| `tests/test_integration.py` | 29 | End-to-End | Live HTTP server/client roundtrips, `TransferResult` -> `MetricRecord`, `ResourceMonitor`, and `test_full_single_run_pipeline` | **PASS** |
| `tests/test_paper_reproducibility.py` | 29 | Reproducibility | Validates sweep protocol, Exp A/B/C/Sweep accounting & reconciliation, B_BE math, and authoritative CSVs | **PASS** |
| `tests/test_visuals_schema.py` | 2 | Reproducibility / Smoke | Verifies `table_05`/`table_07` schemas and `generate_graphs` 11-figure PNG rendering | **PASS** |
| **Total** | **564** | | **564 passed, 0 skipped, 0 failed** | **PASS** |

---

## 2. Test Execution Commands

### 2.1 Run the Full Test Suite
```bash
# Standard test execution
python -m pytest

# Verbose execution with individual test names
python -m pytest -v

# Run with concise summary
python -m pytest -q
```

### 2.2 Run Specific Test Suites
```bash
# Serialization unit tests
python -m pytest tests/test_serialization.py -v

# Network controller tests
python -m pytest tests/test_network.py -v

# Decision framework and break-even math tests
python -m pytest tests/test_decision_model.py -v

# API endpoint and dashboard tests
python -m pytest tests/test_dashboard_api.py -v

# Memory profiler, energy model, and upload tests
python -m pytest tests/test_new_features.py -v

# Full end-to-end integration tests
python -m pytest tests/test_integration.py -v
```

---

## 3. Test Fixtures & Shared Setup (`tests/conftest.py`)

The test suite relies on standard Pytest fixtures defined in `tests/conftest.py`:

| Fixture Name | Scope | Description |
| :--- | :--- | :--- |
| `sample_data` | `session` | Small representative nested dictionary (`id`, `name`, `values`, `nested`, `count`). |
| `large_data` | `session` | ~50 KB flat dictionary generated via `generate_flat_data(target_size_kb=50.0, redundancy="medium", seed=1)`. |
| `json_ser` | `session` | `JSONSerializer` instance. |
| `gzip_ser` | `session` | `GzipJSONSerializer` instance. |
| `msgpack_ser` | `session` | `MessagePackSerializer` instance. |
| `any_serializer` | `session` | Parametrized fixture yielding `JSONSerializer`, `GzipJSONSerializer`, and `MessagePackSerializer`. |
| `live_server` | `session` | Starts a real `BenchmarkServer` on a free ephemeral localhost port and tears it down after the session. |
| `live_base_url` | `session` | Base HTTP URL for the running `live_server`. |
| `live_client` | `function` | `BenchmarkClient` pointed at `live_base_url` with a 15 s timeout. |

---

## 4. Detailed Module-by-Module Test Breakdown

### 4.1 Serialization Correctness (`tests/test_serialization.py`: 45 Tests)
- **Objective**: Verify that `JSONSerializer`, `GzipJSONSerializer`, `MessagePackSerializer`, and registered optional variants satisfy the `BaseSerializer` interface and preserve lossless round-trip data fidelity.
- **Key Checks**:
  - `TestRoundtripFlat::test_json_flat` & `TestRoundtripNested::test_msgpack_nested`: Validate round-trip fidelity across flat and nested structures.
  - `test_gzip_compression_ratio`: Asserts that Gzip compresses redundant payloads significantly relative to uncompressed JSON.
  - `test_gzip_invalid_compresslevel_low` & `test_gzip_invalid_compresslevel_high`: Assert that initializing `GzipJSONSerializer` with `compresslevel < 1` or `> 9` raises a `ValueError`.
  - `test_registry_get_json`, `test_registry_get_gzip`, `test_registry_get_msgpack`, & `test_registry_unknown_key_raises`: Verify `SerializerRegistry` lookup and error handling.
  - `test_zstd_stdlib_roundtrip` & `test_zstd_package_fallback_dispatch`: Verify Zstd compression via Python 3.14 stdlib `compression.zstd` and `<3.14` `zstandard` fallback.
  - `test_json_empty_payload_raises` & `test_gzip_empty_payload_raises`: Assert that empty payloads raise `ValueError`.

### 4.2 Workload & Payload Generation (`tests/test_data.py`: 98 Tests)
- **Objective**: Verify that synthetic data generation is deterministic, conforms to target sizes, and scales entropy correctly.
- **Key Checks**:
  - `TestGenerateFlatData::test_target_size_small` & `TestGenerateNestedData::test_nested_children_present`: Verify generated flat and nested structures and size scaling.
  - `TestGenerateTextHeavyData::test_high_redundancy_produces_more_records_than_low`: Verifies entropy/redundancy scaling in text-heavy datasets.
  - `TestGenerateFlatData::test_seed_reproducibility`: Asserts that two calls with the same seed produce identical objects.
  - `TestWorkloadCatalog::test_workloads_list_non_empty` & `test_list_workload_names_sorted`: Assert that all workloads in `WORKLOADS` are valid and sorted.

### 4.3 Network Simulation (`tests/test_network.py`: 71 Tests)
- **Objective**: Verify that the application-layer `NetworkController` enforces bandwidth caps and latency injection accurately.
- **Key Checks**:
  - `TestNetworkProfile::test_theoretical_transfer_time_formula`: Verifies one-way propagation latency plus wire transmission time.
  - `TestLatencyInjection::test_slow_latency_is_measurable`: Tests injected `SLOW` latency and verifies measurable elapsed sleep.
  - `TestSimulationOverhead::test_total_overhead_is_sum`: Asserts that `SimulationOverhead.total_overhead_sec` sums injected latency and throttle sleep.
  - `TestContextManager::test_profile_active_inside_block` & `test_simulate_send_inside_context`: Assert that `with controller.active(profile):` activates and restores unthrottled conditions.

### 4.4 Benchmark Pipeline & Concurrency (`tests/test_pipeline.py`: 129 Tests)
- **Objective**: Verify matrix generation, warm-up runs, monotonic timing, multi-threading, and write-once result persistence.
- **Key Checks**:
  - `TestExperimentMatrix::test_matrix_cell_count` & `test_total_runs_formula`: Assert Cartesian matrix cell counts and total run calculations.
  - `TestBenchmarkRunner::test_warmup_not_in_results`: Asserts that warm-up runs are executed but never written to measured results.
  - `TestBenchmarkRunner::test_concurrent_execution_multi_workers`: Runs benchmarks with parallel worker threads and validates concurrent collection.
  - `TestResultWriter::test_write_csv_creates_file` & `test_immutability_raises_on_overwrite_csv`: Verify CSV creation and write-once immutability protection.
  - `test_now_ns_increases`: Asserts that `PrecisionTimer.now_ns()` advances across a 1 ms sleep (`t2 > t1`).
  - `test_elapsed_ns_positive`: Asserts that `elapsed_ns` is positive (`elapsed_ns > 0`) after a 1 ms sleep.
  - `test_elapsed_ms_unit`: Asserts that `elapsed_ms` is at least `5.0` ms for a 10 ms sleep.

### 4.5 Analytical Decision Framework (`tests/test_decision_model.py`: 95 Tests)
- **Objective**: Verify the 3-Zone classification, regime bounds, and break-even mathematics.
- **Key Checks**:
  - `TestClassifyZone::test_below_no_switch_threshold`, `test_in_evaluate_zone`, & `test_above_switch_threshold`: Assert 3-Zone thresholds ($<5\%$, $5\text{--}20\%$, $\ge 20\%$).
  - `TestClassifyRegime::test_network_bound_when_net_dominates` & `test_cpu_bound_when_cpu_dominates`: Assert `Regime.NETWORK_BOUND` and `Regime.CPU_BOUND` boundary conditions.
  - `TestBreakEvenJsonVsMp::test_bandwidth_mbps_approx`, `TestBreakEvenEdgeCases::test_mandatory_larger_but_faster_1_6_mbps_example`, & `test_to_dict_sanitizes_all_non_finite_fields_strict_json`: Validate Case A/Case B break-even math and strict JSON serialization safety.

### 4.6 Reporting & Publication Engines (`tests/test_tables.py`, `test_plots.py`: 7 Tests)
- **Objective**: Verify that tables and plots are automatically generated without headless display errors.
- **Key Checks**:
  - `test_generate_all_tables`: Asserts that Tables 1 through 7 are created in `results/tables/` as valid CSV and GitHub-flavored Markdown.
  - `test_generate_all_plots`: Asserts that Charts 1 through 10 are generated in `plots/` as readable PNG files with valid headers.

### 4.7 History Persistence (`tests/test_history.py`: 2 Tests)
- **Objective**: Verify persistence and API retrieval of benchmark history.
- **Key Checks**:
  - `test_save_and_list_history_entries`: Asserts that saved suite entries appear in `list_history()` with expected metadata.
  - `test_history_api_endpoints`: Verifies `GET /api/history`, `POST /api/history`, and `DELETE /api/history/{entry_id}` round-trips (no separate concurrency-stress test currently exists in `test_history.py`).

### 4.8 Dashboard & REST API (`tests/test_dashboard_api.py`: 34 Tests)
- **Objective**: Verify that FastAPI HTTP endpoints handle requests, validate `/data` across all registered formats and error paths, serve accurate dashboard HTML/JS/API docs without placeholders or RTT/one-way mismatches, and run behavioral frontend JavaScript checks cleanly.
- **Key Checks**:
  - `test_get_options` & `test_data_endpoint_supports_all_registered_formats_and_errors`: Asserts `/api/options`, `/health`, and `POST /data` across all registered serializers plus 400/422 error paths.
  - `test_research_paper_pdf_endpoint`: Asserts `GET /api/reports/research-paper` streams valid PDF bytes inline or as attachment.
  - `test_dashboard_no_placeholders_and_consistent_labels`: Asserts real authors, real paper links, one-way latency profile labels, and consistent stage-processing labels.
  - `test_api_decision_calculate_formats_breakeven_and_boundaries` & `test_one_way_latency_conversion_across_decision_endpoints`: Tests JSON/GZIP/MessagePack calculations, break-even math, clamping/422 bounds, and RTT/2 propagation conversion across calculator, surface, and radar endpoints.
  - `test_docs_html_covers_all_api_routes_and_validates_syntax`: Parses `ENDPOINTS` in `docs.html` and verifies parity with all FastAPI `/health`, `/data`, and `/api/*` operations.
  - `test_frontend_script_behavior_calculator_errors_and_out_of_order`: Validates `script.js` syntax via `node --check` and executes real calculator, out-of-order async fetch suppression, network fallback, and zero-warmup handling in Node.js.

### 4.9 Advanced Features (`tests/test_new_features.py`: 15 Tests)
- **Objective**: Verify memory profiling via `tracemalloc`, physical battery modeling, and custom dataset uploads.
- **Key Checks**:
  - `test_profile_format_memory_json` & `test_compare_formats_memory`: Assert that heap peak allocations and RSS deltas are measured per format.
  - `test_energy_calculation_model` & `test_api_energy_calculate_endpoint`: Assert that electrical energy (Joules) and battery depletion (%) scale appropriately with payload size and radio wattage.
  - `test_custom_workload_registration_and_retrieval` & `test_api_custom_workload_upload_and_list`: Upload a custom JSON dataset via `POST /api/workloads/upload` and assert it appears in the custom workload catalog.

### 4.10 Full Integration Workflows (`tests/test_integration.py`: 29 Tests)
- **Objective**: Validate live HTTP `BenchmarkServer` / `BenchmarkClient` roundtrips, `TransferResult` to `MetricRecord` conversion, `ResourceMonitor` tracking, and `test_full_single_run_pipeline` (`generate -> serialize -> transmit -> validate -> collect`). *(Table/plot generation is verified in `test_tables.py`/`test_plots.py`, and PDF/LaTeX exports in `test_dashboard_api.py` and `test_new_features.py`.)*

### 4.11 Research Batch API (`tests/test_research_api.py`: 8 Tests)
- **Objective**: Verify 5-record research batch execution, input validation, path-traversal rejection, `compression_ratio` consistency, and saved result retrieval.
- **Key Checks**:
  - `test_research_batch_success_json`, `test_research_batch_success_gzip`, `test_research_batch_success_messagepack`: Verify `/api/research/benchmark-batch` across core formats.
  - `test_research_batch_invalid_record_count` & `test_research_batch_invalid_format`: Assert `400` responses for non-5-record payloads and unsupported formats.
  - `test_research_results_get_endpoints` & `test_research_batch_rejects_traversal_result_id`: Verify isolated save/list/get roundtrips and `400` rejection on traversal identifiers.

### 4.12 Paper Reproducibility & Statistical Accounting (`tests/test_paper_reproducibility.py`: 29 Tests)
- **Objective**: Verify the compression-level sweep protocol, Experiment A/B/C execution accounting, break-even bandwidth math, and invariants in the authoritative `research-paper/` CSVs.
- **Key Checks**:
  - `TestPaperReproducibility::test_exp_a_payload_and_winners`, `test_exp_b_50rep_breakeven_recomputed_matches_table5`, `test_t6_and_t7_payload_invariants`, `test_compression_sweep_50rep_counts_and_t6`, `test_exp_c_loops_and_tier500_orjson`, & `test_decision_matrix_and_overlap_sensitivity`: Recompute and assert paper invariants directly against `exp_a_100_datasets_cell_means.csv`, `exp_b_all_tiers_50reps.csv`, `exp_b_compression_level_sweep.csv`, `exp_c_resource_profiling.csv`, and `table_05`/`table_07`.

### 4.13 Visuals Schema & Plotting Smoke Tests (`tests/test_visuals_schema.py`: 2 Tests)
- **Objective**: Verify `generate_research_visuals.py` remains schema-compatible with `table_05_breakeven_analysis.csv` (`pair_id`) and `table_07_decision_matrix_scaling.csv` (`Preferred_Format_or_Tie_Set`) and renders all 11 charts (`fig_05`–`fig_15`) without error.

---

## 5. Performance-Testing Protocol & Fairness Guarantees

To guarantee that all active serialization formats are evaluated fairly:
1. **Identical In-Memory Object**: The exact same in-memory Python dictionary or list is passed to each serializer.
2. **Warm-Up Execution**: Warmup iterations are executed and excluded from measured statistics so Python VM memory pools and CPU instruction caches stabilize:
   - **Experiment A (100-dataset matrix)**: 1 warmup per `(dataset, format)` combination.
   - **Experiment B (workload scaling)**: 5 warmups per `(tier, format)` combination.
   - **Compression-level sweep**: 5 warmups per `(tier, codec, level)` configuration (105 warmups total).
   - **Experiment C (resource profiling)**: 3 warmups per `(tier, format)` profile (54 warmups total).
   - Interactive `BenchmarkRunner` runs (`src/benchmark/runner.py`) use a configurable warmup count.
3. **Hardware Monotonicity**: Timings are collected using `time.perf_counter_ns` across the exact serialization boundary.
4. **Isolated Garbage Collection**: For dedicated memory profiling (`src/metrics/memory_profile.py` and Experiment C `tracemalloc` passes), explicit garbage collection (`gc.collect()`) is forced before and after each format measurement.
5. **Deserialization Validation**: In the research benchmark runners (`measure_format_once()` in `code/scripts/run_full_experiments.py` and `run_compression_sweep()` in `code/scripts/run_phase1b_sweep.py`), each measured repetition verifies successful decoding plus decoded container type (`list`) and record count (`len(decoded) == len(data)`), rather than performing a deep `validate_data()` traversal in the hot timing loop. Full value-level round-trip equivalence (`==`) across all formats is verified by the automated test suite (`tests/test_serialization.py`, `tests/test_pipeline.py`).

---

## 6. How to Add New Tests

1. Create a new test file in `tests/` prefixed with `test_` (e.g., `tests/test_custom_serializer.py`).
2. Use existing fixtures from `tests/conftest.py` (`sample_data`, `large_data`, `any_serializer`, `live_client`) or pytest's built-in `tmp_path`.
3. Follow the standard Pytest function naming convention (`def test_<feature>_<expected_behavior>()`).
4. Execute the specific test file:
   ```bash
   python -m pytest tests/test_custom_serializer.py -v
   ```

---

## 7. Cross-References

- [System Architecture](System_Architecture.md)
- [Requirements Specification](Requirements.md)
- [Benchmark Methodology](Benchmark_Methodology.md)
- [API Reference](API_Reference.md)
