"""
surface_radar.py — 3D Decision Surface and Multi-Dimensional Radar Generator.

Provides computational models for:
  1. 3D Decision Surface Z = T_e2e(S, B) mapping across payload sizes and bandwidths.
  2. Multi-dimensional format radar comparison (Serialization, Deserialization,
     Wire Compression, Memory Footprint, Battery Efficiency).
"""

from __future__ import annotations

from typing import Any


def compute_e2e(payload_kb: float, bw_mbps: float, rtt_ms: float, format_name: str, structure: str = "nested") -> dict[str, Any]:
    """
    Compute end-to-end latency components for a specific format using empirical measurements.
    """
    from src.analysis.empirical_probe import measure_empirical_profile

    probe = measure_empirical_profile(payload_kb=payload_kb, structure=structure)
    bw_bps = max(bw_mbps, 0.1) * 1_000_000.0

    if format_name == "messagepack":
        wire_bytes = float(probe["s_mp"])
        t_ser = probe["t_ser_mp"]
        t_deser = probe["t_deser_mp"]
    elif format_name == "json_gzip":
        wire_bytes = float(probe["s_gzip"])
        t_ser = probe["t_ser_j"] + probe["t_comp_g"]
        t_deser = probe["t_decomp_g"] + probe["t_deser_j"]
    else:
        wire_bytes = float(probe["s_json"])
        t_ser = probe["t_ser_j"]
        t_deser = probe["t_deser_j"]

    t_tx_ms = (wire_bytes * 8.0 / bw_bps) * 1000.0
    t_net_ms = (rtt_ms / 2.0) + t_tx_ms
    t_e2e_ms = t_ser + t_net_ms + t_deser

    return {
        "format": format_name,
        "wire_bytes": wire_bytes,
        "t_ser_ms": t_ser,
        "t_deser_ms": t_deser,
        "t_tx_ms": t_tx_ms,
        "t_net_ms": t_net_ms,
        "t_e2e_ms": t_e2e_ms,
    }


def generate_decision_surface(rtt_ms: float = 15.0) -> dict[str, Any]:
    """
    Generate 3D surface matrix across Payload Size (S) and Bandwidth (B).
    """
    payload_sizes_kb = [10.0, 25.0, 50.0, 100.0, 200.0, 350.0, 500.0, 750.0, 1000.0, 2000.0, 3500.0, 5000.0]
    bandwidths_mbps = [1.0, 2.5, 5.0, 10.0, 20.0, 35.0, 50.0, 75.0, 100.0, 150.0, 200.0, 250.0]

    matrix_json = []
    matrix_gzip = []
    matrix_mp = []
    matrix_winner = []

    for s in payload_sizes_kb:
        row_json = []
        row_gzip = []
        row_mp = []
        row_win = []
        for b in bandwidths_mbps:
            res_j = compute_e2e(s, b, rtt_ms, "json")
            res_g = compute_e2e(s, b, rtt_ms, "json_gzip")
            res_m = compute_e2e(s, b, rtt_ms, "messagepack")

            row_json.append(round(res_j["t_e2e_ms"], 2))
            row_gzip.append(round(res_g["t_e2e_ms"], 2))
            row_mp.append(round(res_m["t_e2e_ms"], 2))

            # Determine best format
            times = [
                ("json", res_j["t_e2e_ms"]),
                ("json_gzip", res_g["t_e2e_ms"]),
                ("messagepack", res_m["t_e2e_ms"]),
            ]
            times.sort(key=lambda x: x[1])
            row_win.append(times[0][0])

        matrix_json.append(row_json)
        matrix_gzip.append(row_gzip)
        matrix_mp.append(row_mp)
        matrix_winner.append(row_win)

    return {
        "payload_sizes_kb": payload_sizes_kb,
        "bandwidths_mbps": bandwidths_mbps,
        "matrix_json": matrix_json,
        "matrix_gzip": matrix_gzip,
        "matrix_mp": matrix_mp,
        "matrix_winner": matrix_winner,
        "rtt_ms": rtt_ms,
    }


