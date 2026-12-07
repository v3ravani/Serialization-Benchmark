"""
energy_model.py — Physical Energy & Battery Drain Modeling for Edge & Mobile Devices.

Computes physical energy expenditure (Joules and micro-Watt-hours) and battery depletion
percentages across serialization formats by combining:
  1. CPU computation power during serialization and deserialization.
  2. RF radio active transmission power across 5G, 4G/LTE, and Wi-Fi interfaces.
  3. Tail-state radio energy overhead (RRC connected tail).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional


DEVICE_PROFILES = {
    "mobile_arm": {
        "name": "Mobile Smartphone (ARM Cortex-A55 / A78)",
        "cpu_power_w": 1.4,
        "battery_capacity_mah": 4000.0,
        "battery_voltage_v": 3.85,
        "total_battery_joules": 4000.0 * 3.85 * 3.6,  # 55,440 J (15.4 Wh)
    },
    "iot_sensor": {
        "name": "IoT Edge Sensor (Low-Power ARM Cortex-M)",
        "cpu_power_w": 0.25,
        "battery_capacity_mah": 1200.0,
        "battery_voltage_v": 3.7,
        "total_battery_joules": 1200.0 * 3.7 * 3.6,   # 15,984 J (4.44 Wh)
    },
    "edge_x86": {
        "name": "Edge Gateway (Intel/AMD x86_64)",
        "cpu_power_w": 15.0,
        "battery_capacity_mah": 20000.0,
        "battery_voltage_v": 11.1,
        "total_battery_joules": 20000.0 * 11.1 * 3.6, # 799,200 J (222 Wh)
    },
}

RADIO_PROFILES = {
    "5g": {
        "name": "5G NR Mobile Network",
        "tx_power_w": 1.8,
        "tail_power_w": 0.6,
        "tail_duration_sec": 0.08,
    },
    "4g_lte": {
        "name": "4G / LTE Cellular",
        "tx_power_w": 1.2,
        "tail_power_w": 0.45,
        "tail_duration_sec": 0.20,
    },
    "wifi": {
        "name": "Wi-Fi 6 (802.11ax)",
        "tx_power_w": 0.55,
        "tail_power_w": 0.10,
        "tail_duration_sec": 0.02,
    },
}


def calculate_format_energy(
    format_name: str,
    payload_bytes: int,
    t_ser_ms: float,
    t_deser_ms: float,
    bandwidth_mbps: float,
    device_profile_key: str = "mobile_arm",
    radio_profile_key: str = "5g",
    requests_count: int = 100_000,
) -> Dict[str, Any]:
    """
    Calculate physical energy metrics for a single serialization format.
    """
    dev = DEVICE_PROFILES.get(device_profile_key, DEVICE_PROFILES["mobile_arm"])
    rad = RADIO_PROFILES.get(radio_profile_key, RADIO_PROFILES["5g"])

    # CPU Compute Time and Energy per request (Joules)
    t_cpu_sec = (t_ser_ms + t_deser_ms) / 1000.0
    e_cpu_j_per_req = dev["cpu_power_w"] * t_cpu_sec

    # Radio Transmission Time and Energy per request (Joules)
    bw_bps = max(bandwidth_mbps, 0.1) * 1_000_000.0
    payload_bits = payload_bytes * 8.0
    t_tx_sec = payload_bits / bw_bps

    # Total RF energy = active TX power + tail state energy
    e_radio_j_per_req = (rad["tx_power_w"] * t_tx_sec) + (rad["tail_power_w"] * rad["tail_duration_sec"])

    # Total energy per request
    e_total_j_per_req = e_cpu_j_per_req + e_radio_j_per_req

    # Aggregate for batch of N requests
    e_cpu_batch_j = e_cpu_j_per_req * requests_count
    e_radio_batch_j = e_radio_j_per_req * requests_count
    e_total_batch_j = e_total_j_per_req * requests_count

    # Convert to micro-Watt-hours and milliampere-hours
    uwh_per_req = (e_total_j_per_req / 3600.0) * 1_000_000.0
    mah_batch = (e_total_batch_j / (dev["battery_voltage_v"] * 3600.0)) * 1000.0
    battery_drain_pct = (e_total_batch_j / dev["total_battery_joules"]) * 100.0
    max_lifetime_requests = int(dev["total_battery_joules"] / max(e_total_j_per_req, 1e-9))

    return {
        "format": format_name,
        "payload_bytes": payload_bytes,
        "t_cpu_ms": round(t_ser_ms + t_deser_ms, 3),
        "t_tx_ms": round(t_tx_sec * 1000.0, 3),
        "e_cpu_uj_per_req": round(e_cpu_j_per_req * 1_000_000.0, 2),
        "e_radio_uj_per_req": round(e_radio_j_per_req * 1_000_000.0, 2),
        "e_total_uwh_per_req": round(uwh_per_req, 3),
        "total_energy_joules_batch": round(e_total_batch_j, 2),
        "battery_drain_mah_batch": round(mah_batch, 2),
        "battery_drain_pct": round(battery_drain_pct, 4),
        "max_lifetime_requests": max_lifetime_requests,
        "cpu_energy_pct": round((e_cpu_j_per_req / max(e_total_j_per_req, 1e-9)) * 100.0, 1),
        "radio_energy_pct": round((e_radio_j_per_req / max(e_total_j_per_req, 1e-9)) * 100.0, 1),
    }


def compare_battery_and_energy(
    payload_kb: float = 250.0,
    bandwidth_mbps: float = 50.0,
    device_profile_key: str = "mobile_arm",
    radio_profile_key: str = "5g",
    requests_count: int = 100_000,
    structure: str = "nested",
) -> Dict[str, Any]:
    """
    Compare physical energy consumption across JSON, JSON+GZIP, and MessagePack
    using real empirical serialization measurements for the requested structure.
    """
    from src.analysis.empirical_probe import measure_empirical_profile

    probe = measure_empirical_profile(payload_kb=payload_kb, structure=structure)

    raw_bytes = probe["s_json"]
    mp_bytes = probe["s_mp"]
    gzip_bytes = probe["s_gzip"]

    json_t_ser = probe["t_ser_j"]
    json_t_deser = probe["t_deser_j"]

    mp_t_ser = probe["t_ser_mp"]
    mp_t_deser = probe["t_deser_mp"]

    gzip_t_ser = probe["t_ser_j"] + probe["t_comp_g"]
    gzip_t_deser = probe["t_decomp_g"] + probe["t_deser_j"]

    json_energy = calculate_format_energy(
        "json", raw_bytes, json_t_ser, json_t_deser, bandwidth_mbps,
        device_profile_key, radio_profile_key, requests_count
    )
    gzip_energy = calculate_format_energy(
        "json_gzip", gzip_bytes, gzip_t_ser, gzip_t_deser, bandwidth_mbps,
        device_profile_key, radio_profile_key, requests_count
    )
    mp_energy = calculate_format_energy(
        "messagepack", mp_bytes, mp_t_ser, mp_t_deser, bandwidth_mbps,
        device_profile_key, radio_profile_key, requests_count
    )

    # Energy savings relative to JSON
    json_drain = json_energy["battery_drain_mah_batch"] or 1.0
    mp_saved_pct = round(((json_drain - mp_energy["battery_drain_mah_batch"]) / json_drain) * 100.0, 1)
    gzip_saved_pct = round(((json_drain - gzip_energy["battery_drain_mah_batch"]) / json_drain) * 100.0, 1)

    # Determine greenest format
    formats_list = [json_energy, gzip_energy, mp_energy]
    best_format = min(formats_list, key=lambda x: x["total_energy_joules_batch"])

    best_name = best_format["format"]
    if best_name == "messagepack":
        rec = (
            f"MessagePack is the most energy-efficient choice, consuming {mp_saved_pct}% less total battery than JSON "
            f"because it reduces RF transmit bytes without GZIP's heavy CPU compression power penalty."
        )
    elif best_name == "json_gzip":
        rec = (
            f"JSON+GZIP is the most energy-efficient choice ({gzip_saved_pct}% battery saved vs JSON) because low channel bandwidth "
            f"makes RF radio transmit energy dominate over CPU compression power."
        )
    else:
        rec = (
            "JSON is the most energy-efficient choice because high channel bandwidth makes radio transmit time negligible "
            "and avoids binary encoding or GZIP compression CPU energy overhead."
        )

    return {
        "device_profile": DEVICE_PROFILES.get(device_profile_key, DEVICE_PROFILES["mobile_arm"]),
        "radio_profile": RADIO_PROFILES.get(radio_profile_key, RADIO_PROFILES["5g"]),
        "requests_count": requests_count,
        "bandwidth_mbps": bandwidth_mbps,
        "payload_kb": payload_kb,
        "formats": {
            "json": json_energy,
            "json_gzip": gzip_energy,
            "messagepack": mp_energy,
        },
        "comparison": {
            "best_format": best_format["format"],
            "mp_battery_savings_pct": mp_saved_pct,
            "gzip_battery_savings_pct": gzip_saved_pct,
            "recommendation": rec,
        }
    }
