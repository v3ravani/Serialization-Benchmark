"""
Tests for Stage 10: Control Dashboard REST API and Static Serving.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.api.server import app
from src.serialization import get_serializer, list_serializers

CODE_DIR = Path(__file__).resolve().parent.parent
DASHBOARD_DIR = CODE_DIR / "dashboard"


def _run_node(script_body: str) -> dict:
    """Execute a JavaScript snippet with Node.js and parse JSON stdout."""
    node_bin = shutil.which("node")
    assert node_bin is not None, "Node.js binary must be available for behavioral frontend checks"
    proc = subprocess.run(
        [node_bin, "-e", script_body],
        cwd=str(CODE_DIR),
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    assert proc.returncode == 0, f"Node check failed:\nSTDERR: {proc.stderr}\nSTDOUT: {proc.stdout}"
    return json.loads(proc.stdout)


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
        assert data["profiles"] == ["FAST", "MODERATE", "SLOW"]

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

    def test_run_benchmark_validation(self, client, monkeypatch):
        import src.api.routes as routes_mod

        monkeypatch.setattr(routes_mod, "_run_benchmark_worker", lambda req: None)
        try:
            resp = client.post("/api/benchmark/run", json={"quick": True, "repetitions": 1, "warmup_runs": 0})
            assert resp.status_code in (200, 409)
        finally:
            with routes_mod._benchmark_lock:
                routes_mod._benchmark_state["status"] = "idle"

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
        assert "inline" in resp.headers.get("content-disposition", "")

        resp_dl = client.get("/api/reports/research-paper?download=true")
        assert resp_dl.status_code == 200
        assert resp_dl.headers["content-type"] == "application/pdf"
        assert "attachment" in resp_dl.headers.get("content-disposition", "")

    def test_dashboard_no_placeholders_and_consistent_labels(self, client):
        resp = client.get("/dashboard/")
        assert resp.status_code == 200
        html = resp.text

        # Real authors, 6-format description, and paper links
        assert "Prithvi Kharje" in html
        assert "Viraj Ravani" in html
        assert "2 Authors" in html
        assert "/api/reports/research-paper" in html
        assert "Evaluating Serialization Formats Across Workload Scales and Analytic Network Models" in html
        assert "Proc Time" in html

        # No fabricated contributors, mock Google Drive URL, or RTT/CPU mislabels on stage durations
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
            "<th>CPU Proc</th>",
            "Serialization CPU time",
            "Deserialization CPU time",
        ]:
            assert forbidden not in html

        # One-way latency profile labels match src/network/profiles.py
        assert "1ms latency" in html
        assert "15ms latency" in html
        assert "50ms latency" in html

    def test_api_decision_calculate_formats_breakeven_and_boundaries(self, client):
        resp = client.get(
            "/api/decision/calculate?payload_kb=500&bandwidth_mbps=20&rtt_ms=15&structure=text"
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert set(data["formats"].keys()) == {"json", "json_gzip", "messagepack"}

        # Check e2e == cpu_proc_ms + net_time_ms and gain calculation for all 3 formats
        json_fmt = data["formats"]["json"]
        gzip_fmt = data["formats"]["json_gzip"]
        mp_fmt = data["formats"]["messagepack"]
        for fmt in (json_fmt, gzip_fmt, mp_fmt):
            assert fmt["e2e_ms"] == pytest.approx(fmt["cpu_proc_ms"] + fmt["net_time_ms"], abs=0.02)

        assert gzip_fmt["wire_bytes"] < json_fmt["wire_bytes"]
        expected_gain_gzip = (json_fmt["e2e_ms"] - gzip_fmt["e2e_ms"]) / json_fmt["e2e_ms"] * 100.0
        assert gzip_fmt["gain_pct"] == pytest.approx(expected_gain_gzip, abs=0.1)

        # Verify break-even bandwidth formula unit consistency (bytes -> bits / sec -> Mbps)
        bbe_gzip = data["breakeven"]["bbe_json_vs_gzip_mbps"]
        assert bbe_gzip is not None and bbe_gzip > 0

        # Boundary clamping in /api/decision/calculate (out-of-range inputs clamped, unknown structure normalized)
        clamped_low = client.get(
            "/api/decision/calculate?payload_kb=-5&bandwidth_mbps=0&rtt_ms=0&structure=unknown_kind"
        )
        assert clamped_low.status_code == 200
        assert clamped_low.json()["inputs"]["payload_kb"] == 10.0
        assert clamped_low.json()["inputs"]["bandwidth_mbps"] == 1.0
        assert clamped_low.json()["inputs"]["rtt_ms"] == 0.1

        clamped_high = client.get("/api/decision/calculate?payload_kb=999999&bandwidth_mbps=9999&rtt_ms=9999")
        assert clamped_high.status_code == 200
        assert clamped_high.json()["inputs"]["payload_kb"] == 10000.0
        assert clamped_high.json()["inputs"]["bandwidth_mbps"] == 1000.0
        assert clamped_high.json()["inputs"]["rtt_ms"] == 500.0

        # Validation rejection (422) on bounded endpoints
        assert client.get("/api/decision/surface?rtt_ms=-1").status_code == 422
        assert client.get("/api/decision/radar?bandwidth_mbps=0").status_code == 422
        assert client.get("/api/energy/calculate?payload_kb=0").status_code == 422

    def test_one_way_latency_conversion_across_decision_endpoints(self, client):
        res_10 = client.get("/api/decision/calculate?payload_kb=100&bandwidth_mbps=100&rtt_ms=10&structure=nested")
        res_110 = client.get("/api/decision/calculate?payload_kb=100&bandwidth_mbps=100&rtt_ms=110&structure=nested")
        assert res_10.status_code == 200 and res_110.status_code == 200
        for fmt in ("json", "json_gzip", "messagepack"):
            net_10 = res_10.json()["formats"][fmt]["net_time_ms"]
            net_110 = res_110.json()["formats"][fmt]["net_time_ms"]
            assert net_110 - net_10 == pytest.approx(50.0, abs=0.01)

        surf_10 = client.get("/api/decision/surface?rtt_ms=10").json()["surface"]["matrix_json"][0][0]
        surf_50 = client.get("/api/decision/surface?rtt_ms=50").json()["surface"]["matrix_json"][0][0]
        assert surf_50 - surf_10 == pytest.approx(20.0, abs=0.02)

    def test_data_endpoint_supports_all_registered_formats_and_errors(self, client):
        expected_formats = set(list_serializers())
        assert {"json", "json_gzip", "messagepack", "messagepack_gzip"}.issubset(expected_formats)

        health_data = client.get("/health").json()
        assert set(health_data["serializers"]) == expected_formats

        sample = {"records": [{"id": 1, "value": 42.5}]}
        for fmt in sorted(expected_formats):
            payload = get_serializer(fmt).serialize(sample)
            resp = client.post(
                "/data",
                content=payload,
                headers={"X-Serializer-Format": fmt, "X-Run-Index": "7"},
            )
            assert resp.status_code == 200
            body = resp.json()
            assert body["status"] == "ok"
            assert body["format"] == fmt
            assert body["run_index"] == 7
            assert body["payload_bytes"] == len(payload)

        # Error cases
        bad_fmt = client.post("/data", content=b"{}", headers={"X-Serializer-Format": "unsupported_fmt"})
        assert bad_fmt.status_code == 400
        for fmt in expected_formats:
            assert fmt in bad_fmt.json()["detail"]

        empty_body = client.post("/data", content=b"", headers={"X-Serializer-Format": "json"})
        assert empty_body.status_code == 400

        corrupt_gzip = client.post("/data", content=b"\x1f\x8bcorrupt", headers={"X-Serializer-Format": "json_gzip"})
        assert corrupt_gzip.status_code == 422

    def test_plots_list_has_one_way_chart5_metadata(self, client):
        resp = client.get("/api/plots/list")
        assert resp.status_code == 200
        plots = {p["id"]: p for p in resp.json()["plots"]}
        assert "RTT" not in plots["chart5"]["title"]
        assert "round-trip" not in plots["chart5"]["description"].lower()

    def test_docs_html_covers_all_api_routes_and_validates_syntax(self, client):
        docs_path = (DASHBOARD_DIR / "docs.html").as_posix()
        script = f"""
        const fs = require('fs');
        const vm = require('vm');
        const html = fs.readFileSync({json.dumps(docs_path)}, 'utf8');
        const m = html.match(/const ENDPOINTS = \\[[\\s\\S]*?\\n    \\];/);
        if (!m) throw new Error('ENDPOINTS array not found');
        const sandbox = {{ JSON }};
        vm.runInNewContext(m[0].replace('const ENDPOINTS', 'var ENDPOINTS'), sandbox);
        const eps = sandbox.ENDPOINTS.map(e => ({{ id: e.id, method: e.method, path: e.path }}));
        console.log(JSON.stringify({{ count: eps.length, endpoints: eps, hasBadge: html.includes('All (' + eps.length + ')') }}));
        """
        result = _run_node(script)
        assert result["hasBadge"] is True

        documented_ops = {(e["method"], e["path"]) for e in result["endpoints"]}
        api_ops = set()
        for route in app.routes:
            path = getattr(route, "path", "")
            methods = getattr(route, "methods", set())
            if path in ("/health", "/data") or path.startswith("/api/"):
                for method in methods:
                    if method not in ("HEAD", "OPTIONS"):
                        api_ops.add((method, path))

        missing = api_ops - documented_ops
        assert not missing, f"Undocumented API routes in docs.html: {missing}"

    def test_frontend_script_behavior_calculator_errors_and_out_of_order(self):
        script_path = (DASHBOARD_DIR / "script.js").as_posix()
        # Syntax check entire script.js
        node_bin = shutil.which("node")
        assert node_bin is not None
        syntax = subprocess.run([node_bin, "--check", script_path], capture_output=True, text=True, check=False)
        assert syntax.returncode == 0, f"script.js syntax error: {syntax.stderr}"

        # Behavioral execution of runCalculatorSimulation, stale-response guard, error handling, and warmup=0
        js_harness = f"""
        const fs = require('fs');
        const vm = require('vm');

        const code = fs.readFileSync({json.dumps(script_path)}, 'utf8');
        const elements = {{}};
        function makeEl(id, extra = {{}}) {{
          const el = Object.assign({{
            id,
            value: '',
            textContent: '',
            innerHTML: '',
            className: '',
            style: {{}},
            classList: {{ add() {{}}, remove() {{}}, contains() {{ return false; }} }},
            addEventListener() {{}},
            appendChild() {{}},
            querySelector() {{ return null; }},
            querySelectorAll() {{ return []; }},
            scrollIntoView() {{}},
          }}, extra);
          elements[id] = el;
          return el;
        }}

        makeEl('calc-payload-slider', {{ value: '50' }});
        makeEl('calc-bandwidth-slider', {{ value: '50' }});
        makeEl('calc-structure-select', {{ value: 'nested' }});
        makeEl('calc-rtt-select', {{ value: '1' }});
        ['calc-zone-badge', 'calc-rec-format', 'calc-gain-display', 'calc-regime-badge',
         'calc-metrics-tbody', 'calc-bbe-mp', 'calc-bbe-gzip', 'calc-rationale-text',
         'calc-val-json', 'calc-val-gzip', 'calc-val-mp',
         'bar-proc-json', 'bar-net-json', 'bar-proc-gzip', 'bar-net-gzip', 'bar-proc-mp', 'bar-net-mp',
         'error-message'
        ].forEach(id => makeEl(id));

        makeEl('workload-select', {{ value: 'flat_small_low' }});
        makeEl('network-profile', {{ value: 'SLOW' }});
        makeEl('iterations-count', {{ value: '5' }});
        makeEl('warmup-count', {{ value: '0' }});
        makeEl('workers-count', {{ value: '2' }});

        let pendingTimers = [];
        const fetchCalls = [];
        let fetchHandler = async () => ({{ ok: false, status: 500, json: async () => ({{}}) }});

        const sandbox = {{
          console: {{ log() {{}}, warn() {{}}, error() {{}} }},
          localStorage: {{ getItem() {{ return null; }}, setItem() {{}}, removeItem() {{}} }},
          document: {{
            getElementById: (id) => elements[id] || makeEl(id),
            querySelectorAll: (sel) => sel.includes('input[name="format"]:checked') ? [{{ value: 'json' }}] : [],
            addEventListener() {{}},
            createElement: () => makeEl('_tmp'),
          }},
          window: {{ addEventListener() {{}} }},
          fetch: (url, opts) => {{
            fetchCalls.push({{ url, opts }});
            return fetchHandler(url, opts);
          }},
          setTimeout: (fn, ms) => {{ pendingTimers.push(fn); return pendingTimers.length; }},
          clearTimeout: () => {{}},
          setInterval: () => 1,
          clearInterval: () => {{}},
          alert: (m) => {{ throw new Error('Unexpected alert: ' + m); }},
        }};

        vm.runInNewContext(
          code + '; globalThis.__exports = {{ runCalculatorSimulation, handleRunBenchmark, setCurrentParams: (p, b) => {{ currentPayloadKb = p; currentBwMbps = b; }} }};',
          sandbox
        );

        const api = sandbox.__exports;
        api.setCurrentParams(100, 100);

        // 1. Verify one-way propagation latency (rtt_ms=1 -> 101 shifts immediate preview by +50.00 ms)
        elements['calc-rtt-select'].value = '1';
        api.runCalculatorSimulation(false, false);
        const e2eRtt1 = parseFloat(elements['calc-val-json'].textContent);

        elements['calc-rtt-select'].value = '101';
        api.runCalculatorSimulation(false, false);
        const e2eRtt101 = parseFloat(elements['calc-val-json'].textContent);

        // 2. Out-of-order async fetch: req1 resolves AFTER req2 -> stale req1 must be ignored
        let resolvers = [];
        fetchHandler = (url) => new Promise((resolve) => resolvers.push({{ url, resolve }}));

        elements['calc-rtt-select'].value = '15';
        api.runCalculatorSimulation(false, false);
        const timerReq1 = pendingTimers.pop();
        timerReq1();

        elements['calc-rtt-select'].value = '50';
        api.runCalculatorSimulation(false, false);
        const timerReq2 = pendingTimers.pop();
        timerReq2();

        // Execute microtasks via async wrapper
        (async () => {{
          const mkPayload = (rec, zoneLabel, e2eJson, bbeMp) => ({{
            ok: true,
            status: 200,
            json: async () => ({{
              status: 'ok',
              zone: 'ZONE_3',
              zone_label: zoneLabel,
              zone_desc: 'desc ' + zoneLabel,
              regime_label: 'Network-Bound',
              best_performance_format: rec,
              recommended_format: rec,
              best_gain_pct: 42.0,
              formats: {{
                json: {{ name: 'JSON (Baseline)', wire_bytes: 100000, reduction_pct: 0, cpu_proc_ms: 1.0, net_time_ms: e2eJson - 1.0, e2e_ms: e2eJson, gain_pct: 0 }},
                json_gzip: {{ name: 'JSON + GZIP', wire_bytes: 30000, reduction_pct: 70.0, cpu_proc_ms: 3.0, net_time_ms: e2eJson - 4.0, e2e_ms: e2eJson - 1.0, gain_pct: 10 }},
                messagepack: {{ name: 'MessagePack (Binary)', wire_bytes: 75000, reduction_pct: 25.0, cpu_proc_ms: 1.5, net_time_ms: e2eJson - 10.0, e2e_ms: e2eJson - 8.5, gain_pct: 42 }},
              }},
              breakeven: {{ bbe_json_vs_mp_mbps: bbeMp, bbe_json_vs_gzip_mbps: 55.5 }},
            }})
          }});

          // Resolve req2 FIRST (newer) with distinct marker values
          resolvers[1].resolve(mkPayload('messagepack', 'ZONE 3: NEWER', 99.0, 222.2));
          await new Promise(r => setTimeout(r, 0));

          // Now resolve stale req1 LATER with old marker values
          resolvers[0].resolve(mkPayload('json', 'ZONE 1: STALE', 12.0, 11.1));
          await new Promise(r => setTimeout(r, 0));

          const afterOutOfOrder = {{
            zoneText: elements['calc-zone-badge'].textContent,
            recText: elements['calc-rec-format'].textContent,
            jsonVal: elements['calc-val-json'].textContent,
            bbeMp: elements['calc-bbe-mp'].textContent,
          }};

          // 3. Fetch failure fallback preserves client-side calculation
          fetchHandler = async () => {{ throw new Error('Simulated network failure'); }};
          elements['calc-rtt-select'].value = '150';
          api.runCalculatorSimulation(false, false);
          const fallbackPreview = elements['calc-val-json'].textContent;
          const timerErr = pendingTimers.pop();
          await timerErr();
          const afterError = elements['calc-val-json'].textContent;

          // 4. Zero warmup preservation in handleRunBenchmark
          let runBody = null;
          fetchHandler = async (_url, opts) => {{
            runBody = JSON.parse(opts.body);
            return {{ ok: true, status: 200, json: async () => ({{ status: 'started' }}) }};
          }};
          elements['warmup-count'].value = '0';
          await api.handleRunBenchmark();

          console.log(JSON.stringify({{
            e2eDelta: Number((e2eRtt101 - e2eRtt1).toFixed(2)),
            afterOutOfOrder,
            fallbackPreview,
            afterError,
            warmupRunsSent: runBody ? runBody.warmup_runs : null,
          }}));
        }})();
        """
        out = _run_node(js_harness)
        assert out["e2eDelta"] == pytest.approx(50.0, abs=0.02)
        assert out["afterOutOfOrder"]["zoneText"] == "ZONE 3: NEWER"
        assert out["afterOutOfOrder"]["recText"] == "MessagePack (Binary)"
        assert out["afterOutOfOrder"]["jsonVal"] == "99.00 ms"
        assert out["afterOutOfOrder"]["bbeMp"] == "222.2 Mbps"
        assert out["fallbackPreview"] == out["afterError"] and "ms" in out["afterError"]
        assert out["warmupRunsSent"] == 0


class TestDecisionCalculateEdgeCases:
    def test_non_finite_query_params_rejected_422(self, client):
        assert client.get("/api/decision/calculate?payload_kb=nan").status_code == 422
        assert client.get("/api/decision/calculate?bandwidth_mbps=inf").status_code == 422
        assert client.get("/api/decision/calculate?rtt_ms=-inf").status_code == 422

    def test_non_positive_size_diff_returns_none_when_slower(self, client, monkeypatch):
        def fake_probe(payload_kb: float, structure: str = "nested"):
            return {
                "s_json": 1000,
                "s_mp": 1100,   # larger than JSON and slower -> no crossover
                "s_gzip": 1000, # equal to JSON -> no crossover
                "t_ser_j": 0.5,
                "t_deser_j": 0.5,
                "t_ser_mp": 0.8,
                "t_deser_mp": 0.8,
                "t_comp_g": 1.0,
                "t_decomp_g": 0.5,
            }

        monkeypatch.setattr("src.analysis.empirical_probe.measure_empirical_profile", fake_probe)
        resp = client.get("/api/decision/calculate?payload_kb=100&bandwidth_mbps=50&rtt_ms=15")
        assert resp.status_code == 200
        be = resp.json()["breakeven"]
        assert be["bbe_json_vs_mp_mbps"] is None
        assert be["bbe_json_vs_gzip_mbps"] is None

    def test_larger_but_faster_alternative_returns_1_6_mbps(self, client, monkeypatch):
        def fake_probe(payload_kb: float, structure: str = "nested"):
            return {
                "s_json": 1000,
                "s_mp": 1200,   # size_delta = -200 B
                "s_gzip": 500,  # size_delta = +500 B
                "t_ser_j": 1.2,
                "t_deser_j": 0.8,  # total = 2.0 ms
                "t_ser_mp": 0.6,
                "t_deser_mp": 0.4, # total = 1.0 ms -> time_delta = -1.0 ms -> 1.6 Mbps
                "t_comp_g": 1.0,
                "t_decomp_g": 1.0, # total extra = 2.0 ms -> 500B / 0.002s * 8 / 1e6 = 2.0 Mbps
            }

        monkeypatch.setattr("src.analysis.empirical_probe.measure_empirical_profile", fake_probe)
        resp = client.get("/api/decision/calculate?payload_kb=100&bandwidth_mbps=50&rtt_ms=15")
        assert resp.status_code == 200
        be = resp.json()["breakeven"]
        assert be["bbe_json_vs_mp_mbps"] == pytest.approx(1.6, rel=1e-6)
        assert be["bbe_json_vs_gzip_mbps"] == pytest.approx(2.0, rel=1e-6)

    def test_dashboard_js_displays_case_b_and_unavailable_breakeven_correctly(self):
        script_path = Path(__file__).resolve().parent.parent / "dashboard" / "script.js"
        js_code = script_path.read_text(encoding="utf-8")
        # Extract and test the exact formatBreakEvenLabel rule and server null handling
        assert "formatBreakEvenLabel" in js_code
        node_test = f"""
        const fs = require('fs');
        const vm = require('vm');
        const code = fs.readFileSync({json.dumps(str(script_path))}, 'utf8');
        const m = code.match(/const formatBreakEvenLabel = \\(sizeDeltaBytes, procDeltaMs\\) => \\{{[\\s\\S]*?\\n  \\}};/);
        if (!m) throw new Error('formatBreakEvenLabel not found');
        const sandbox = {{ Number, console }};
        vm.runInNewContext(m[0].replace('const formatBreakEvenLabel', 'var formatBreakEvenLabel'), sandbox);
        const fn = sandbox.formatBreakEvenLabel;
        console.log(JSON.stringify({{
          caseA: fn(200, 1.0),
          caseB: fn(-200, -1.0),
          sameSize: fn(0, 1.0),
          sameTime: fn(200, 0),
          smallerFaster: fn(200, -1.0),
          largerSlower: fn(-200, 1.0),
          nonFinite: fn(NaN, 1.0),
        }}));
        """
        out = _run_node(node_test)
        assert out["caseA"] == "1.6 Mbps"
        assert out["caseB"] == "1.6 Mbps"
        assert out["sameSize"] == "N/A"
        assert out["sameTime"] == "N/A"
        assert out["smallerFaster"] == "Always faster (lower proc & wire size)"
        assert out["largerSlower"] == "N/A"
        assert out["nonFinite"] == "N/A"


class TestAuditRegressions:
    def test_file_serving_rejects_traversal_identifiers(self):
        from fastapi import HTTPException

        from src.api.routes import _validate_safe_identifier

        for bad in ("..", "../secret", "..\\secret", "a/b", "a\\b", " "):
            with pytest.raises(HTTPException) as exc:
                _validate_safe_identifier(bad)
            assert exc.value.status_code == 400

        with TestClient(app) as client:
            for url in (
                "/api/tables/download/..%5C..%5Cconfig",
                "/api/tables/view/..%5C..%5Cconfig",
                "/api/research/results/..%5C..%5Cconfig",
                "/api/tables/download/foo..bar",
            ):
                resp = client.get(url)
                assert resp.status_code == 400

    def test_post_data_messagepack_no_double_deserialization(self, monkeypatch):
        import msgpack

        from src.serialization import get_serializer

        ser = get_serializer("messagepack")
        calls = 0
        orig_deser = ser.deserialize

        def counted_deser(payload: bytes):
            nonlocal calls
            calls += 1
            return orig_deser(payload)

        monkeypatch.setattr(ser, "deserialize", counted_deser)
        packed = msgpack.packb({"hello": "world", "n": 42})
        with TestClient(app) as client:
            resp = client.post(
                "/data",
                content=packed,
                headers={"X-Serializer-Format": "messagepack"},
            )
        assert resp.status_code == 200
        assert calls == 1

    def test_latex_archive_includes_nested_plots(self, tmp_path):
        import io
        import zipfile

        from src.analysis.latex_report import build_latex_archive_zip

        plots_dir = tmp_path / "plots"
        (plots_dir / "performance").mkdir(parents=True)
        (plots_dir / "performance" / "chart5_e2e_latency_vs_net_latency.png").write_bytes(b"PNG")
        tables_dir = tmp_path / "tables"
        tables_dir.mkdir(parents=True)

        raw_zip = build_latex_archive_zip(tables_dir=tables_dir, plots_dir=plots_dir)
        with zipfile.ZipFile(io.BytesIO(raw_zip)) as zf:
            names = zf.namelist()
        assert "plots/performance/chart5_e2e_latency_vs_net_latency.png" in names

    def test_export_results_zip_includes_nested_raw_csv(self, tmp_path, monkeypatch):
        import io
        import zipfile

        import src.api.routes as routes_mod

        fake_root = tmp_path / "code"
        raw_dir = fake_root / "data" / "results" / "raw"
        raw_dir.mkdir(parents=True)
        (raw_dir / "sample_run.csv").write_text("col\n1\n", encoding="utf-8")
        monkeypatch.setattr(routes_mod, "_CODE_ROOT", fake_root)

        with TestClient(app) as client:
            resp = client.get("/api/results/export")
        assert resp.status_code == 200
        with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
            assert "raw_records/sample_run.csv" in zf.namelist()

    def test_decision_calculate_regime_uses_abs_magnitudes(self):
        # High bandwidth where msgpack is faster on CPU than json (negative cpu_cost) and tiny net_saved
        with TestClient(app) as client:
            resp = client.get("/api/decision/calculate?payload_kb=10&bandwidth_mbps=1000&rtt_ms=2&structure=flat")
        assert resp.status_code == 200
        data = resp.json()
        best_fmt = data["best_performance_format"]
        if best_fmt != "json":
            net_saved = abs(data["formats"]["json"]["net_time_ms"] - data["formats"][best_fmt]["net_time_ms"])
            cpu_cost = abs(data["formats"][best_fmt]["cpu_proc_ms"] - data["formats"]["json"]["cpu_proc_ms"])
            if cpu_cost > net_saved * 2.0:
                assert data["regime"] == "CPU_BOUND"

    def test_workload_dataset_preview_uses_custom_uploaded_data(self):
        from src.data.workloads import _CUSTOM_WORKLOAD_DATA, _WORKLOAD_INDEX

        custom_name = "custom_audit_preview_01"
        try:
            with TestClient(app) as client:
                up = client.post(
                    "/api/workloads/upload",
                    json={
                        "filename": "audit_preview_01.json",
                        "data": [{"audit_marker": "unique_custom_payload_xyz"}],
                    },
                )
                assert up.status_code == 200
                w_name = up.json()["workload"]["name"]
                custom_name = w_name
                prev = client.get(f"/api/workloads/{w_name}/dataset")
                assert prev.status_code == 200
                assert "unique_custom_payload_xyz" in prev.json()["preview_json"]
        finally:
            _CUSTOM_WORKLOAD_DATA.pop(custom_name, None)
            _WORKLOAD_INDEX.pop(custom_name, None)

    def test_memory_profile_rejects_out_of_bounds_payload_kb(self):
        with TestClient(app) as client:
            for endpoint in (
                "/api/benchmark/memory-profile?payload_kb=0",
                "/api/benchmark/memory-profile?payload_kb=-5",
                "/api/benchmark/memory-profile/export/csv?payload_kb=0",
                "/api/benchmark/memory-profile?payload_kb=99999",
            ):
                resp = client.get(endpoint)
                assert resp.status_code == 422

    def test_decision_radar_accepts_structure_parameter(self):
        with TestClient(app) as client:
            r_flat = client.get("/api/decision/radar?payload_kb=50&bandwidth_mbps=50&rtt_ms=10&structure=flat")
            r_text = client.get("/api/decision/radar?payload_kb=50&bandwidth_mbps=50&rtt_ms=10&structure=text_heavy")
        assert r_flat.status_code == 200
        assert r_text.status_code == 200
        assert r_flat.json()["radar"]["datasets"] != r_text.json()["radar"]["datasets"]

    def test_dashboard_js_clear_logs_has_no_stale_handler(self):
        js_path = Path(__file__).resolve().parent.parent / "dashboard" / "script.js"
        js_code = js_path.read_text(encoding="utf-8")
        assert "getInitialPipelineSteps" not in js_code
        assert "live-terminal-body" not in js_code
        assert js_code.count("btn-clear-logs") == 1

    def test_dashboard_js_charts_winner_and_xss_escaping(self):
        js_path = Path(__file__).resolve().parent.parent / "dashboard" / "script.js"
        js_code = js_path.read_text(encoding="utf-8")
        # M-09: compression/decompression times included in chart series
        assert "(metrics[f]?.t_comp_ms || 0)" in js_code
        assert "(metrics[f]?.t_decomp_ms || 0)" in js_code
        # M-10: winner-row compares both format key and display label
        assert "labelNorm === recNorm" in js_code
        # M-11: dynamic filename/error/recommendation strings escaped in innerHTML
        assert "escapeHtml(w.filename)" in js_code
        assert "escapeHtml(err.message)" in js_code
        assert "escapeHtml(data.analysis.recommendation)" in js_code
        assert "escapeHtml(res.comparison.recommendation)" in js_code

    def test_receive_data_rejects_oversized_and_gzip_bomb(self, monkeypatch):
        import gzip
        import src.api.routes as routes_mod

        monkeypatch.setattr(routes_mod, "MAX_UPLOAD_BYTES", 1024)
        monkeypatch.setattr(routes_mod, "MAX_DECOMPRESSED_BYTES", 2048)

        with TestClient(app) as client:
            r_big = client.post(
                "/data",
                content=b"{" + b"a" * 1500 + b"}",
                headers={"X-Serializer-Format": "json"},
            )
            assert r_big.status_code == 413

            bomb = gzip.compress(b'{"k":"' + b"x" * 4000 + b'"}')
            assert len(bomb) < 1024
            r_bomb = client.post(
                "/data",
                content=bomb,
                headers={"X-Serializer-Format": "json_gzip"},
            )
            assert r_bomb.status_code == 413

    def test_upload_workload_rejects_oversized_body(self, monkeypatch):
        import src.api.routes as routes_mod

        monkeypatch.setattr(routes_mod, "MAX_UPLOAD_BYTES", 512)
        with TestClient(app) as client:
            resp = client.post(
                "/api/workloads/upload",
                json={"filename": "big.json", "data": {"s": "a" * 1000}},
            )
            assert resp.status_code == 413

    def test_decision_calculate_cpu_speedup_does_not_claim_overhead(self):
        with TestClient(app) as client:
            resp = client.get(
                "/api/decision/calculate?payload_kb=10&bandwidth_mbps=1000&rtt_ms=2&structure=flat"
            )
        assert resp.status_code == 200
        data = resp.json()
        if data["regime"] == "CPU_BOUND":
            best_fmt = data["best_performance_format"]
            cpu_cost = data["formats"][best_fmt]["cpu_proc_ms"] - data["formats"]["json"]["cpu_proc_ms"]
            if cpu_cost <= 0:
                assert "overhead dominates" not in data["regime_desc"]


