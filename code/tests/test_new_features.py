"""Comprehensive tests for Features 2, 4, 5, 9, 10.

- Feature 2: Memory Footprint & Peak RAM Profiling (tracemalloc & psutil)
- Feature 4: One-Click LaTeX & PDF Publication Draft Generator
- Feature 5: Custom Workload & Schema Drag-and-Drop Uploader
- Feature 9: Energy & Battery Consumption Model for Edge / Mobile
- Feature 10: Interactive 3D Decision Surface & Radar Comparison
"""

import io
import zipfile

from fastapi.testclient import TestClient

from src.analysis.energy_model import (
    DEVICE_PROFILES,
    RADIO_PROFILES,
    compare_battery_and_energy,
)
from src.analysis.latex_report import (
    build_latex_archive_zip,
    generate_latex_bibtex,
    generate_latex_source,
)
from src.analysis.surface_radar import generate_decision_surface, generate_radar_metrics
from src.api.server import app
from src.data.workloads import (
    RedundancyLevel,
    Workload,
    get_custom_workload_data,
    list_custom_workloads,
    register_custom_workload,
)
from src.metrics.memory_profile import compare_formats_memory, profile_format_memory

client = TestClient(app)


# ============================================================================
# Feature 2: Memory Profiling Tests
# ============================================================================

def test_profile_format_memory_json():
    """Test memory profiling for standard JSON format."""
    dataset = [{"id": i, "name": f"item_{i}", "val": i * 1.5} for i in range(50)]
    result = profile_format_memory("json", dataset)
    
    assert result["format"] == "json"
    assert "total_peak_heap_kb" in result
    assert result["total_peak_heap_kb"] >= 0
    assert "process_rss_mb" in result
    assert result["process_rss_mb"] > 0
    assert "payload_size_bytes" in result
    assert result["payload_size_bytes"] > 0


def test_compare_formats_memory():
    """Test comparing memory across multiple serialization formats."""
    dataset = [{"id": i, "data": [i, i + 1, i + 2]} for i in range(30)]
    comparison = compare_formats_memory(dataset)
    
    assert "formats" in comparison
    assert "json" in comparison["formats"]
    assert "messagepack" in comparison["formats"]
    assert "json_gzip" in comparison["formats"]
    assert "analysis" in comparison
    assert "messagepack_heap_savings_pct" in comparison["analysis"]


def test_api_benchmark_memory_profile_endpoint():
    """Test GET /api/benchmark/memory-profile endpoint."""
    res = client.get("/api/benchmark/memory-profile?workload_name=flat_medium_medium")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert "results" in data
    assert "formats" in data["results"]
    assert "workload_name" in data


# ============================================================================
# Feature 4: LaTeX & PDF Report Generator Tests
# ============================================================================

def test_generate_latex_source_and_bibtex():
    """Test generating valid LaTeX source and BibTeX content."""
    tex = generate_latex_source()
    assert "\\documentclass" in tex
    assert "Break-Even Boundaries of Serialization Protocols" in tex
    assert "\\begin{document}" in tex
    assert "\\end{document}" in tex

    bib = generate_latex_bibtex()
    assert "@article" in bib
    assert "json" in bib.lower() or "msgpack" in bib.lower()


def test_build_latex_archive_zip():
    """Test creating a ZIP bundle containing main.tex and references.bib."""
    zip_bytes = build_latex_archive_zip()
    assert len(zip_bytes) > 0
    
    with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
        namelist = zf.namelist()
        assert "main.tex" in namelist
        assert "references.bib" in namelist
        
        main_content = zf.read("main.tex").decode("utf-8")
        assert "\\documentclass" in main_content


def test_api_latex_endpoints():
    """Test GET /api/reports/latex and /api/reports/latex/zip."""
    res_tex = client.get("/api/reports/latex")
    assert res_tex.status_code == 200
    tex_json = res_tex.json()
    assert tex_json["status"] == "ok"
    assert "latex_source" in tex_json
    assert "\\documentclass" in tex_json["latex_source"]

    # Test download parameter
    res_tex_download = client.get("/api/reports/latex?download=true")
    assert res_tex_download.status_code == 200
    assert "attachment" in res_tex_download.headers["content-disposition"]

    # Test ZIP endpoint
    res_zip = client.get("/api/reports/latex/zip")
    assert res_zip.status_code == 200
    assert res_zip.headers["content-type"] == "application/zip"
    assert len(res_zip.content) > 100


def test_api_pdf_endpoint():
    """Test GET /api/reports/pdf returns valid PDF bytes."""
    res_pdf = client.get("/api/reports/pdf")
    assert res_pdf.status_code == 200
    assert res_pdf.headers["content-type"] == "application/pdf"
    assert len(res_pdf.content) > 100


# ============================================================================
# Feature 5: Custom Workload Drag-and-Drop Tests
# ============================================================================

def test_custom_workload_registration_and_retrieval():
    """Test in-memory custom workload registration and retrieval."""
    workload_name = "custom_test_stream_unit"
    sample_records = [{"id": 1, "temp": 24.5}, {"id": 2, "temp": 25.1}]
    
    workload = Workload(
        name=workload_name,
        structure="nested",
        target_size_kb=10.0,
        redundancy=RedundancyLevel.MEDIUM,
        seed=42,
        description="Unit test custom workload"
    )
    register_custom_workload(workload, data=sample_records)
    
    fetched = get_custom_workload_data(workload_name)
    assert fetched == sample_records
    
    all_custom = list_custom_workloads()
    assert any(w.name == workload_name for w in all_custom)


