"""
Tests for Stage 10: Control Dashboard REST API and Static Serving.
"""

import pytest
from fastapi.testclient import TestClient

from src.api.server import app


@pytest.fixture
def client():
    return TestClient(app)


class TestDashboardAPI:
    """Test dashboard backend control endpoints."""

    def test_get_options(self, client):
        resp = client.get("/api/options")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert "workloads" in data
        assert "formats" in data
        assert "profiles" in data
        assert "json" in data["formats"]
        assert "FAST" in data["profiles"]

    def test_get_benchmark_status_idle(self, client):
        resp = client.get("/api/benchmark/status")
        assert resp.status_code == 200
        data = resp.json()
        assert "status" in data
        assert data["status"] in ["idle", "completed", "running"]

    def test_dashboard_static_page_served(self, client):
        resp = client.get("/dashboard/")
        assert resp.status_code == 200
        assert "Serialization Benchmark" in resp.text
        assert "btn-run-benchmark" in resp.text

    def test_dashboard_root_redirect(self, client):
        resp = client.get("/", follow_redirects=False)
        assert resp.status_code in (301, 302, 307)
        assert "/dashboard" in resp.headers["location"]

    def test_get_latest_results_endpoint(self, client):
        resp = client.get("/api/results/latest")
        assert resp.status_code == 200
        data = resp.json()
        assert "status" in data

    def test_get_benchmark_logs(self, client):
        resp = client.get("/api/benchmark/logs")
        assert resp.status_code == 200
        data = resp.json()
        assert "status" in data
        assert "logs" in data
        assert isinstance(data["logs"], list)

    def test_run_benchmark_validation(self, client):
        resp = client.post("/api/benchmark/run", json={"quick": True, "repetitions": 1, "warmup_runs": 0})
        assert resp.status_code in (200, 409)

    def test_export_results_zip(self, client):
        resp = client.get("/api/results/export")
        assert resp.status_code == 200
        assert resp.headers["content-type"] == "application/zip"
        assert len(resp.content) > 0

    def test_export_results_pdf(self, client):
        resp = client.get("/api/results/export/pdf")
        assert resp.status_code == 200
        assert resp.headers["content-type"] == "application/pdf"
        assert resp.content.startswith(b"%PDF")

    def test_research_paper_pdf_endpoint(self, client):
        resp = client.get("/api/reports/research-paper")
        assert resp.status_code == 200
        assert resp.headers["content-type"] == "application/pdf"
        assert resp.content.startswith(b"%PDF")

        resp_dl = client.get("/api/reports/research-paper?download=true")
        assert resp_dl.status_code == 200
        assert "attachment" in resp_dl.headers.get("content-disposition", "")

    def test_dashboard_no_placeholders_and_one_way_labels(self, client):
        resp = client.get("/dashboard/")
        assert resp.status_code == 200
        html = resp.text

        # Real authors and paper links
        assert "Prithvi Kharje" in html
        assert "Viraj Ravani" in html
        assert "2 Authors" in html
        assert "/api/reports/research-paper" in html
        assert "Evaluating Serialization Formats Across Workload Scales and Analytic Network Models" in html

        # No fabricated contributors or mock Google Drive URL
        for forbidden in [
            "Alex Chen",
            "Elena Rostova",
            "Marcus Vance",
            "Priya Sharma",
            "research-benchmark.org",
            "mock-paper",
            "1ms RTT",
            "15ms RTT",
            "50ms RTT",
        ]:
            assert forbidden not in html

        # One-way latency profile labels match src/network/profiles.py
        assert "1ms latency" in html
        assert "15ms latency" in html
        assert "50ms latency" in html

    def test_dashboard_script_and_api_calculator_consistency(self, client):
        # Verify frontend JS uses one-way propagation latency (rtt_ms / 2.0) and consumes empirical formats/breakeven
        resp_js = client.get("/dashboard/script.js")
        assert resp_js.status_code == 200
        js = resp_js.text
        assert "const one_way_ms = rtt_ms / 2.0;" in js
        assert "data.formats" in js
        assert "data.breakeven" in js
        assert "renderCalculatorOutputs" in js

        # Verify backend /api/decision/calculate uses rtt_ms / 2.0 one-way latency
        res_10 = client.get("/api/decision/calculate?payload_kb=100&bandwidth_mbps=100&rtt_ms=10&structure=nested")
        res_110 = client.get("/api/decision/calculate?payload_kb=100&bandwidth_mbps=100&rtt_ms=110&structure=nested")
        assert res_10.status_code == 200 and res_110.status_code == 200
        net_10 = res_10.json()["formats"]["json"]["net_time_ms"]
        net_110 = res_110.json()["formats"]["json"]["net_time_ms"]
        assert net_110 - net_10 == pytest.approx(50.0, abs=0.01)

    def test_docs_html_endpoint_count_matches_catalog(self, client):
        resp = client.get("/docs")
        assert resp.status_code == 200
        assert "All (26)" in resp.text
        assert "All (25)" not in resp.text


