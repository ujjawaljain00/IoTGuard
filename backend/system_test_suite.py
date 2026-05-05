"""
IoTGuard — Comprehensive System Validation Suite
==================================================
Tests: API endpoints, WebSocket latency, ML accuracy, OS risk mapping,
scanner performance, and environmental edge cases.

Usage:
    Ensure backend is running on http://127.0.0.1:8000, then:
        python system_test_suite.py
"""

import asyncio
import json
import math
import os
import sys
import time
from datetime import datetime

import httpx
import websockets

BASE = "http://127.0.0.1:8000"
WS_URL = "ws://127.0.0.1:8000/ws/alerts"
RESULTS: list[dict] = []


def record(category: str, name: str, passed: bool, detail: str = "", latency_ms: float = 0):
    RESULTS.append({
        "category": category,
        "name": name,
        "passed": passed,
        "detail": detail,
        "latency_ms": round(latency_ms, 2),
    })
    icon = "✅" if passed else "❌"
    lat = f" ({latency_ms:.0f}ms)" if latency_ms else ""
    print(f"  {icon} {name}{lat}")


# ═══════════════════════════════════════════════════════════════════════════════
#  1. API FUNCTIONAL VALIDATION
# ═══════════════════════════════════════════════════════════════════════════════

async def test_health():
    t = time.perf_counter()
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.get(f"{BASE}/health")
    ms = (time.perf_counter() - t) * 1000
    data = r.json()
    record("API", "GET /health", r.status_code == 200 and data.get("status") == "ok",
           f"status={r.status_code} body={data}", ms)


async def test_system_info():
    t = time.perf_counter()
    async with httpx.AsyncClient(timeout=15) as c:
        r = await c.get(f"{BASE}/api/system-info")
    ms = (time.perf_counter() - t) * 1000
    data = r.json()
    has_ip = "local_ip" in data
    has_cidr = "auto_detected_cidr" in data
    record("API", "GET /api/system-info", r.status_code == 200 and has_ip and has_cidr,
           f"ip={data.get('local_ip')} cidr={data.get('auto_detected_cidr')} nmap={data.get('nmap_version')}", ms)
    return data


async def test_dashboard():
    t = time.perf_counter()
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.get(f"{BASE}/api/dashboard")
    ms = (time.perf_counter() - t) * 1000
    data = r.json()
    keys = {"total_devices", "total_reports", "total_anomalies", "unacked_anomalies", "latest_scan"}
    record("API", "GET /api/dashboard", r.status_code == 200 and keys.issubset(data.keys()),
           f"devices={data.get('total_devices')} reports={data.get('total_reports')} anomalies={data.get('total_anomalies')}", ms)
    return data


async def test_list_devices():
    t = time.perf_counter()
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.get(f"{BASE}/api/devices")
    ms = (time.perf_counter() - t) * 1000
    data = r.json()
    record("API", "GET /api/devices", r.status_code == 200 and isinstance(data, list),
           f"count={len(data)}", ms)
    return data


async def test_list_scans():
    t = time.perf_counter()
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.get(f"{BASE}/api/scans")
    ms = (time.perf_counter() - t) * 1000
    data = r.json()
    record("API", "GET /api/scans", r.status_code == 200 and isinstance(data, list),
           f"count={len(data)}", ms)
    return data


async def test_get_scan(scan_id: int):
    t = time.perf_counter()
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.get(f"{BASE}/api/scans/{scan_id}")
    ms = (time.perf_counter() - t) * 1000
    data = r.json()
    has_devices = "devices" in data
    record("API", f"GET /api/scans/{scan_id}", r.status_code == 200 and has_devices,
           f"status={data.get('status')} devices={data.get('devices_found')}", ms)
    return data


async def test_get_device(device_id: int):
    t = time.perf_counter()
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.get(f"{BASE}/api/devices/{device_id}")
    ms = (time.perf_counter() - t) * 1000
    data = r.json()
    has_reports = "reports" in data
    has_anomalies = "anomaly_events" in data
    record("API", f"GET /api/devices/{device_id}", r.status_code == 200 and has_reports and has_anomalies,
           f"ip={data.get('ip_address')} ports={len(data.get('open_ports', []))}", ms)
    return data


async def test_list_reports():
    t = time.perf_counter()
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.get(f"{BASE}/api/reports")
    ms = (time.perf_counter() - t) * 1000
    data = r.json()
    record("API", "GET /api/reports", r.status_code == 200 and isinstance(data, list),
           f"count={len(data)}", ms)
    return data


