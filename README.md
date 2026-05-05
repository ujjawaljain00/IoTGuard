# IoTGuard — IoT Vulnerability Scanner Backend

> AI-powered local network scanner with ML anomaly detection and dual-LLM security analysis.

IoTGuard scans your local network for IoT devices, flags anomalies using an Isolation Forest ML model, and runs a dual-agent LLM pipeline (Attacker + Defender) to generate detailed security reports — all running **100% locally** on your machine.

---

## Table of Contents

- [Architecture Overview](#architecture-overview)
- [Prerequisites](#prerequisites)
- [Installation & Setup](#installation--setup)
- [Running the Server](#running-the-server)
- [API Reference](#api-reference)
- [Code Walkthrough](#code-walkthrough)
- [Configuration](#configuration)
- [Troubleshooting](#troubleshooting)

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                         FastAPI Server                              │
│                         (main.py)                                   │
│                                                                     │
│  ┌──────────────┐  ┌──────────────┐  ┌───────────────────────────┐ │
│  │  /api/scan    │  │  /api/ml/*   │  │  /api/analyze/{id}        │ │
│  │  /api/devices │  │  /api/reports│  │  /api/anomalies           │ │
│  │  /api/dashboard│ │              │  │  /ws/alerts               │ │
│  └──────┬───────┘  └──────┬───────┘  └──────────┬────────────────┘ │
│         │                 │                      │                  │
│  ┌──────▼───────┐  ┌──────▼───────┐  ┌──────────▼────────────────┐ │
│  │   Scanner    │  │  ML Engine   │  │     LLM Agents            │ │
│  │ (python-nmap)│  │ (IsolForest) │  │  (Ollama: Attacker +      │ │
│  │              │  │ (scikit-learn)│  │   Defender dual-agent)    │ │
│  └──────────────┘  └──────────────┘  └───────────────────────────┘ │
│                                                                     │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │              SQLite Database (via SQLAlchemy Async)           │   │
│  │         Devices │ AnomalyEvents │ Reports                    │   │
│  └──────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
```

### Pipeline Flow

1. **Scan** → Nmap scans the local network, discovers devices and open ports
2. **Store** → Devices are upserted into the SQLite database
3. **Train** → Isolation Forest ML model trains on the device population
4. **Analyze** → For each device:
   - ML engine scores the device for anomalies
   - **Attacker LLM** (red-team) generates a realistic attack chain
   - **Defender LLM** (blue-team) generates actionable mitigation steps
5. **Alert** → Anomalies are broadcast to connected clients via WebSocket

---

## Prerequisites

| Requirement | Version | Purpose |
|-------------|---------|---------|
| **Python** | 3.10+ | Runtime |
| **Nmap** | 7.x | Network scanning binary ([download](https://nmap.org/download)) |
| **Ollama** | Latest | Local LLM inference ([download](https://ollama.com)) |

### Installing Nmap

- **Windows**: Download the installer from [nmap.org/download](https://nmap.org/download). Make sure to add it to your PATH during installation.
- **Linux**: `sudo apt install nmap`
- **macOS**: `brew install nmap`

Verify: `nmap --version`

### Installing Ollama & Pulling Models

```bash
# Install Ollama from https://ollama.com

# Pull the two models used by IoTGuard:
ollama pull qwen2.5-coder:7b-instruct-q4_0   # Attacker agent (~4 GB)
ollama pull qwen2.5:3b                         # Defender agent (~2 GB)
```

> **VRAM Note**: IoTGuard uses `keep_alive=0` so models are unloaded from GPU immediately after each generation. This is critical for GPUs with ≤4 GB VRAM (e.g., RTX 3050 Ti). The two models run **sequentially**, never concurrently.

---

## Installation & Setup

```bash
# 1. Clone the repository
git clone <your-repo-url>
cd iotguard

# 2. Create a virtual environment
python -m venv venv

# 3. Activate it
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt
```

### Optional: Create a `.env` file

```env
# .env (optional — all values have defaults)
DEBUG=true
HOST=0.0.0.0
PORT=8000
OLLAMA_BASE_URL=http://localhost:11434
LLM_ATTACKER_MODEL=qwen2.5-coder:7b-instruct-q4_0
LLM_DEFENDER_MODEL=qwen2.5:3b
ML_CONTAMINATION=0.05
```

---

## Running the Server

```bash
# Make sure Ollama is running first:
ollama serve

# Start the IoTGuard backend:
python main.py
```

The API will be available at **http://localhost:8000**. Interactive docs are at:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## API Reference

### Overview

| Method | Endpoint | Description | Tag |
|--------|----------|-------------|-----|
| `GET` | `/health` | Health check | Meta |
| `POST` | `/api/scan` | Trigger network scan | Scanning |
| `GET` | `/api/devices` | List all devices | Devices |
| `GET` | `/api/devices/{id}` | Get device detail (with reports & anomalies) | Devices |
| `DELETE` | `/api/devices/{id}` | Delete a device and all related data | Devices |
| `POST` | `/api/ml/train` | Train the ML anomaly detector | ML |
| `POST` | `/api/analyze/{id}` | Run dual-LLM analysis on a device | Analysis |
| `GET` | `/api/reports` | List security reports | Reports |
| `GET` | `/api/reports/{id}` | Get a single report | Reports |
| `GET` | `/api/anomalies` | List anomaly events | Anomalies |
| `PATCH` | `/api/anomalies/{id}/acknowledge` | Mark anomaly as reviewed | Anomalies |
| `GET` | `/api/dashboard` | System overview statistics | Dashboard |
| `WS` | `/ws/alerts` | Real-time anomaly alerts | WebSocket |

---

### Scanning

#### `POST /api/scan` — Trigger network discovery

Scans the specified CIDR range using Nmap. Discovered devices are upserted into the database.

**Request Body:**
```json
{
  "network_cidr": "192.168.1.0/24",
  "timeout": 2,
  "max_hosts": 254
}
```

**Response (202 Accepted):**
```json
{
  "message": "Scan complete",
  "network": "192.168.1.0/24",
  "devices_found": 5
}
```

> **Note**: Nmap's `-O` flag (OS detection) requires **administrator/root** privileges. Run the server with elevated permissions for full scan results.

---

### Devices

#### `GET /api/devices` — List all devices

Returns all discovered devices, newest first.

**Response (200):**
```json
[
  {
    "id": 1,
    "ip_address": "192.168.1.100",
    "mac_address": "AA:BB:CC:DD:EE:FF",
    "hostname": "smart-camera",
    "os_fingerprint": "Linux 5.4",
    "open_ports": [
      {"port": 80, "proto": "tcp", "service": "http", "state": "open", "banner": null},
      {"port": 554, "proto": "tcp", "service": "rtsp", "state": "open", "banner": null}
    ],
    "discovered_at": "2026-04-18T10:00:00Z",
    "last_seen_at": "2026-04-18T15:00:00Z"
  }
]
```

#### `GET /api/devices/{device_id}` — Get device detail

Returns a single device with its full history of anomaly events and reports.

**Response (200):** Same as above, plus:
```json
{
  "...device fields...",
  "anomaly_events": [
    {"id": 1, "anomaly_score": -0.42, "description": "...", "acknowledged": false, "...": "..."}
  ],
  "reports": [
    {"id": 1, "attacker_chain": "...", "defender_mitigation": "...", "...": "..."}
  ]
}
```

#### `DELETE /api/devices/{device_id}` — Delete device

Deletes the device and all associated reports and anomaly events (CASCADE).

**Response:** `204 No Content`

---

### ML Engine

#### `POST /api/ml/train` — Train anomaly detector

Trains an Isolation Forest on all devices currently in the database. The model is saved to disk.

**Response (200):**
```json
{
  "message": "Model trained successfully",
  "samples_used": 12,
  "model_path": "./ml_models/isolation_forest.joblib"
}
```

---

### Analysis (Dual-LLM Pipeline)

#### `POST /api/analyze/{device_id}` — Run security analysis

Runs the full pipeline:
1. ML anomaly scoring
2. Attacker LLM → generates attack chain
3. Defender LLM → generates mitigation plan
4. Persists report to database

**Response (200):**
```json
{
  "device_id": 1,
  "ip_address": "192.168.1.100",
  "anomaly_score": -0.3421,
  "is_anomalous": true,
  "attacker_chain": "1. [Reconnaissance] Scan reveals RTSP on port 554...",
  "defender_mitigation": "1. [RTSP Hardening] Disable unauthenticated RTSP...",
  "report_id": 3
}
```

---

### Reports

#### `GET /api/reports` — List reports

Returns all security reports. Supports `?device_id=N` filter.

#### `GET /api/reports/{report_id}` — Get single report

Returns the full attacker chain and defender mitigation text.

---

### Anomalies

#### `GET /api/anomalies` — List anomaly events

Returns anomaly events. Supports filters:
- `?device_id=N` — filter by device
- `?acknowledged=false` — show only unreviewed events

#### `PATCH /api/anomalies/{event_id}/acknowledge` — Acknowledge event

Marks an anomaly event as reviewed by an operator.

---

### Dashboard

#### `GET /api/dashboard` — System statistics

**Response (200):**
```json
{
  "total_devices": 12,
  "total_reports": 8,
  "total_anomalies": 3,
  "unacked_anomalies": 1,
  "latest_scan": "2026-04-18T15:00:00Z"
}
```

---

### WebSocket

#### `WS /ws/alerts` — Real-time alerts

Connect to receive live notifications. Messages are JSON with a `type` discriminator:

```json
{"type": "scan_complete", "network": "192.168.1.0/24", "devices_found": 5, "device_ips": ["..."]}
{"type": "anomaly_detected", "device_id": 1, "ip": "192.168.1.100", "score": -0.34, "message": "..."}
```

**JavaScript example:**
```javascript
const ws = new WebSocket("ws://localhost:8000/ws/alerts");
ws.onmessage = (event) => {
  const alert = JSON.parse(event.data);
  console.log("Alert:", alert.type, alert);
};
```

---

## Code Walkthrough

### Project Structure

```
iotguard/
├── main.py              # FastAPI app — all API endpoints and WebSocket
├── models.py            # SQLAlchemy ORM models (Device, AnomalyEvent, Report)
├── schemas.py           # Pydantic request/response schemas
├── database.py          # Async SQLAlchemy engine, session factory, init_db()
├── requirements.txt     # Python dependencies
├── iotguard.db          # SQLite database file (auto-created)
│
├── core/
│   ├── __init__.py
│   └── config.py        # Pydantic Settings — loads from env vars / .env
│
├── services/
│   ├── __init__.py
│   ├── scanner.py       # Nmap-based network discovery
│   ├── ml_engine.py     # Isolation Forest training & prediction
│   └── llm_agents.py    # Dual-agent Ollama LLM orchestration
│
└── ml_models/           # Auto-created — stores trained model files
    └── isolation_forest.joblib
```

---

### `core/config.py` — Application Settings

Uses **Pydantic Settings** (`BaseSettings`) to load configuration from environment variables or a `.env` file. All settings have sensible defaults for local development.

Key settings:
- `DATABASE_URL` — SQLAlchemy connection string (default: local SQLite)
- `OLLAMA_BASE_URL` — Ollama API address (default: `http://localhost:11434`)
- `LLM_ATTACKER_MODEL` / `LLM_DEFENDER_MODEL` — Ollama model tags
- `ML_CONTAMINATION` — Isolation Forest contamination ratio (default: 5%)
- `CORS_ORIGINS` — Allowed frontend origins for CORS

---

### `database.py` — Database Layer

Sets up the async SQLAlchemy stack:
- **`Base`** — Declarative base class for all ORM models
- **`engine`** — Async SQLite engine via `aiosqlite`
- **`AsyncSessionLocal`** — Session factory with `expire_on_commit=False` (prevents async gotchas)
- **`get_session()`** — FastAPI dependency that yields a session per request and handles commit/rollback automatically
- **`init_db()`** — Creates all tables on startup

> **Important**: Route handlers use `db.flush()` (not `db.commit()`) to get auto-generated IDs. The `get_session()` dependency handles the single atomic commit at the end of each request.

---

### `models.py` — ORM Models

Three models, all sharing the same `Base`:

#### `Device`
Represents a discovered network endpoint. Stores open ports as a JSON string in a `TEXT` column. Provides convenience properties:
- `device.ports` → parsed list of port dicts
- `device.port_numbers` → flat list of port integers (filters invalid entries)

Relationships: `anomaly_events` and `reports` (cascade delete, eager-loaded via `selectin`).

#### `AnomalyEvent`
Records each time the ML engine flags a device. Includes an `acknowledged` boolean for operator workflow.

#### `Report`
Stores the dual-LLM analysis output (attacker chain + defender mitigation) along with the ML score at the time of analysis. Records which LLM model versions generated the report for audit purposes.

---

### `schemas.py` — API Schemas

Pydantic v2 models for request validation and response serialisation:

| Schema | Purpose |
|--------|---------|
| `ScanRequest` / `ScanResponse` | Network scan input/output with CIDR validation |
| `DeviceOut` | Device serialisation with JSON→list port parsing |
| `DeviceDetailOut` | Extended device with nested reports & anomalies |
| `MLTrainResponse` | Training result (samples, model path) |
| `AnalyzeResponse` | Full analysis output (ML + both LLM agents) |
| `ReportOut` | Security report serialisation |
| `AnomalyEventOut` | Anomaly event serialisation |
| `DashboardResponse` | Aggregate statistics for the dashboard |

---

### `services/scanner.py` — Network Scanner

Wraps `python-nmap` to perform real network scans:
- `_run_nmap_scan(cidr)` — Synchronous function that drives Nmap with `-O -sV --open -T4` flags
- `discover_devices(cidr)` — Async wrapper that runs the scan in a thread pool executor to avoid blocking the FastAPI event loop

The scanner gracefully handles missing Nmap binary by catching `PortScannerError` and returning an empty device list with a log warning.

---

### `services/ml_engine.py` — ML Anomaly Detection

Implements an **Isolation Forest** anomaly detector using scikit-learn.

**Feature engineering** — each device is converted to a 9-dimensional vector:
1. `num_open_ports` — total open port count
2. `has_telnet` — binary flag (port 23)
3. `has_ssh` — binary flag (port 22)
4. `has_rtsp` — binary flag (port 554)
5. `has_mqtt` — binary flag (port 1883)
6. `has_http` — binary flag (port 80)
7. `has_https` — binary flag (port 443)
8. `port_entropy` — Shannon entropy of the port set
9. `os_risk_score` — risk score based on OS fingerprint keywords

**Functions:**
- `train(devices)` — Fits the model and saves to disk with `joblib`
- `predict(device)` → `(score, is_anomalous)` — Loads the saved model and scores a device. Falls back to a heuristic (Telnet flag) if no model exists yet.

---

### `services/llm_agents.py` — Dual-Agent LLM Pipeline

The core intelligence layer. Runs two sequential Ollama LLM calls per device:

1. **Attacker Agent** (red-team) — Uses `qwen2.5-coder:7b` to generate a realistic step-by-step attack chain with CVE references, exploit tools, and persistence mechanisms.

2. **Defender Agent** (blue-team) — Uses `qwen2.5:3b` to generate actionable mitigation steps that directly counter each attack vector, including specific commands and configuration changes.

**VRAM Safety**: Every Ollama call includes `keep_alive=0` to immediately unload the model from GPU memory after generation. This is critical for GPUs with limited VRAM — without it, the second model can't load because the first is still resident.

**Retry Logic**: `_call_ollama_with_retry()` retries up to 3 times with exponential backoff on transient connection errors (Ollama still loading, network hiccup).

---

### `main.py` — FastAPI Application

The entry point that wires everything together:

**Lifespan**: Creates database tables on startup and starts the alert queue drain task.

**REST Endpoints** (11 total):
- Scanning: `POST /api/scan`
- Devices: `GET /api/devices`, `GET /api/devices/{id}`, `DELETE /api/devices/{id}`
- ML: `POST /api/ml/train`
- Analysis: `POST /api/analyze/{id}`
- Reports: `GET /api/reports`, `GET /api/reports/{id}`
- Anomalies: `GET /api/anomalies`, `PATCH /api/anomalies/{id}/acknowledge`
- Dashboard: `GET /api/dashboard`

**WebSocket**: A single background task drains the `alert_queue` and broadcasts to all connected clients. Individual WebSocket connections just block on `receive_text()` to detect disconnection.

---

## Configuration

All settings are defined in `core/config.py` and can be overridden via environment variables or a `.env` file:

| Variable | Default | Description |
|----------|---------|-------------|
| `HOST` | `0.0.0.0` | Server bind address |
| `PORT` | `8000` | Server bind port |
| `DEBUG` | `false` | Enable SQL echo and reload |
| `DATABASE_URL` | `sqlite+aiosqlite:///./iotguard.db` | Database connection string |
| `CORS_ORIGINS` | `["http://localhost:3000", "http://localhost:5173"]` | Allowed CORS origins |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama API URL |
| `LLM_ATTACKER_MODEL` | `qwen2.5-coder:7b-instruct-q4_0` | Attacker LLM model tag |
| `LLM_DEFENDER_MODEL` | `qwen2.5:3b` | Defender LLM model tag |
| `ML_MODEL_PATH` | `./ml_models/isolation_forest.joblib` | Trained model save path |
| `ML_CONTAMINATION` | `0.05` | Isolation Forest anomaly ratio |
| `SCANNER_TIMEOUT` | `2` | Per-host scan timeout (seconds) |

---

## Troubleshooting

### "nmap program was not found in path"
Install Nmap and ensure it's in your system PATH. On Windows, restart your terminal after installation.

### "Ollama returned HTTP 404"
The requested model isn't pulled yet. Run:
```bash
ollama pull qwen2.5-coder:7b-instruct-q4_0
ollama pull qwen2.5:3b
```

### "CUDA out of memory"
This shouldn't happen if `keep_alive=0` is set (it is by default). If it does, ensure only one Ollama model is loaded at a time. You can also switch to smaller models in the `.env` file.

### "No devices in the database"
Run a scan first: `POST /api/scan` with your network's CIDR range before training the ML model.

### Scan returns 0 devices
- Ensure Nmap is installed and in PATH
- OS detection (`-O`) requires **root/admin** privileges
- Try scanning a smaller range first (e.g., `192.168.1.0/28`)

### Database errors after model changes
Delete `iotguard.db` and restart — tables will be recreated automatically.

---

## Typical Usage Flow

```bash
# 1. Start Ollama
ollama serve

# 2. Start IoTGuard
python main.py

# 3. Scan your network (use your actual CIDR range)
curl -X POST http://localhost:8000/api/scan \
  -H "Content-Type: application/json" \
  -d '{"network_cidr": "192.168.1.0/24"}'

# 4. Check discovered devices
curl http://localhost:8000/api/devices

# 5. Train the ML model
curl -X POST http://localhost:8000/api/ml/train

# 6. Analyze a specific device (use a real device ID from step 4)
curl -X POST http://localhost:8000/api/analyze/1

# 7. View the security report
curl http://localhost:8000/api/reports/1

# 8. Check the dashboard
curl http://localhost:8000/api/dashboard
```

---

## License

This project is developed for educational purposes as part of a college project.
