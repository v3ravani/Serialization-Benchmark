"""
Data generation, workload configuration, and data validation modules.
"""

from src.data.generator import (
    GENERATOR_MAP,
    generate,
    generate_flat_data,
    generate_nested_data,
    generate_numeric_data,
    generate_text_heavy_data,
)
from src.data.validator import (
    ValidationResult,
    assert_valid,
    validate,
)
from src.data.workloads import (
    WORKLOADS,
    DataStructure,
    RedundancyLevel,
    SizeTarget,
    Workload,
    get_workload,
    get_workloads_by_size,
    get_workloads_by_structure,
    list_workload_names,
)

__all__ = [
    "GENERATOR_MAP",
    "WORKLOADS",
    "DataStructure",
    "RedundancyLevel",
    "SizeTarget",
    # Validator
    "ValidationResult",
    # Workloads
    "Workload",
    "assert_valid",
    # Generator
    "generate",
    "generate_flat_data",
    "generate_nested_data",
    "generate_numeric_data",
    "generate_text_heavy_data",
    "get_workload",
    "get_workloads_by_size",
    "get_workloads_by_structure",
    "list_workload_names",
    "validate",
]