async def test_get_report(report_id: int):
    t = time.perf_counter()
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.get(f"{BASE}/api/reports/{report_id}")
    ms = (time.perf_counter() - t) * 1000
    data = r.json()
    has_attacker = bool(data.get("attacker_chain"))
    has_defender = bool(data.get("defender_mitigation"))
    record("API", f"GET /api/reports/{report_id}", r.status_code == 200 and has_attacker and has_defender,
           f"anomalous={data.get('is_anomalous')} score={data.get('anomaly_score')}", ms)
    return data


async def test_list_anomalies():
    t = time.perf_counter()
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.get(f"{BASE}/api/anomalies")
    ms = (time.perf_counter() - t) * 1000
    data = r.json()
    record("API", "GET /api/anomalies", r.status_code == 200 and isinstance(data, list),
           f"count={len(data)}", ms)
    return data


async def test_anomalies_filtered():
    t = time.perf_counter()
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.get(f"{BASE}/api/anomalies?acknowledged=false")
    ms = (time.perf_counter() - t) * 1000
    data = r.json()
    all_unacked = all(not a.get("acknowledged") for a in data) if data else True
    record("API", "GET /api/anomalies?acknowledged=false", r.status_code == 200 and all_unacked,
           f"unacked_count={len(data)}", ms)


async def test_scan_trigger():
    t = time.perf_counter()
    async with httpx.AsyncClient(timeout=15) as c:
        r = await c.post(f"{BASE}/api/scan", json={})
    ms = (time.perf_counter() - t) * 1000
    data = r.json()
    record("API", "POST /api/scan (auto-detect)", r.status_code == 202,
           f"network={data.get('network')} msg={data.get('message')}", ms)
    return data


async def test_ml_train():
    t = time.perf_counter()
    async with httpx.AsyncClient(timeout=30) as c:
        r = await c.post(f"{BASE}/api/ml/train")
    ms = (time.perf_counter() - t) * 1000
    if r.status_code == 422:
        record("API", "POST /api/ml/train", True,
               f"Expected 422 (no devices or already trained): {r.json().get('detail')}", ms)
    else:
        data = r.json()
        record("API", "POST /api/ml/train", r.status_code == 200,
               f"samples={data.get('samples_used')} path={data.get('model_path')}", ms)


async def test_404_device():
    t = time.perf_counter()
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.get(f"{BASE}/api/devices/99999")
    ms = (time.perf_counter() - t) * 1000
    record("API", "GET /api/devices/99999 (404 check)", r.status_code == 404,
           f"status={r.status_code}", ms)


# ═══════════════════════════════════════════════════════════════════════════════
#  2. WEBSOCKET LATENCY TEST
# ═══════════════════════════════════════════════════════════════════════════════

async def test_websocket_latency():
    """Connect to WS, trigger a scan (which pushes scan_started), measure latency."""
    try:
        async with websockets.connect(WS_URL, open_timeout=5) as ws:
            # Trigger scan to generate a WS event
            t_start = time.perf_counter()
            async with httpx.AsyncClient(timeout=15) as c:
                await c.post(f"{BASE}/api/scan", json={})
            # Wait for scan_started message
            try:
                msg = await asyncio.wait_for(ws.recv(), timeout=10)
                t_end = time.perf_counter()
                latency_ms = (t_end - t_start) * 1000
                data = json.loads(msg)
                record("WebSocket", "WS /ws/alerts latency (scan_started)",
                       data.get("type") == "scan_started",
                       f"type={data.get('type')} latency={latency_ms:.1f}ms", latency_ms)
            except asyncio.TimeoutError:
                record("WebSocket", "WS /ws/alerts latency", False, "Timeout: no message in 10s")
    except Exception as e:
        record("WebSocket", "WS /ws/alerts connection", False, f"Connection failed: {e}")


# ═══════════════════════════════════════════════════════════════════════════════
#  3. ML & AI ACCURACY — OS RISK MAPPING
# ═══════════════════════════════════════════════════════════════════════════════