def generate_radar_metrics(
    payload_kb: float = 250.0,
    bandwidth_mbps: float = 50.0,
    rtt_ms: float = 15.0,
    structure: str = "nested",
) -> dict[str, Any]:
    """
    Generate normalized 5-axis score comparisons for JSON, JSON+GZIP, and MessagePack.
    Dimensions (0 - 100, higher is better):
      1. Serialization Speed
      2. Deserialization Speed
      3. Wire Compression
      4. Memory Efficiency
      5. Battery Efficiency
    """
    norm_structure = "text_heavy" if structure == "text" else structure
    res_j = compute_e2e(payload_kb, bandwidth_mbps, rtt_ms, "json", structure=norm_structure)
    res_g = compute_e2e(payload_kb, bandwidth_mbps, rtt_ms, "json_gzip", structure=norm_structure)
    res_m = compute_e2e(payload_kb, bandwidth_mbps, rtt_ms, "messagepack", structure=norm_structure)

    # 1. Serialization Speed (Normalized vs max time)
    max_ser = max(res_j["t_ser_ms"], res_g["t_ser_ms"], res_m["t_ser_ms"], 1e-6)
    ser_scores = {
        "json": round((1.0 - (res_j["t_ser_ms"] / (max_ser * 1.2))) * 100.0, 1),
        "json_gzip": round((1.0 - (res_g["t_ser_ms"] / (max_ser * 1.2))) * 100.0, 1),
        "messagepack": round((1.0 - (res_m["t_ser_ms"] / (max_ser * 1.2))) * 100.0, 1),
    }

    # 2. Deserialization Speed
    max_deser = max(res_j["t_deser_ms"], res_g["t_deser_ms"], res_m["t_deser_ms"], 1e-6)
    deser_scores = {
        "json": round((1.0 - (res_j["t_deser_ms"] / (max_deser * 1.2))) * 100.0, 1),
        "json_gzip": round((1.0 - (res_g["t_deser_ms"] / (max_deser * 1.2))) * 100.0, 1),
        "messagepack": round((1.0 - (res_m["t_deser_ms"] / (max_deser * 1.2))) * 100.0, 1),
    }

    # 3. Compression / Wire Efficiency (0-100 based on actual wire size vs raw JSON)
    raw_size = max(1.0, res_j["wire_bytes"])
    comp_scores = {
        "json": round(max(10.0, 100.0 * (1.0 - (res_j["wire_bytes"] / (raw_size * 1.15)))), 1),
        "json_gzip": round(min(100.0, max(10.0, 100.0 * (1.0 - (res_g["wire_bytes"] / (raw_size * 1.15))))), 1),
        "messagepack": round(min(100.0, max(10.0, 100.0 * (1.0 - (res_m["wire_bytes"] / (raw_size * 1.15))))), 1),
    }

    # 4. Memory Footprint Efficiency (measured via tracemalloc on representative sample)
    from src.data.generator import generate
    from src.metrics.memory_profile import compare_formats_memory
    sample_mem_data = generate(norm_structure, min(payload_kb, 50.0), "medium", 42)
    mem_cmp = compare_formats_memory(sample_mem_data)["formats"]
    max_heap = max(
        mem_cmp["json"]["total_peak_heap_kb"],
        mem_cmp["json_gzip"]["total_peak_heap_kb"],
        mem_cmp["messagepack"]["total_peak_heap_kb"],
        1.0,
    )
    mem_scores = {
        fmt: round(max(10.0, (1.0 - (mem_cmp[fmt]["total_peak_heap_kb"] / (max_heap * 1.25))) * 100.0), 1)
        for fmt in ("json", "json_gzip", "messagepack")
    }

    # 5. Battery / Energy Efficiency (computed from physical energy model)
    from src.analysis.energy_model import compare_battery_and_energy
    energy_cmp = compare_battery_and_energy(
        payload_kb=payload_kb,
        bandwidth_mbps=bandwidth_mbps,
        structure=norm_structure,
    )["formats"]
    max_energy = max(
        energy_cmp["json"]["total_energy_joules_batch"],
        energy_cmp["json_gzip"]["total_energy_joules_batch"],
        energy_cmp["messagepack"]["total_energy_joules_batch"],
        1e-9,
    )
    energy_scores = {
        fmt: round(max(10.0, (1.0 - (energy_cmp[fmt]["total_energy_joules_batch"] / (max_energy * 1.25))) * 100.0), 1)
        for fmt in ("json", "json_gzip", "messagepack")
    }

    return {
        "categories": [
            "Serialization Speed",
            "Deserialization Speed",
            "Wire Compression",
            "Memory Efficiency",
            "Battery Efficiency",
        ],
        "datasets": {
            "json": [
                ser_scores["json"],
                deser_scores["json"],
                comp_scores["json"],
                mem_scores["json"],
                energy_scores["json"],
            ],
            "json_gzip": [
                ser_scores["json_gzip"],
                deser_scores["json_gzip"],
                comp_scores["json_gzip"],
                mem_scores["json_gzip"],
                energy_scores["json_gzip"],
            ],
            "messagepack": [
                ser_scores["messagepack"],
                deser_scores["messagepack"],
                comp_scores["messagepack"],
                mem_scores["messagepack"],
                energy_scores["messagepack"],
            ],
        },
    }
