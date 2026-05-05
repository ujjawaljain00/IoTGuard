# IoTGuard Sandbox Test Environment

This is a **completely isolated** testing environment. It does **not** modify any main system files, databases, or configurations.

---

## Folder Structure

```
sandbox_tests/
├── config/                  ← Docker service configuration files
│   └── mosquitto.conf       ← MQTT broker config
│
├── scripts/                 ← All test scripts (isolated)
│   ├── run_all_tests.py     ← MASTER: Run all phases at once
│   ├── verify_docker_lab.py ← Phase A: Check Docker containers are live
│   ├── seed_sandbox.py      ← Phase B: Populate 100 devices into sandbox DB
│   ├── audit_identification.py  ← Accuracy audit of device_type classification
│   ├── run_ml_analysis.py   ← Run Isolation Forest on sandbox devices
│   └── generate_report.py  ← Compile all results into a Markdown report
│
├── data/                    ← Isolated SQLite DB (auto-created)
│   └── sandbox_test.db      ← ISOLATED DB — main system DB untouched
│
├── results/                 ← Raw JSON results from each phase (auto-created)
│   ├── phase_a_connectivity.json
│   ├── identification_audit.json
│   └── ml_analysis.json
│
├── reports/                 ← Final human-readable Markdown reports (auto-created)
│   └── test_session_[DATE].md
│
└── docker-compose.sandbox.yml  ← Live Docker lab (Phase A only)
```

---

## Quick Start

### Option A: Full Automated Run (Recommended)
```powershell
cd d:\college\iotguard\sandbox_tests\scripts
python run_all_tests.py
```
This runs all phases in sequence and generates a report.

### Option B: Run Individual Phases

**Phase A — Docker Live Lab:**
```powershell
# 1. Start containers
cd d:\college\iotguard\sandbox_tests
docker-compose -f docker-compose.sandbox.yml up -d

# 2. Verify connectivity
cd scripts
python verify_docker_lab.py
```

**Phase B — High-Density Seeded Lab:**
```powershell
cd d:\college\iotguard\sandbox_tests\scripts
python seed_sandbox.py 100          # Seed 100 devices into sandbox DB
python audit_identification.py     # Check classification accuracy
python run_ml_analysis.py          # Run ML scoring
python generate_report.py          # Compile final report
```

---

## Isolation Guarantee

| Resource | Path | Affected by Tests? |
|---|---|---|
| Main DB | `backend/data/iotguard.db` | **NO** |
| Sandbox DB | `sandbox_tests/data/sandbox_test.db` | Yes (isolated) |
| ML Model | `backend/ml_models/isolation_forest.joblib` | **Read-only** |
| Main backend | `backend/` | **NO** |

---

## Output

After a full run, find your report at:
```
sandbox_tests/reports/test_session_[YYYY-MM-DD_HH-MM].md
```