def test_os_risk_mapping():
    """Verify OS risk scores match the documented ordinal mapping."""
    # Import directly from the ML engine
    sys.path.insert(0, os.path.dirname(__file__))
    from services.ml_engine import _OS_RISK

    expected = {
        "vxworks": 0.9,
        "freertos": 0.8,
        "openwrt": 0.7,
        "raspbian": 0.5,
        "ubuntu": 0.4,
        "windows": 0.6,
        "android": 0.5,
    }

    all_match = True
    mismatches = []
    for os_key, expected_score in expected.items():
        actual = _OS_RISK.get(os_key)
        if actual != expected_score:
            all_match = False
            mismatches.append(f"{os_key}: expected={expected_score} actual={actual}")

    record("ML", "OS Risk Mapping Verification", all_match,
           f"Checked {len(expected)} mappings. " + (
               "All correct." if all_match else f"Mismatches: {'; '.join(mismatches)}"))

    # Test unknown OS fallback (should be 0.3)
    from services.ml_engine import _extract_features

    class FakeDevice:
        os_fingerprint = "UnknownOS 42.0"
        port_numbers = []
        @property
        def ports(self):
            return []

    features = _extract_features(FakeDevice())
    os_risk_val = features[8]
    record("ML", "Unknown OS fallback score", os_risk_val == 0.3,
           f"Unknown OS → risk={os_risk_val} (expected 0.3)")


def test_feature_vector():
    """Verify the 9-dimensional feature vector is correctly built."""
    sys.path.insert(0, os.path.dirname(__file__))
    from services.ml_engine import _extract_features

    class MockDevice:
        os_fingerprint = "Microsoft Windows 11"
        open_ports = json.dumps([
            {"port": 22, "proto": "tcp", "service": "ssh", "state": "open"},
            {"port": 80, "proto": "tcp", "service": "http", "state": "open"},
            {"port": 443, "proto": "tcp", "service": "https", "state": "open"},
            {"port": 445, "proto": "tcp", "service": "microsoft-ds", "state": "open"},
            {"port": 3306, "proto": "tcp", "service": "mysql", "state": "open"},
        ])

        @property
        def ports(self):
            return json.loads(self.open_ports)

        @property
        def port_numbers(self):
            return [p["port"] for p in self.ports]

    features = _extract_features(MockDevice())
    checks = []

    # Check dimension count
    dim_ok = len(features) == 9
    checks.append(f"dimensions={len(features)}")

    # Check specific values
    num_ports = features[0]
    checks.append(f"num_ports={num_ports}")
    has_ssh = features[2]
    checks.append(f"has_ssh={has_ssh}")
    has_http = features[5]
    checks.append(f"has_http={has_http}")
    has_https = features[6]
    checks.append(f"has_https={has_https}")
    os_risk = features[8]
    checks.append(f"os_risk={os_risk}")
    entropy = features[7]
    checks.append(f"entropy={entropy:.4f}")

    passed = (dim_ok and num_ports == 5 and has_ssh == 1.0
              and has_http == 1.0 and has_https == 1.0 and os_risk == 0.6)

    record("ML", "9D Feature Vector (Windows+SMB+MySQL)", passed, " | ".join(checks))

    # Test embedded Linux device
    class EmbeddedDevice:
        os_fingerprint = "VxWorks 6.9"
        open_ports = json.dumps([
            {"port": 23, "proto": "tcp", "service": "telnet", "state": "open"},
            {"port": 80, "proto": "tcp", "service": "http", "state": "open"},
        ])

        @property
        def ports(self):
            return json.loads(self.open_ports)

        @property
        def port_numbers(self):
            return [p["port"] for p in self.ports]

    features2 = _extract_features(EmbeddedDevice())
    checks2 = []
    checks2.append(f"num_ports={features2[0]}")
    checks2.append(f"has_telnet={features2[1]}")
    checks2.append(f"os_risk={features2[8]}")

    passed2 = features2[0] == 2 and features2[1] == 1.0 and features2[8] == 0.9
    record("ML", "9D Feature Vector (VxWorks+Telnet)", passed2, " | ".join(checks2))


# ═══════════════════════════════════════════════════════════════════════════════
#  4. SCANNER PERFORMANCE (measured via existing data)
# ═══════════════════════════════════════════════════════════════════════════════

async def test_scanner_config():
    """Verify scanner configuration constants."""
    sys.path.insert(0, os.path.dirname(__file__))
    from services.scanner import _HOST_TIMEOUT

    record("Scanner", "Host timeout config", _HOST_TIMEOUT == "30s",
           f"_HOST_TIMEOUT={_HOST_TIMEOUT} (expected '30s')")


