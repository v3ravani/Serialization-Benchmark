"""
Benchmark experiment definition, runner, and high-precision timer modules.

Stage 6: PrecisionTimer, TimingRecord, time_call
Stage 7: ExperimentConfig, ExperimentMatrix, MatrixCell, BenchmarkRunner,
         ResultWriter, RunSummary
Calculation History: save_history_entry, list_history_entries, get_history_entry,
                     delete_history_entry, clear_history
"""

from src.benchmark.experiment import (
    AnalysisThresholds,
    ExperimentConfig,
    ExperimentMatrix,
    MatrixCell,
    build_matrix,
    load_experiment_config,
    quick_config,
)
from src.benchmark.history import (
    clear_history,
    delete_history_entry,
    get_history_entry,
    list_history_entries,
    save_history_entry,
)
from src.benchmark.result_writer import ResultWriter
from src.benchmark.runner import BenchmarkRunner, RunSummary
from src.benchmark.timer import PrecisionTimer, TimingRecord, time_call

__all__ = [
    "AnalysisThresholds",
    # Stage 7 — Runner
    "BenchmarkRunner",
    # Stage 7 — Experiment
    "ExperimentConfig",
    "ExperimentMatrix",
    "MatrixCell",
    # Stage 6
    "PrecisionTimer",
    # Stage 7 — Writer
    "ResultWriter",
    "RunSummary",
    "TimingRecord",
    "build_matrix",
    "clear_history",
    "delete_history_entry",
    "get_history_entry",
    "list_history_entries",
    "load_experiment_config",
    "quick_config",
    # Calculation History
    "save_history_entry",
    "time_call",
]
