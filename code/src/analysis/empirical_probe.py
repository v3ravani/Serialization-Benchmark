"""
Empirical Serialization Probe.

Measures real serialization, compression, decompression, deserialization times,
and wire sizes on generated payloads for the requested data structure and size.
Results for representative samples (up to 250 KB) are cached by (structure, sample_kb)
so interactive calculators and 3D surfaces remain fast while staying grounded in
actual machine measurements rather than hardcoded constants.
"""

from __future__ import annotations

import gzip
import json
import threading
import time
from typing import Any, Dict, Tuple

from src.data.generator import generate
from src.serialization import get_serializer

_CACHE_LOCK = threading.Lock()
_SAMPLE_CACHE: Dict[Tuple[str, float], Dict[str, Any]] = {}

_STRUCTURE_ALIASES = {
    "flat": "flat",
    "nested": "nested",
    "text": "text_heavy",
    "text_heavy": "text_heavy",
    "numeric": "numeric",
}


def normalize_structure(structure: str) -> str:
    """Map UI/API structure names to canonical generator structure names."""
    return _STRUCTURE_ALIASES.get((structure or "nested").strip().lower(), "nested")


def _measure_sample(mapped_structure: str, sample_kb: float) -> Dict[str, Any]:
    """Generate a real payload of `sample_kb` and benchmark all 3 formats."""
    cache_key = (mapped_structure, round(sample_kb, 1))
    with _CACHE_LOCK:
        cached = _SAMPLE_CACHE.get(cache_key)
    if cached is not None:
        return cached

    redundancy = "high" if mapped_structure == "text_heavy" else ("low" if mapped_structure == "numeric" else "medium")
    data = generate(mapped_structure, sample_kb, redundancy=redundancy, seed=42)

    json_ser = get_serializer("json")
    gzip_ser = get_serializer("json_gzip")
    mp_ser = get_serializer("messagepack")

    # JSON
    t0 = time.perf_counter_ns()
    json_bytes = json_ser.serialize(data)
    t_ser_j = (time.perf_counter_ns() - t0) / 1_000_000.0

    t0 = time.perf_counter_ns()
    _ = json_ser.deserialize(json_bytes)
    t_deser_j = (time.perf_counter_ns() - t0) / 1_000_000.0

    # JSON + GZIP (measure compression & decompression separately)
    t0 = time.perf_counter_ns()
    gzip_bytes = gzip.compress(json_bytes, compresslevel=6)
    t_comp_g = (time.perf_counter_ns() - t0) / 1_000_000.0

    t0 = time.perf_counter_ns()
    decompressed = gzip.decompress(gzip_bytes)
    t_decomp_g = (time.perf_counter_ns() - t0) / 1_000_000.0
    _ = json.loads(decompressed.decode("utf-8"))

    # MessagePack
    t0 = time.perf_counter_ns()
    mp_bytes = mp_ser.serialize(data)
    t_ser_mp = (time.perf_counter_ns() - t0) / 1_000_000.0

    t0 = time.perf_counter_ns()
    _ = mp_ser.deserialize(mp_bytes)
    t_deser_mp = (time.perf_counter_ns() - t0) / 1_000_000.0

    raw_len = max(1, len(json_bytes))
    result = {
        "sample_kb": raw_len / 1024.0,
        "raw_bytes": raw_len,
        "gzip_ratio": len(gzip_bytes) / raw_len,
        "mp_ratio": len(mp_bytes) / raw_len,
        "t_ser_j": t_ser_j,
        "t_deser_j": t_deser_j,
        "t_comp_g": t_comp_g,
        "t_decomp_g": t_decomp_g,
        "t_ser_mp": t_ser_mp,
        "t_deser_mp": t_deser_mp,
    }

    with _CACHE_LOCK:
        if len(_SAMPLE_CACHE) > 128:
            _SAMPLE_CACHE.clear()
        _SAMPLE_CACHE[cache_key] = result

    return result


def measure_empirical_profile(payload_kb: float, structure: str = "nested") -> Dict[str, Any]:
    """
    Measure real wire sizes and CPU timings for `payload_kb` and `structure`.

    For payloads <= 250 KB, measures the exact size directly; for larger payloads,
    measures a 250 KB sample of the same structure and scales linearly.
    """
    mapped = normalize_structure(structure)
    sample_kb = min(max(float(payload_kb), 1.0), 250.0)
    sample = _measure_sample(mapped, sample_kb)

    scale = max(float(payload_kb), 1.0) / sample["sample_kb"]
    s_json = max(1, int(payload_kb * 1024))
    s_gzip = max(1, int(s_json * sample["gzip_ratio"]))
    s_mp = max(1, int(s_json * sample["mp_ratio"]))

    return {
        "structure": mapped,
        "s_json": s_json,
        "s_gzip": s_gzip,
        "s_mp": s_mp,
        "t_ser_j": sample["t_ser_j"] * scale,
        "t_deser_j": sample["t_deser_j"] * scale,
        "t_comp_g": sample["t_comp_g"] * scale,
        "t_decomp_g": sample["t_decomp_g"] * scale,
        "t_ser_mp": sample["t_ser_mp"] * scale,
        "t_deser_mp": sample["t_deser_mp"] * scale,
    }