def test_api_custom_workload_upload_and_list():
    """Test POST /api/workloads/upload and GET /api/workloads/custom."""
    payload = {
        "filename": "sensors_payload.json",
        "data": [
            {"sensor_id": "temp_01", "reading": 42.0},
            {"sensor_id": "temp_02", "reading": 43.5}
        ]
    }
    
    res = client.post("/api/workloads/upload", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert "workload" in data
    assert data["workload"]["filename"] == "sensors_payload.json"
    assert data["workload"]["item_count"] == 2
    
    res_list = client.get("/api/workloads/custom")
    assert res_list.status_code == 200
    list_data = res_list.json()
    assert list_data["status"] == "ok"
    assert list_data["count"] >= 1


# ============================================================================
# Feature 9: Energy & Battery Consumption Model Tests
# ============================================================================

def test_energy_calculation_model():
    """Test physical energy calculation for edge/mobile devices."""
    result = compare_battery_and_energy(
        payload_kb=250.0,
        bandwidth_mbps=50.0,
        device_profile_key="mobile_arm",
        radio_profile_key="5g",
        requests_count=100_000,
        structure="nested",
    )
    
    assert "device_profile" in result
    assert "radio_profile" in result
    assert "formats" in result
    assert result["device_profile"]["name"] == DEVICE_PROFILES["mobile_arm"]["name"]
    assert result["radio_profile"]["name"] == RADIO_PROFILES["5g"]["name"]


def test_energy_recommendation_when_json_wins():
    """Verify recommendation does not misreport JSON+GZIP when JSON has lowest energy."""
    result = compare_battery_and_energy(
        payload_kb=1.0,
        bandwidth_mbps=1000.0,
        device_profile_key="mobile_arm",
        radio_profile_key="wifi6",
        requests_count=1000,
        structure="flat",
    )
    if result["comparison"]["best_format"] == "json":
        assert "JSON is the most energy-efficient choice" in result["comparison"]["recommendation"]
    
    # Check that formats exist and have physical metrics
    assert "json" in result["formats"]
    assert "json_gzip" in result["formats"]
    assert "messagepack" in result["formats"]
    
    json_fmt = result["formats"]["json"]
    assert "total_energy_joules_batch" in json_fmt
    assert json_fmt["total_energy_joules_batch"] > 0
    assert "battery_drain_mah_batch" in json_fmt
    assert "battery_drain_pct" in json_fmt
    assert "max_lifetime_requests" in json_fmt


def test_api_energy_calculate_endpoint():
    """Test GET /api/energy/calculate endpoint."""
    res = client.get("/api/energy/calculate?payload_kb=150.0&bandwidth_mbps=25.0&device_profile=mobile_arm&radio_profile=5g")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert "results" in data
    assert "formats" in data["results"]
    assert "messagepack" in data["results"]["formats"]


# ============================================================================
# Feature 10: 3D Decision Surface & Radar Tests
# ============================================================================

def test_generate_decision_surface():
    """Test generation of 3D decision surface grid."""
    surface = generate_decision_surface(rtt_ms=20.0)
    assert "payload_sizes_kb" in surface
    assert "bandwidths_mbps" in surface
    assert "matrix_json" in surface
    assert "matrix_gzip" in surface
    assert "matrix_mp" in surface
    assert "matrix_winner" in surface
    
    # Check dimensions
    assert len(surface["payload_sizes_kb"]) > 0
    assert len(surface["bandwidths_mbps"]) > 0
    assert len(surface["matrix_winner"]) == len(surface["payload_sizes_kb"])
    assert len(surface["matrix_winner"][0]) == len(surface["bandwidths_mbps"])


def test_generate_radar_metrics():
    """Test generation of 5-axis radar scores."""
    radar = generate_radar_metrics(payload_kb=200.0, bandwidth_mbps=40.0, rtt_ms=10.0)
    assert "categories" in radar
    assert len(radar["categories"]) == 5
    assert "datasets" in radar
    assert "json" in radar["datasets"]
    assert "json_gzip" in radar["datasets"]
    assert "messagepack" in radar["datasets"]
    
    for scores in radar["datasets"].values():
        assert len(scores) == 5
        for score in scores:
            assert 0 <= score <= 100


def test_api_decision_surface_and_radar_endpoints():
    """Test GET /api/decision/surface and /api/decision/radar endpoints."""
    res_surf = client.get("/api/decision/surface?rtt_ms=25.0")
    assert res_surf.status_code == 200
    surf_data = res_surf.json()
    assert surf_data["status"] == "ok"
    assert "surface" in surf_data
    assert "matrix_winner" in surf_data["surface"]

    res_radar = client.get("/api/decision/radar?payload_kb=300.0&bandwidth_mbps=75.0&rtt_ms=12.0")
    assert res_radar.status_code == 200
    radar_data = res_radar.json()
    assert radar_data["status"] == "ok"
    assert "radar" in radar_data
    assert len(radar_data["radar"]["categories"]) == 5
