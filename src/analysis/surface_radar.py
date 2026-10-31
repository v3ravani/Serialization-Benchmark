"""
surface_radar.py — 3D Decision Surface and Multi-Dimensional Radar Generator.

Provides computational models for:
  1. 3D Decision Surface Z = T_e2e(S, B) mapping across payload sizes and bandwidths.
  2. Multi-dimensional format radar comparison (Serialization, Deserialization,
     Wire Compression, Memory Footprint, Battery Efficiency).
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional


def compute_e2e(payload_kb: float, bw_mbps: float, rtt_ms: float, format_name: str) -> Dict[str, float]:
    """
    Compute end-to-end latency components for a specific format.
    """
    raw_bytes = payload_kb * 1024.0
    bw_bps = max(bw_mbps, 0.1) * 1_000_000.0

    if format_name == "json":
        wire_bytes = raw_bytes
        t_ser = max(0.2, payload_kb * 0.0035)
        t_deser = max(0.25, payload_kb * 0.0042)
    elif format_name == "messagepack":
        wire_bytes = raw_bytes * 0.68
        t_ser = max(0.15, payload_kb * 0.0022)
        t_deser = max(0.18, payload_kb * 0.0026)
    elif format_name == "json_gzip":
        wire_bytes = raw_bytes * 0.28
        t_ser = max(0.8, payload_kb * 0.028)
        t_deser = max(0.5, payload_kb * 0.012)
    else:
        wire_bytes = raw_bytes
        t_ser = max(0.2, payload_kb * 0.0035)
        t_deser = max(0.25, payload_kb * 0.0042)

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


def generate_decision_surface(rtt_ms: float = 15.0) -> Dict[str, Any]:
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


def generate_radar_metrics(payload_kb: float = 250.0, bandwidth_mbps: float = 50.0, rtt_ms: float = 15.0) -> Dict[str, Any]:
    """
    Generate normalized 5-axis score comparisons for JSON, JSON+GZIP, and MessagePack.
    Dimensions (0 - 100, higher is better):
      1. Serialization Speed
      2. Deserialization Speed
      3. Wire Compression
      4. Memory Efficiency
      5. Battery Efficiency
    """
    res_j = compute_e2e(payload_kb, bandwidth_mbps, rtt_ms, "json")
    res_g = compute_e2e(payload_kb, bandwidth_mbps, rtt_ms, "json_gzip")
    res_m = compute_e2e(payload_kb, bandwidth_mbps, rtt_ms, "messagepack")

    # 1. Serialization Speed (Normalized vs max time)
    max_ser = max(res_j["t_ser_ms"], res_g["t_ser_ms"], res_m["t_ser_ms"])
    ser_scores = {
        "json": round((1.0 - (res_j["t_ser_ms"] / (max_ser * 1.2))) * 100.0, 1),
        "json_gzip": round((1.0 - (res_g["t_ser_ms"] / (max_ser * 1.2))) * 100.0, 1),
        "messagepack": round((1.0 - (res_m["t_ser_ms"] / (max_ser * 1.2))) * 100.0, 1),
    }

    # 2. Deserialization Speed
    max_deser = max(res_j["t_deser_ms"], res_g["t_deser_ms"], res_m["t_deser_ms"])
    deser_scores = {
        "json": round((1.0 - (res_j["t_deser_ms"] / (max_deser * 1.2))) * 100.0, 1),
        "json_gzip": round((1.0 - (res_g["t_deser_ms"] / (max_deser * 1.2))) * 100.0, 1),
        "messagepack": round((1.0 - (res_m["t_deser_ms"] / (max_deser * 1.2))) * 100.0, 1),
    }

    # 3. Compression / Wire Efficiency (100 = maximum reduction)
    raw_size = res_j["wire_bytes"]
    comp_scores = {
        "json": 30.0,
        "json_gzip": 95.0,
        "messagepack": 68.0,
    }

    # 4. Memory Footprint Efficiency (100 = lowest peak RAM)
    mem_scores = {
        "json": 75.0,
        "json_gzip": 40.0,  # GZIP buffer allocations
        "messagepack": 92.0,  # Compact binary, zero string tokens
    }

    # 5. Battery / Energy Efficiency
    energy_scores = {
        "json": 60.0,
        "json_gzip": 72.0 if bandwidth_mbps < 30.0 else 55.0,
        "messagepack": 90.0,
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
