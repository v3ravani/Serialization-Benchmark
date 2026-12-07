"""
Unit and integration tests for Benchmark Calculation History persistence and API.
"""

import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from src.api.server import app
from src.benchmark.history import (
    save_history_entry,
    list_history_entries,
    get_history_entry,
    delete_history_entry,
    clear_history,
)


@pytest.fixture
def temp_history_file(tmp_path):
    return tmp_path / "test_history.json"


def test_save_and_list_history_entries(temp_history_file):
    # 1. Initially empty
    assert list_history_entries(history_file=temp_history_file) == []

    # 2. Save a benchmark suite entry
    bench_entry = {
        "type": "benchmark_suite",
        "title": "Benchmark Suite: flat_small_low",
        "inputs": {
            "workloads": ["flat_small_low"],
            "formats": ["json", "json_gzip", "messagepack"],
            "profiles": ["SLOW"],
            "repetitions": 3,
            "warmup_runs": 1,
            "workers": 4,
        },
        "results": {
            "summary": {
                "experiment_id": "test_exp_001",
                "valid_runs": 9,
                "total_runs": 9,
                "duration_sec": 1.25,
            },
            "format_metrics": {
                "json": {"t_e2e_ms": 50.5, "payload_size_bytes": 10240},
                "json_gzip": {"t_e2e_ms": 32.1, "payload_size_bytes": 3500},
                "messagepack": {"t_e2e_ms": 42.0, "payload_size_bytes": 8200},
            },
            "decisions": [
                {
                    "format_name": "json_gzip",
                    "zone": "switch",
                    "regime": "NETWORK_BOUND",
                    "relative_gain_pct": 36.4,
                    "recommendation": "Recommended switch to JSON + GZIP",
                }
            ],
        },
    }

    saved1 = save_history_entry(bench_entry, history_file=temp_history_file)
    assert saved1["id"].startswith("hist_")
    assert saved1["type"] == "benchmark_suite"
    assert "timestamp" in saved1
    assert "created_at" in saved1

    # 3. Save a calculator entry (should not overwrite first entry)
    calc_entry = {
        "type": "calculator",
        "title": "Calculator Simulation (250 KB @ 50 Mbps)",
        "inputs": {
            "payload_kb": 250.0,
            "bandwidth_mbps": 50.0,
            "structure": "nested",
            "rtt_ms": 15.0,
        },
        "results": {
            "best_format": "JSON + GZIP",
            "recommended_format": "JSON + GZIP",
            "zone": {"label": "ZONE 3: SWITCH", "class": "zone-switch"},
            "regime": "Network-Bound",
            "formats": [
                {"name": "JSON (Baseline)", "wire": 256000, "e2e": 55.9, "gain": 0.0},
                {"name": "JSON + GZIP", "wire": 81920, "e2e": 28.2, "gain": 49.5},
                {"name": "MessagePack (Binary)", "wire": 199680, "e2e": 47.1, "gain": 15.7},
            ],
            "breakeven": {
                "bbe_mp": "142.5 Mbps",
                "bbe_gzip": "48.2 Mbps",
            },
            "rationale": "High latency gain indicates switch to JSON + GZIP.",
        },
    }

    saved2 = save_history_entry(calc_entry, history_file=temp_history_file)
    assert saved2["id"] != saved1["id"]

    # 4. List both entries
    all_entries = list_history_entries(history_file=temp_history_file)
    assert len(all_entries) == 2
    # Newest entry first
    assert all_entries[0]["id"] == saved2["id"]
    assert all_entries[1]["id"] == saved1["id"]

    # 5. Filter by type
    suite_entries = list_history_entries(history_file=temp_history_file, entry_type="benchmark_suite")
    assert len(suite_entries) == 1
    assert suite_entries[0]["id"] == saved1["id"]

    calc_entries = list_history_entries(history_file=temp_history_file, entry_type="calculator")
    assert len(calc_entries) == 1
    assert calc_entries[0]["id"] == saved2["id"]

    # 6. Retrieve single entry
    fetched = get_history_entry(saved1["id"], history_file=temp_history_file)
    assert fetched is not None
    assert fetched["title"] == "Benchmark Suite: flat_small_low"
    assert fetched["results"]["summary"]["experiment_id"] == "test_exp_001"

    # 7. Delete single entry
    del_ok = delete_history_entry(saved1["id"], history_file=temp_history_file)
    assert del_ok is True
    assert len(list_history_entries(history_file=temp_history_file)) == 1

    # 8. Clear history
    clear_ok = clear_history(history_file=temp_history_file)
    assert clear_ok is True
    assert len(list_history_entries(history_file=temp_history_file)) == 0


def test_history_api_endpoints(tmp_path, monkeypatch):
    import src.benchmark.history as history_mod

    monkeypatch.setattr(history_mod, "DEFAULT_HISTORY_FILE", tmp_path / "benchmark_history.json")
    client = TestClient(app)

    # 1. Clear any existing history
    del_res = client.delete("/api/history")
    assert del_res.status_code == 200

    # 2. Check empty list
    list_res = client.get("/api/history")
    assert list_res.status_code == 200
    assert list_res.json()["count"] == 0

    # 3. Post a new history calculation
    new_entry = {
        "type": "calculator",
        "title": "Calculator: 100 KB @ 10 Mbps",
        "inputs": {"payload_kb": 100.0, "bandwidth_mbps": 10.0, "structure": "flat"},
        "results": {"recommended_format": "JSON + GZIP", "gain_pct": 52.3},
    }
    create_res = client.post("/api/history", json=new_entry)
    assert create_res.status_code == 200
    created = create_res.json()["entry"]
    entry_id = created["id"]
    assert entry_id.startswith("hist_")

    # 4. Post a second calculation
    second_entry = {
        "type": "benchmark_suite",
        "title": "Benchmark Suite: nested_small_medium",
        "inputs": {"workloads": ["nested_small_medium"], "formats": ["json", "messagepack"]},
        "results": {"duration_sec": 2.1, "valid_runs": 6},
    }
    client.post("/api/history", json=second_entry)

    # 5. List all (should have 2 entries)
    list2_res = client.get("/api/history")
    assert list2_res.status_code == 200
    assert list2_res.json()["count"] == 2

    # 6. Filter by type
    filter_res = client.get("/api/history?type=calculator")
    assert filter_res.status_code == 200
    assert filter_res.json()["count"] == 1
    assert filter_res.json()["history"][0]["id"] == entry_id

    # 7. Get single entry
    get_res = client.get(f"/api/history/{entry_id}")
    assert get_res.status_code == 200
    assert get_res.json()["entry"]["title"] == "Calculator: 100 KB @ 10 Mbps"

    # 8. 404 for nonexistent entry
    not_found = client.get("/api/history/nonexistent_id")
    assert not_found.status_code == 404

    # 9. Delete single entry
    del_single = client.delete(f"/api/history/{entry_id}")
    assert del_single.status_code == 200

    # 10. Confirm remaining entry
    rem_res = client.get("/api/history")
    assert rem_res.json()["count"] == 1

    # Cleanup
    client.delete("/api/history")