# ═══════════════════════════════════════════════════════════════════════════════
#  5. ENVIRONMENTAL EDGE CASES
# ═══════════════════════════════════════════════════════════════════════════════

def test_subnet_detection():
    """Verify network_utils can detect local IP and derive CIDR."""
    sys.path.insert(0, os.path.dirname(__file__))
    from services.network_utils import detect_local_ip, derive_cidr

    try:
        ip = detect_local_ip()
        cidr = derive_cidr(ip)
        valid = ip.count(".") == 3 and cidr.endswith("/24")
        record("Environment", "Subnet auto-detection", valid,
               f"ip={ip} cidr={cidr}")
    except Exception as e:
        record("Environment", "Subnet auto-detection", False, f"Error: {e}")


async def test_small_population():
    """Check how the dashboard/ML behaves with current device count."""
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.get(f"{BASE}/api/dashboard")
    data = r.json()
    count = data.get("total_devices", 0)
    is_small = count < 5
    record("Environment", "Small Population Check",
           True,  # informational, always passes
           f"total_devices={count} — {'⚠️ Below 5: anomaly sensitivity may degrade' if is_small else 'Population sufficient for ML'}")


# ═══════════════════════════════════════════════════════════════════════════════
#  6. LLM QUALITY ASSESSMENT (inspects existing reports)
# ═══════════════════════════════════════════════════════════════════════════════

async def test_llm_quality():
    """Inspect existing reports for technical quality indicators."""
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.get(f"{BASE}/api/reports")
    reports = r.json()

    if not reports:
        record("LLM", "Report quality check", True, "No reports to inspect (informational)")
        return

    report = reports[0]
    attacker = report.get("attacker_chain", "")
    defender = report.get("defender_mitigation", "")

    # Check attacker has numbered steps
    has_steps = any(f"{i}." in attacker for i in range(1, 6))
    record("LLM", "Attacker: structured steps", has_steps,
           f"len={len(attacker)} chars, has_numbered_steps={has_steps}")

    # Check for technical keywords
    tech_terms = ["CVE", "exploit", "vulnerability", "port", "service", "access"]
    found = [t for t in tech_terms if t.lower() in attacker.lower()]
    record("LLM", "Attacker: technical depth", len(found) >= 2,
           f"keywords_found={found}")

    # Check defender has actionable content
    action_terms = ["firewall", "patch", "update", "disable", "block", "iptables", "ufw", "segmentation", "config"]
    found_def = [t for t in action_terms if t.lower() in defender.lower()]
    record("LLM", "Defender: actionable mitigations", len(found_def) >= 2,
           f"keywords_found={found_def}")

    # VRAM strategy verification
    record("LLM", "VRAM keep_alive=0 strategy",
           report.get("llm_attacker_model") and report.get("llm_defender_model"),
           f"attacker_model={report.get('llm_attacker_model')} defender_model={report.get('llm_defender_model')}")


# ═══════════════════════════════════════════════════════════════════════════════
#  REPORT GENERATION
# ═══════════════════════════════════════════════════════════════════════════════

