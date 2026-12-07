"""
Reproducibility checks validating authoritative experimental CSVs, paper tables,
compression sweep configuration, and Experiment A execution accounting.
"""

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pandas as pd
import pytest

import scripts.run_phase1b_sweep as sweep_mod
from scripts.run_full_experiments import (
    build_execution_summary,
    run_exp_a_dataset_format,
    run_exp_c_profile,
)
from scripts.run_phase1b_sweep import (
    SWEEP_CODEC_LEVELS,
    SWEEP_REPS,
    SWEEP_TIERS_SPEC,
    SWEEP_WARMUPS,
    run_compression_sweep,
)

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
OUT_EXP = REPO_ROOT / "research-paper" / "research_experiment_outputs" / "experimental_results"
OUT_STATS = REPO_ROOT / "research-paper" / "research_experiment_outputs" / "statistical_reports"
PAPER_TABLES = REPO_ROOT / "research-paper" / "research_paper" / "tables"


class TestExperimentAccountingAndSweepConfig:
    def test_sweep_protocol_constants(self):
        assert len(SWEEP_TIERS_SPEC) == 3
        assert [t[0] for t in SWEEP_TIERS_SPEC] == ["T1_5rec", "T4_125rec", "T6_500rec"]
        assert len(SWEEP_CODEC_LEVELS) == 7
        assert SWEEP_REPS == 50
        assert SWEEP_WARMUPS == 5
        assert len(SWEEP_TIERS_SPEC) * len(SWEEP_CODEC_LEVELS) * SWEEP_REPS == 1050
        assert len(SWEEP_TIERS_SPEC) * len(SWEEP_CODEC_LEVELS) * SWEEP_WARMUPS == 105

    def test_execution_summary_distinguishes_planned_completed_failed_and_modelled(self):
        summary = build_execution_summary(
            elapsed_total=10.5,
            datasets_processed=100,
            exp_a_planned_phys=3000,
            exp_a_completed_phys=2995,
            exp_a_failed_phys=5,
            exp_a_excluded_warmups=600,
            exp_a_raw_csv_rows=11980,
            exp_a_cell_summaries=2400,
            exp_a_http_planned=600,
            exp_a_http_passed=599,
            exp_a_http_failed=1,
            exp_b_planned_phys=2100,
            exp_b_completed_phys=2098,
            exp_b_failed_phys=2,
            exp_b_excluded_warmups=210,
            exp_b_modelled_evals=8392,
            exp_b_raw_csv_rows=2098,
            exp_b_planned_cells=168,
            exp_b_scaling_cells=168,
            exp_b_sweep_planned_runs=1050,
            exp_b_sweep_completed_runs=1049,
            exp_b_sweep_failed_runs=1,
            exp_b_sweep_excluded_warmups=105,
            exp_b_sweep_planned_cells=21,
            exp_b_sweep_cells=21,
            exp_b_sweep_csv_rows=21,
            exp_c_planned_profiles=18,
            exp_c_completed_profiles=17,
            exp_c_failed_profiles=1,
            exp_c_planned_loops=1680,
            exp_c_completed_loops=1650,
            exp_c_failed_loops=30,
            exp_c_excluded_warmups=54,
            exp_c_rows=[{"cpu_loops": 200}] * 6 + [{"cpu_loops": 50}] * 6 + [{"cpu_loops": 30}] * 5,
            errors=["synthetic failure"],
        )
        assert summary["status"] == "partial_with_errors"
        assert summary["exp_a_planned_physical_runs"] == 3000
        assert summary["exp_a_completed_physical_runs"] == 2995
        assert summary["exp_a_failed_physical_runs"] == 5
        assert summary["exp_a_modelled_network_evaluations"] == 11980
        assert summary["exp_b_completed_physical_runs"] == 2098
        assert summary["exp_b_failed_physical_runs"] == 2
        assert summary["exp_b_excluded_warmups"] == 210
        assert summary["exp_b_sweep_completed_runs"] == 1049
        assert summary["exp_b_sweep_failed_runs"] == 1
        assert summary["exp_b_sweep_excluded_warmups"] == 105
        assert summary["exp_c_completed_profiles"] == 17
        assert summary["exp_c_failed_profiles"] == 1
        assert summary["exp_c_measured_roundtrip_loops"] == 1650
        assert summary["exp_c_failed_roundtrip_loops"] == 30
        assert summary["exp_c_excluded_warmups"] == 54
        assert set(summary["experiments"].keys()) == {"exp_a", "exp_b", "compression_sweep", "exp_c"}

    @pytest.mark.parametrize(
        "failure_kwargs",
        [
            {"exp_b_failed_phys": 1},
            {"exp_b_sweep_failed_runs": 1},
            {"exp_c_failed_profiles": 1},
            {"exp_c_failed_loops": 5},
        ],
    )
    def test_execution_summary_reflects_non_exp_a_failures(self, failure_kwargs):
        base = {
            "elapsed_total": 1.0,
            "datasets_processed": 100,
            "exp_a_planned_phys": 3000,
            "exp_a_completed_phys": 3000,
            "exp_a_failed_phys": 0,
            "exp_a_excluded_warmups": 600,
            "exp_a_raw_csv_rows": 12000,
            "exp_a_cell_summaries": 2400,
            "exp_a_http_planned": 600,
            "exp_a_http_passed": 600,
            "exp_a_http_failed": 0,
        }
        base.update(failure_kwargs)
        summary = build_execution_summary(**base)
        assert summary["status"] == "partial_with_errors"

    def test_run_compression_sweep_executes_50_reps_and_5_warmups_per_config(self, tmp_path, monkeypatch):
        batches_dir = tmp_path / "batches"
        batches_dir.mkdir()
        for i in range(1, 101):
            payload = {"batch_id": f"batch_{i:03d}", "records": [{"id": i * 5 + j} for j in range(5)]}
            (batches_dir / f"batch_{i:03d}.json").write_text(json.dumps(payload), encoding="utf-8")

        out_dir = tmp_path / "out"
        out_dir.mkdir()

        gzip_calls: list[tuple[int, int]] = []
        zstd_calls: list[tuple[int, int]] = []
        real_gzip_compress = sweep_mod.gzip.compress
        real_zstd_compress = sweep_mod.zstd_compress

        def spy_gzip(data, compresslevel=9, mtime=None):
            if mtime is None:
                gzip_calls.append((len(data), compresslevel))
                return real_gzip_compress(data, compresslevel=compresslevel)
            return real_gzip_compress(data, compresslevel=compresslevel, mtime=mtime)

        def spy_zstd(data, level=3):
            zstd_calls.append((len(data), level))
            return real_zstd_compress(data, level=level)

        monkeypatch.setattr(sweep_mod.gzip, "compress", spy_gzip)
        monkeypatch.setattr(sweep_mod, "zstd_compress", spy_zstd)

        stats: dict = {}
        sweep_rows, gzip_rows = run_compression_sweep(
            out_dir=out_dir,
            batches_dir=batches_dir,
            stats_out=stats,
        )

        # 3 tiers x 7 codec-level configs = 21 configs (12 gzip, 9 zstd)
        assert len(sweep_rows) == 21
        assert len(gzip_rows) == 12
        assert stats["planned_cells"] == 21
        assert stats["completed_cells"] == 21
        assert stats["planned_physical_runs"] == 1050
        assert stats["completed_physical_runs"] == 1050
        assert stats["failed_physical_runs"] == 0
        assert stats["planned_warmups"] == 105
        assert stats["excluded_warmups"] == 105

        # Each of the 21 configs executes exactly 5 warmups + 50 measured reps = 55 calls
        assert len(gzip_calls) == 12 * (5 + 50)
        assert len(zstd_calls) == 9 * (5 + 50)
        assert len(gzip_calls) + len(zstd_calls) == 1050 + 105

        # Every (tier_raw_bytes, level) combination has exactly 55 calls
        for lvl in (1, 3, 6, 9):
            lvl_calls = [c for c in gzip_calls if c[1] == lvl]
            assert len(lvl_calls) == 3 * 55
            assert len({c[0] for c in lvl_calls}) == 3
        for lvl in (1, 3, 9):
            lvl_calls = [c for c in zstd_calls if c[1] == lvl]
            assert len(lvl_calls) == 3 * 55
            assert len({c[0] for c in lvl_calls}) == 3

    def test_exp_c_partial_loop_accounting_on_mid_loop_exception(self):
        class FailingAfterNLoopsSerializer:
            def __init__(self, fail_on_measured_loop: int) -> None:
                self.calls = 0
                self.fail_on_call = 3 + 1 + fail_on_measured_loop  # 3 warmups + 1 tracemalloc + N measured

            def serialize(self, data):
                self.calls += 1
                if self.calls == self.fail_on_call:
                    raise RuntimeError("mid-loop failure")
                return b"ok"

            def deserialize(self, payload):
                return [{"id": 1}]

        class DummyProc:
            def cpu_times(self):
                return SimpleNamespace(user=0.01, system=0.0)

            def memory_info(self):
                return SimpleNamespace(rss=1024 * 1024)

        res = run_exp_c_profile(
            tier_label="Small (5 records)",
            tier_data=[{"id": 1}],
            cpu_loops=20,
            fmt="json",
            ser=FailingAfterNLoopsSerializer(fail_on_measured_loop=8),
            proc=DummyProc(),
            warmups=3,
        )
        assert res["profile_completed"] is False
        assert res["row"] is None
        assert res["excluded_warmups"] == 3
        assert res["completed_loops"] == 7
        assert res["failed_loops"] == 13
        assert res["completed_loops"] + res["failed_loops"] == 20
        assert res["error"] is not None

    @pytest.mark.parametrize(
        ("fail_count", "expected_full", "expected_partial", "expected_zero", "expected_csv_rows"),
        [
            (0, 21, 0, 0, 21),
            (1, 20, 1, 0, 21),
            (10, 20, 1, 0, 21),
            (50, 20, 0, 1, 20),
        ],
    )
    def test_compression_sweep_cell_classification_cases(
        self,
        tmp_path,
        monkeypatch,
        fail_count,
        expected_full,
        expected_partial,
        expected_zero,
        expected_csv_rows,
    ):
        batches_dir = tmp_path / "batches"
        batches_dir.mkdir()
        for i in range(1, 101):
            payload = {"batch_id": f"batch_{i:03d}", "records": [{"id": i * 5 + j} for j in range(5)]}
            (batches_dir / f"batch_{i:03d}.json").write_text(json.dumps(payload), encoding="utf-8")

        out_dir = tmp_path / "out"
        out_dir.mkdir()

        t1_raw_len = len(json.dumps([{"id": 5 + j} for j in range(5)], separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
        real_gzip_compress = sweep_mod.gzip.compress
        t1_l1_calls = 0

        def failing_gzip(data, compresslevel=9, mtime=None):
            nonlocal t1_l1_calls
            if mtime is None and compresslevel == 1 and len(data) == t1_raw_len:
                t1_l1_calls += 1
                # First 5 calls are warmups; inject failures in measured reps
                if 5 < t1_l1_calls <= 5 + fail_count:
                    raise RuntimeError("injected compression failure")
                return real_gzip_compress(data, compresslevel=compresslevel)
            if mtime is None:
                return real_gzip_compress(data, compresslevel=compresslevel)
            return real_gzip_compress(data, compresslevel=compresslevel, mtime=mtime)

        monkeypatch.setattr(sweep_mod.gzip, "compress", failing_gzip)

        stats: dict = {}
        sweep_rows, _gzip_rows = run_compression_sweep(
            out_dir=out_dir,
            batches_dir=batches_dir,
            stats_out=stats,
        )

        assert stats["planned_cells"] == 21
        assert stats["completed_cells"] == expected_full
        assert stats["partial_cells"] == expected_partial
        assert stats["zero_rep_cells"] == expected_zero
        assert stats["completed_cells"] + stats["partial_cells"] + stats["zero_rep_cells"] == 21
        assert stats["planned_physical_runs"] == 1050
        assert stats["completed_physical_runs"] == 1050 - fail_count
        assert stats["failed_physical_runs"] == fail_count
        assert len(sweep_rows) == expected_csv_rows

        t1_l1 = next(c for c in stats["cell_details"] if c["tier"] == "T1_5rec" and c["codec"] == "gzip" and c["level"] == 1)
        assert t1_l1["completed_reps"] == 50 - fail_count
        assert t1_l1["failed_reps"] == fail_count

    def test_execution_summary_reconciliation_scenarios(self):
        complete_kwargs = {
            "elapsed_total": 12.0,
            "datasets_processed": 100,
            "exp_a_planned_phys": 3000,
            "exp_a_completed_phys": 3000,
            "exp_a_failed_phys": 0,
            "exp_a_excluded_warmups": 600,
            "exp_a_raw_csv_rows": 12000,
            "exp_a_cell_summaries": 2400,
            "exp_a_http_planned": 600,
            "exp_a_http_passed": 600,
            "exp_a_http_failed": 0,
            "exp_b_planned_phys": 2100,
            "exp_b_completed_phys": 2100,
            "exp_b_failed_phys": 0,
            "exp_b_excluded_warmups": 210,
            "exp_b_modelled_evals": 8400,
            "exp_b_raw_csv_rows": 2100,
            "exp_b_planned_cells": 168,
            "exp_b_scaling_cells": 168,
            "exp_b_partial_cells": 0,
            "exp_b_zero_rep_cells": 0,
            "exp_b_sweep_planned_runs": 1050,
            "exp_b_sweep_completed_runs": 1050,
            "exp_b_sweep_failed_runs": 0,
            "exp_b_sweep_excluded_warmups": 105,
            "exp_b_sweep_planned_cells": 21,
            "exp_b_sweep_cells": 21,
            "exp_b_sweep_partial_cells": 0,
            "exp_b_sweep_zero_rep_cells": 0,
            "exp_b_sweep_csv_rows": 21,
            "exp_c_planned_profiles": 18,
            "exp_c_completed_profiles": 18,
            "exp_c_failed_profiles": 0,
            "exp_c_planned_loops": 1680,
            "exp_c_completed_loops": 1680,
            "exp_c_failed_loops": 0,
            "exp_c_excluded_warmups": 54,
            "exp_c_rows": [{"cpu_loops": 200}] * 6 + [{"cpu_loops": 50}] * 6 + [{"cpu_loops": 30}] * 6,
            "errors": [],
        }

        # 1. Fully reconciled successful execution
        ok_summary = build_execution_summary(**complete_kwargs)
        assert ok_summary["status"] == "complete"
        assert ok_summary["reconciliation"]["all_reconciled"] is True

        # 2. Recorded failure
        fail_summary = build_execution_summary(**{**complete_kwargs, "exp_a_completed_phys": 2999, "exp_a_failed_phys": 1, "errors": ["err"]})
        assert fail_summary["status"] == "partial_with_errors"
        assert fail_summary["reconciliation"]["all_reconciled"] is True

        # 3. Unaccounted work with zero failure counters
        missing_summary = build_execution_summary(**{**complete_kwargs, "exp_b_completed_phys": 2050, "exp_b_failed_phys": 0})
        assert missing_summary["status"] == "partial_with_errors"
        assert missing_summary["reconciliation"]["exp_b_runs_reconciled"] is False
        assert missing_summary["reconciliation"]["all_reconciled"] is False

        # 4. Partial cells in Exp B or sweep
        partial_b = build_execution_summary(**{**complete_kwargs, "exp_b_scaling_cells": 164, "exp_b_partial_cells": 4})
        assert partial_b["status"] == "partial_with_errors"
        partial_sw = build_execution_summary(**{**complete_kwargs, "exp_b_sweep_cells": 20, "exp_b_sweep_partial_cells": 1})
        assert partial_sw["status"] == "partial_with_errors"

        # 5. HTTP checks that do not reconcile
        http_mismatch = build_execution_summary(**{**complete_kwargs, "exp_a_http_passed": 590, "exp_a_http_failed": 0})
        assert http_mismatch["status"] == "partial_with_errors"
        assert http_mismatch["reconciliation"]["exp_a_http_reconciled"] is False

    @pytest.mark.parametrize(
        (
            "fail_count",
            "expected_status",
            "expected_full",
            "expected_partial",
            "expected_zero",
            "expected_cell_rows",
            "expected_raw_rows",
        ),
        [
            (0, "complete", 4, 0, 0, 4, 20),
            (1, "partial", 0, 4, 0, 4, 16),
            (3, "partial", 0, 4, 0, 4, 8),
            (5, "zero_success", 0, 0, 4, 0, 0),
        ],
    )
    def test_exp_a_cell_classification_and_network_expansion(
        self,
        fail_count,
        expected_status,
        expected_full,
        expected_partial,
        expected_zero,
        expected_cell_rows,
        expected_raw_rows,
    ):
        class FlakySerializer:
            def __init__(self, fail_first_n_measured: int) -> None:
                self.ser_calls = 0
                self.fail_first_n_measured = fail_first_n_measured

            def serialize(self, data):
                self.ser_calls += 1
                # Call 1 is warmup; calls 2..(1 + fail_first_n_measured) fail
                if 1 < self.ser_calls <= 1 + self.fail_first_n_measured:
                    raise RuntimeError("injected Exp A failure")
                return b'[{"id":1}]'

            def deserialize(self, payload):
                return [{"id": 1}]

        records = [{"id": 1}]
        raw_bytes = len(json.dumps(records, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
        res = run_exp_a_dataset_format(
            ds_id="batch_001",
            records=records,
            raw_json_bytes=raw_bytes,
            fmt="json",
            ser=FlakySerializer(fail_count),
            repetitions=5,
            warmups=1,
        )

        assert res["excluded_warmups"] == 1
        assert res["completed_phys"] == 5 - fail_count
        assert res["failed_phys"] == fail_count
        assert res["completed_phys"] + res["failed_phys"] == 5
        assert res["cell_status"] == expected_status
        assert res["full_cells"] == expected_full
        assert res["partial_cells"] == expected_partial
        assert res["zero_success_cells"] == expected_zero
        assert res["full_cells"] + res["partial_cells"] + res["zero_success_cells"] == 4
        assert len(res["cell_rows"]) == expected_cell_rows
        assert len(res["raw_rows"]) == expected_raw_rows
        for row in res["cell_rows"]:
            assert row["planned_reps"] == 5
            assert row["successful_reps"] == 5 - fail_count
            assert row["cell_status"] == expected_status

    def test_exp_a_partial_and_zero_success_cells_reconciliation_in_summary(self):
        base = {
            "elapsed_total": 12.0,
            "datasets_processed": 100,
            "exp_a_planned_phys": 3000,
            "exp_a_completed_phys": 3000,
            "exp_a_failed_phys": 0,
            "exp_a_excluded_warmups": 600,
            "exp_a_raw_csv_rows": 12000,
            "exp_a_cell_summaries": 2400,
            "exp_a_planned_cells": 2400,
            "exp_a_completed_cells": 2400,
            "exp_a_partial_cells": 0,
            "exp_a_zero_success_cells": 0,
            "exp_a_http_planned": 600,
            "exp_a_http_passed": 600,
            "exp_a_http_failed": 0,
            "exp_b_planned_phys": 2100,
            "exp_b_completed_phys": 2100,
            "exp_b_failed_phys": 0,
            "exp_b_excluded_warmups": 210,
            "exp_b_modelled_evals": 8400,
            "exp_b_raw_csv_rows": 2100,
            "exp_b_planned_cells": 168,
            "exp_b_scaling_cells": 168,
            "exp_b_partial_cells": 0,
            "exp_b_zero_rep_cells": 0,
            "exp_b_sweep_planned_runs": 1050,
            "exp_b_sweep_completed_runs": 1050,
            "exp_b_sweep_failed_runs": 0,
            "exp_b_sweep_excluded_warmups": 105,
            "exp_b_sweep_planned_cells": 21,
            "exp_b_sweep_cells": 21,
            "exp_b_sweep_partial_cells": 0,
            "exp_b_sweep_zero_rep_cells": 0,
            "exp_b_sweep_csv_rows": 21,
            "exp_c_planned_profiles": 18,
            "exp_c_completed_profiles": 18,
            "exp_c_failed_profiles": 0,
            "exp_c_planned_loops": 1680,
            "exp_c_completed_loops": 1680,
            "exp_c_failed_loops": 0,
            "exp_c_excluded_warmups": 54,
            "exp_c_rows": [{"cpu_loops": 200}] * 6 + [{"cpu_loops": 50}] * 6 + [{"cpu_loops": 30}] * 6,
            "errors": [],
        }

        # Partial Exp A cells must prevent "complete" status even if 2,400 CSV rows exist
        partial_a = build_execution_summary(
            **{
                **base,
                "exp_a_completed_phys": 2999,
                "exp_a_failed_phys": 1,
                "exp_a_raw_csv_rows": 11996,
                "exp_a_completed_cells": 2396,
                "exp_a_partial_cells": 4,
            }
        )
        assert partial_a["status"] == "partial_with_errors"
        assert partial_a["reconciliation"]["exp_a_cells_reconciled"] is True
        assert partial_a["experiments"]["exp_a"]["partial_cells"] == 4

        # Zero-success Exp A cells must prevent "complete" status
        zero_a = build_execution_summary(
            **{
                **base,
                "exp_a_completed_phys": 2995,
                "exp_a_failed_phys": 5,
                "exp_a_raw_csv_rows": 11980,
                "exp_a_cell_summaries": 2396,
                "exp_a_completed_cells": 2396,
                "exp_a_zero_success_cells": 4,
            }
        )
        assert zero_a["status"] == "partial_with_errors"
        assert zero_a["reconciliation"]["exp_a_cells_reconciled"] is True

        # Missing cells with exp_a_cell_summaries == 2400 must fail reconciliation
        unreconciled_a = build_execution_summary(
            **{
                **base,
                "exp_a_completed_cells": 2390,
                "exp_a_partial_cells": 0,
                "exp_a_zero_success_cells": 0,
            }
        )
        assert unreconciled_a["status"] == "partial_with_errors"
        assert unreconciled_a["reconciliation"]["exp_a_cells_reconciled"] is False

    def test_compression_sweep_preserves_stats_on_stage_exception(self, tmp_path, monkeypatch):
        batches_dir = tmp_path / "batches"
        batches_dir.mkdir()
        for i in range(1, 101):
            payload = {"batch_id": f"batch_{i:03d}", "records": [{"id": i * 5 + j} for j in range(5)]}
            (batches_dir / f"batch_{i:03d}.json").write_text(json.dumps(payload), encoding="utf-8")

        out_dir = tmp_path / "out"
        out_dir.mkdir()

        # Raise an unexpected stage-level exception on the 2nd tier (125 records)
        real_dumps = sweep_mod.json.dumps

        def abort_on_t4(obj, *args, **kwargs):
            if isinstance(obj, list) and len(obj) == 125:
                raise RuntimeError("unexpected stage abort at T4")
            return real_dumps(obj, *args, **kwargs)

        monkeypatch.setattr(sweep_mod.json, "dumps", abort_on_t4)

        stats: dict = {}
        with pytest.raises(RuntimeError, match="unexpected stage abort at T4"):
            run_compression_sweep(out_dir=out_dir, batches_dir=batches_dir, stats_out=stats)

        # T1_5rec (7 configs x 5 warmups + 50 reps = 35 warmups + 350 runs, 7 cells) is preserved
        assert stats["planned_cells"] == 21
        assert stats["completed_cells"] == 7
        assert stats["excluded_warmups"] == 35
        assert stats["completed_physical_runs"] == 350

    @pytest.mark.parametrize(
        ("failing_reps", "expected_reps"),
        [
            ([], [1, 2, 3, 4, 5]),
            ([1, 2], [3, 4, 5]),
            ([2, 4], [1, 3, 5]),
            ([4, 5], [1, 2, 3]),
        ],
    )
    def test_exp_a_preserves_original_repetition_numbers_on_failures(
        self,
        failing_reps,
        expected_reps,
    ):
        class SelectiveFailSerializer:
            def __init__(self, fail_set: set[int]) -> None:
                self.calls = 0
                self.fail_set = fail_set

            def serialize(self, data):
                self.calls += 1
                # Call 1 is warmup; calls 2..6 correspond to repetitions 1..5
                rep_num = self.calls - 1
                if rep_num in self.fail_set:
                    raise RuntimeError(f"injected failure on rep {rep_num}")
                return b'[{"id":1}]'

            def deserialize(self, payload):
                return [{"id": 1}]

        records = [{"id": 1}]
        raw_bytes = len(json.dumps(records, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
        res = run_exp_a_dataset_format(
            ds_id="batch_001",
            records=records,
            raw_json_bytes=raw_bytes,
            fmt="json",
            ser=SelectiveFailSerializer(set(failing_reps)),
            repetitions=5,
            warmups=1,
        )

        assert res["completed_phys"] == len(expected_reps)
        assert res["failed_phys"] == len(failing_reps)
        for net_name in ("FAST", "MODERATE", "SLOW", "VERY_SLOW"):
            net_reps = [r["repetition"] for r in res["raw_rows"] if r["network_profile"] == net_name]
            assert net_reps == expected_reps


@pytest.mark.skipif(not OUT_EXP.exists(), reason="research_experiment_outputs not present")
class TestPaperReproducibility:
    def test_exp_a_payload_and_winners(self):
        df = pd.read_csv(OUT_EXP / "exp_a_100_datasets_cell_means.csv")
        fast = cast(pd.DataFrame, df[df["network_profile"] == "FAST"])
        assert int(cast(Any, fast["dataset_id"]).nunique()) == 100
        assert round(float(cast(Any, fast[fast["format"] == "json"]["wire_bytes"].mean())), 1) == 4697.0
        assert round(float(cast(Any, fast[fast["format"] == "json_orjson"]["wire_bytes"].mean())), 1) == 4697.0
        assert round(float(cast(Any, fast[fast["format"] == "messagepack"]["reduction_pct"].mean())), 2) == 5.43
        assert round(float(cast(Any, fast[fast["format"] == "json_gzip"]["reduction_pct"].mean())), 2) == 65.17
        assert round(float(cast(Any, fast[fast["format"] == "json_zstd"]["reduction_pct"].mean())), 2) == 64.76
        piv = fast.pivot(index="dataset_id", columns="format", values="mean_t_e2e_ms")
        assert int((piv.idxmin(axis=1) == "json_orjson").sum()) == 96

    def test_exp_b_50rep_breakeven_recomputed_matches_table5(self):
        df_b = pd.read_csv(OUT_EXP / "exp_b_all_tiers_50reps.csv")
        assert len(df_b) == 2100
        df_be = pd.read_csv(PAPER_TABLES / "table_05_breakeven_analysis.csv")
        for fa, fb, pair_name, lo, hi in [
            ("json", "json_gzip", "JSON vs GZIP-JSON", 40.74, 448.12),
            ("json_orjson", "json_gzip", "orjson vs GZIP-JSON", 30.96, 141.94),
            ("messagepack", "json_gzip", "MessagePack vs GZIP-JSON", 32.58, 160.11),
        ]:
            computed = []
            for tier in df_b["tier"].unique():
                sub = cast(pd.DataFrame, df_b[df_b["tier"] == tier])
                sa = float(cast(Any, sub[sub["format"] == fa]["wire_bytes"]).iloc[0])
                sb = float(cast(Any, sub[sub["format"] == fb]["wire_bytes"]).iloc[0])
                ta = float(cast(Any, sub[sub["format"] == fa]["t_cpu_ms"]).median())
                tb = float(cast(Any, sub[sub["format"] == fb]["t_cpu_ms"]).median())
                computed.append(round((sa - sb) * 8.0 / ((tb - ta) * 1000.0), 2))
            table_vals = [round(float(v), 2) for v in cast(Any, df_be[df_be["pair"] == pair_name]["breakeven_bandwidth_mbps"])]
            assert computed == table_vals
            assert min(computed) == lo
            assert max(computed) == hi

    def test_t6_and_t7_payload_invariants(self):
        df_b = pd.read_csv(OUT_EXP / "exp_b_all_tiers_50reps.csv")
        t6 = cast(pd.DataFrame, df_b[df_b["tier"] == "T6_500rec"])
        t7 = cast(pd.DataFrame, df_b[df_b["tier"] == "T7_2000rec"])
        assert int(cast(Any, t6[t6["format"] == "json"]["wire_bytes"]).iloc[0]) == 469599
        assert int(cast(Any, t6[t6["format"] == "json_gzip"]["wire_bytes"]).iloc[0]) == 68428
        assert int(cast(Any, t6[t6["format"] == "json_zstd"]["wire_bytes"]).iloc[0]) == 67563
        assert int(cast(Any, t7[t7["format"] == "json"]["wire_bytes"]).iloc[0]) == 1878393
        assert int(cast(Any, t7[t7["format"] == "json_zstd"]["wire_bytes"]).iloc[0]) == 67696

    def test_compression_sweep_50rep_counts_and_t6(self):
        df_sw = pd.read_csv(OUT_EXP / "exp_b_compression_level_sweep.csv")
        assert len(df_sw) == len(SWEEP_TIERS_SPEC) * len(SWEEP_CODEC_LEVELS)
        assert "iqr_t_cpu_ms" in df_sw.columns
        t6_z3 = cast(pd.DataFrame, df_sw[(df_sw["tier"] == "T6_500rec") & (df_sw["codec"] == "zstd") & (df_sw["level"] == 3)]).iloc[0]
        t6_g6 = cast(pd.DataFrame, df_sw[(df_sw["tier"] == "T6_500rec") & (df_sw["codec"] == "gzip") & (df_sw["level"] == 6)]).iloc[0]
        assert int(cast(Any, t6_z3["wire_bytes"])) == 67563
        assert int(cast(Any, t6_g6["wire_bytes"])) == 68428

    def test_exp_c_loops_and_tier500_orjson(self):
        df_c = pd.read_csv(OUT_EXP / "exp_c_resource_profiling.csv")
        assert len(df_c) == 18
        assert int(cast(Any, df_c["cpu_loops"].sum())) == 1680
        row = cast(pd.DataFrame, df_c[(df_c["workload_tier"] == "Large (500 records)") & (df_c["format"] == "json_orjson")]).iloc[0]
        assert round(float(cast(Any, row["wall_time_per_roundtrip_ms"])), 2) == 6.71

    def test_decision_matrix_and_overlap_sensitivity(self):
        df_dm = pd.read_csv(PAPER_TABLES / "table_07_decision_matrix_scaling.csv")
        assert len(df_dm) == 28
        assert int(cast(Any, df_dm["Is_Tie"].sum())) == 3
        df_ov = pd.read_csv(OUT_STATS / "overlap_sensitivity_analysis.csv")
        assert len(df_ov) == 28
