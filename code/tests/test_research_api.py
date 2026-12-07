"""
Unit and integration tests for the Research Batch API.
"""

import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from src.api.server import app

client = TestClient(app)

MOCK_5_RECORDS = [
    {
        "id": f"MOCK-TEST-{i}",
        "name": f"Researcher {i}",
        "phone_number": f"+1-555-010{i}",
        "email": f"researcher{i}@example.org",
        "address": {"street": f"{100*i} Science Way", "city": "Boston", "country": "USA"},
        "company": "Quantum Logic Labs",
        "department": "Serialization",
        "role": "Scientist",
        "salary_usd": 120000.0,
        "is_active": True,
        "created_at": "2026-11-27T00:00:00Z",
        "tags": ["test", "benchmark"],
        "notes": "Sample research payload record.",
        "metrics_payload": {"latency": 1.2, "qps": 500}
    }
    for i in range(1, 6)
]


def test_research_batch_success_json(tmp_path):
    payload = {
        "batch_id": "test_batch_001",
        "dataset_name": "dataset-research/batches/batch_001.json",
        "format": "json",
        "network_profile": "FAST",
        "result_id": "test_unit_json_001",
        "save_result": False,
        "records": MOCK_5_RECORDS
    }
    response = client.post("/api/research/benchmark-batch", json=payload)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["status"] == "ok"
    res = data["result"]
    assert res["result_id"] == "test_unit_json_001"
    assert res["test_conditions"]["format"] == "json"
    assert res["test_conditions"]["record_count"] == 5
    assert res["metrics"]["input_raw_size_bytes"] > 0
    assert res["metrics"]["output_wire_size_bytes"] > 0
    assert res["metrics"]["t_serialization_ms"] >= 0.0
    assert res["metrics"]["t_deserialization_ms"] >= 0.0
    assert len(res["raw_records"]) == 5


def test_research_batch_success_gzip():
    payload = {
        "batch_id": "test_batch_gzip",
        "format": "json_gzip",
        "network_profile": "MODERATE",
        "save_result": False,
        "records": MOCK_5_RECORDS
    }
    response = client.post("/api/research/benchmark-batch", json=payload)
    assert response.status_code == 200
    res = response.json()["result"]
    assert res["test_conditions"]["format"] == "json_gzip"
    assert res["metrics"]["t_decompression_ms"] >= 0.0
    assert res["metrics"]["space_savings_pct"] is not None


def test_research_batch_success_messagepack():
    payload = {
        "batch_id": "test_batch_msgpack",
        "format": "messagepack",
        "network_profile": "SLOW",
        "save_result": False,
        "records": MOCK_5_RECORDS
    }
    response = client.post("/api/research/benchmark-batch", json=payload)
    assert response.status_code == 200
    res = response.json()["result"]
    assert res["test_conditions"]["format"] == "messagepack"
    assert res["metrics"]["output_wire_size_bytes"] > 0


def test_research_batch_invalid_record_count():
    # Only 4 records provided
    payload = {
        "records": MOCK_5_RECORDS[:4],
        "format": "json"
    }
    response = client.post("/api/research/benchmark-batch", json=payload)
    assert response.status_code == 400
    assert "Batch must contain exactly 5 records" in response.json()["detail"]


def test_research_batch_invalid_format():
    payload = {
        "records": MOCK_5_RECORDS,
        "format": "unsupported_proto_format_xyz"
    }
    response = client.post("/api/research/benchmark-batch", json=payload)
    assert response.status_code == 400


def test_research_results_get_endpoints(tmp_path, monkeypatch):
    import src.benchmark.research as research_mod

    monkeypatch.setattr(research_mod, "RESEARCH_RESULTS_DIR", tmp_path / "research-results")

    # 1. Post a batch that saves to research-results
    res_id = "test_result_get_endpoint_01"
    payload = {
        "batch_id": "test_batch_get",
        "format": "json",
        "result_id": res_id,
        "save_result": True,
        "records": MOCK_5_RECORDS
    }
    post_resp = client.post("/api/research/benchmark-batch", json=payload)
    assert post_resp.status_code == 200

    # 2. List results
    list_resp = client.get("/api/research/results")
    assert list_resp.status_code == 200
    results_list = list_resp.json()["results"]
    assert any(r["result_id"] == res_id for r in results_list)

    # 3. Get single result
    get_resp = client.get(f"/api/research/results/{res_id}")
    assert get_resp.status_code == 200
    data = get_resp.json()["result"]
    assert data["result_id"] == res_id
    assert len(data["raw_records"]) == 5


def test_research_batch_rejects_traversal_result_id(tmp_path, monkeypatch):
    import src.benchmark.research as research_mod

    monkeypatch.setattr(research_mod, "RESEARCH_RESULTS_DIR", tmp_path / "research-results")
    payload = {
        "batch_id": "test_traversal",
        "format": "json",
        "result_id": "../../evil_escape",
        "save_result": True,
        "records": MOCK_5_RECORDS,
    }
    resp = client.post("/api/research/benchmark-batch", json=payload)
    assert resp.status_code == 400


def test_research_batch_compression_ratio_matches_wire_over_raw():
    payload = {
        "batch_id": "test_cr",
        "format": "json_gzip",
        "save_result": False,
        "records": MOCK_5_RECORDS,
    }
    resp = client.post("/api/research/benchmark-batch", json=payload)
    assert resp.status_code == 200
    metrics = resp.json()["result"]["metrics"]
    expected = round(metrics["output_wire_size_bytes"] / metrics["input_raw_size_bytes"], 4)
    assert metrics["compression_ratio"] == expected
    assert metrics["compression_factor"] >= 1.0