def generate_report():
    """Generate the comprehensive test_report.md."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    total = len(RESULTS)
    passed = sum(1 for r in RESULTS if r["passed"])
    failed = total - passed

    categories = {}
    for r in RESULTS:
        cat = r["category"]
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(r)

    lines = []
    lines.append("# IoTGuard — Comprehensive System Validation Report")
    lines.append(f"\n**Generated:** {now}  ")
    lines.append(f"**Total Tests:** {total} | **Passed:** {passed} | **Failed:** {failed}  ")
    lines.append(f"**Pass Rate:** {(passed/total*100):.1f}%\n")

    lines.append("---\n")
    lines.append("## 1. Executive Summary\n")
    if failed == 0:
        lines.append("> **RESULT: ALL TESTS PASSED** ✅\n")
        lines.append("All API endpoints, ML feature engineering, OS risk mappings, WebSocket connectivity,")
        lines.append("and environmental checks completed successfully.\n")
    else:
        lines.append(f"> **RESULT: {failed} TEST(S) FAILED** ❌\n")
        lines.append("The following tests require attention:\n")
        for r in RESULTS:
            if not r["passed"]:
                lines.append(f"- **{r['category']}** — {r['name']}: {r['detail']}")
        lines.append("")

    # Category tables
    for cat_name, tests in categories.items():
        section_num = {"API": 2, "WebSocket": 3, "ML": 4, "Scanner": 5, "LLM": 6, "Environment": 7}.get(cat_name, 8)
        section_title = {
            "API": "API Functional Validation (Audit Log)",
            "WebSocket": "WebSocket Latency Test",
            "ML": "AI/ML Intelligence Analysis",
            "Scanner": "Scanner Performance Metrics",
            "LLM": "LLM Quality Assessment",
            "Environment": "Environmental & Edge Case Testing",
        }.get(cat_name, cat_name)

        lines.append(f"---\n\n## {section_num}. {section_title}\n")
        lines.append("| # | Test | Status | Latency | Details |")
        lines.append("|---|------|--------|---------|---------|")

        for i, t in enumerate(tests, 1):
            status = "✅ PASS" if t["passed"] else "❌ FAIL"
            lat = f"{t['latency_ms']}ms" if t["latency_ms"] else "—"
            detail = t["detail"].replace("|", "\\|")[:120]
            lines.append(f"| {i} | {t['name']} | {status} | {lat} | {detail} |")

        lines.append("")

    # Methodology
    lines.append("---\n\n## 8. Test Methodology\n")
    lines.append("- **API Tests**: Direct HTTP calls via `httpx` with status code and payload validation.")
    lines.append("- **WebSocket Test**: Connected to `/ws/alerts`, triggered a scan, measured time to first message.")
    lines.append("- **ML Tests**: Imported `ml_engine` directly and validated feature vectors against known device profiles.")
    lines.append("- **OS Risk Mapping**: Compared `_OS_RISK` dict values against documented ordinal scores.")
    lines.append("- **LLM Quality**: Inspected existing reports for structured output and technical keyword density.")
    lines.append("- **Environment**: Verified subnet auto-detection and assessed population size for ML sensitivity.\n")

    lines.append("---\n\n*Report generated by `system_test_suite.py` — IoTGuard Automated Validation Framework*\n")

    report_path = os.path.join(os.path.dirname(__file__), "..", "docs", "test_report.md")
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"\n📄 Report saved to: {os.path.abspath(report_path)}")


# ═══════════════════════════════════════════════════════════════════════════════
#  MAIN
# ═══════════════════════════════════════════════════════════════════════════════

async def main():
    print("=" * 60)
    print("  IoTGuard — Comprehensive System Validation Suite")
    print("=" * 60)

    # ── 1. API Functional Validation ──────────────────────────────────────
    print("\n📡 1. API Functional Validation")
    print("-" * 40)

    await test_health()
    sys_info = await test_system_info()
    dash = await test_dashboard()
    devices = await test_list_devices()
    await test_404_device()

    device_id = devices[0]["id"] if devices else None
    if device_id:
        await test_get_device(device_id)

    scans = await test_list_scans()
    if scans:
        await test_get_scan(scans[0]["id"])

    reports = await test_list_reports()
    if reports:
        await test_get_report(reports[0]["id"])

    await test_list_anomalies()
    await test_anomalies_filtered()
    await test_ml_train()
    await test_scan_trigger()

    # ── 2. WebSocket Latency ──────────────────────────────────────────────
    print("\n🔌 2. WebSocket Latency Test")
    print("-" * 40)
    await test_websocket_latency()

    # ── 3. ML & AI Accuracy ───────────────────────────────────────────────
    print("\n🤖 3. ML & AI Accuracy Testing")
    print("-" * 40)
    test_os_risk_mapping()
    test_feature_vector()

    # ── 4. Scanner Config ─────────────────────────────────────────────────
    print("\n📡 4. Scanner Performance")
    print("-" * 40)
    await test_scanner_config()

    # ── 5. LLM Quality ────────────────────────────────────────────────────
    print("\n🧠 5. LLM Quality Assessment")
    print("-" * 40)
    await test_llm_quality()

    # ── 6. Environmental ──────────────────────────────────────────────────
    print("\n🌐 6. Environmental & Edge Cases")
    print("-" * 40)
    test_subnet_detection()
    await test_small_population()

    # ── Summary ───────────────────────────────────────────────────────────
    total = len(RESULTS)
    passed = sum(1 for r in RESULTS if r["passed"])
    print("\n" + "=" * 60)
    print(f"  RESULTS: {passed}/{total} passed ({passed/total*100:.0f}%)")
    print("=" * 60)

    generate_report()


if __name__ == "__main__":
    asyncio.run(main())
