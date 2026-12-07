"""
Statistical processing, pairwise format comparison, break-even analysis,
and decision framework models.

Stage 8: statistics, comparison, breakeven, decision_model
"""

from src.analysis.breakeven import (
    BreakEvenResult,
    compute_all_breakevens,
    compute_breakeven,
    compute_breakeven_gzip_vs_mp,
    compute_breakeven_json_vs_gzip,
    compute_breakeven_json_vs_mp,
)
from src.analysis.comparison import (
    FormatComparison,
    compare_formats,
    compare_two_formats,
    comparison_table,
)
from src.analysis.decision_model import (
    DecisionResult,
    Regime,
    Zone,
    classify_regime,
    classify_zone,
    decision_table,
    make_decision,
    run_decision_framework,
)
from src.analysis.plots import PlotGenerator, generate_all_plots
from src.analysis.statistics import (
    FormatStats,
    compute_stats,
    compute_stats_for_records,
    summary_table,
)
from src.analysis.tables import TableGenerator, generate_all_tables

__all__ = [
    # Break-even
    "BreakEvenResult",
    "DecisionResult",
    # Comparison
    "FormatComparison",
    # Statistics
    "FormatStats",
    # Stage 9 Plots & Tables
    "PlotGenerator",
    "Regime",
    "TableGenerator",
    # Decision model
    "Zone",
    "classify_regime",
    "classify_zone",
    "compare_formats",
    "compare_two_formats",
    "comparison_table",
    "compute_all_breakevens",
    "compute_breakeven",
    "compute_breakeven_gzip_vs_mp",
    "compute_breakeven_json_vs_gzip",
    "compute_breakeven_json_vs_mp",
    "compute_stats",
    "compute_stats_for_records",
    "decision_table",
    "generate_all_plots",
    "generate_all_tables",
    "make_decision",
    "run_decision_framework",
    "summary_table",
]
