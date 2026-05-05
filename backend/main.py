"""
IoTGuard Backend — main.py
==========================
FastAPI application entry point. Wires together all routers, the WebSocket
alert channel, database lifecycle hooks, and global middleware.

Architecture:
  - Lifespan context manager handles DB table creation on startup.
  - A shared asyncio.Queue (`alert_queue`) is used as an in-process message
    bus: scanner / ML services push anomaly dicts into it, and the WebSocket
    endpoint broadcasts them to connected frontend clients.
  - All heavy work (scanning, ML inference, LLM calls) is dispatched with
    asyncio.create_task so the API remains non-blocking.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import AsyncGenerator

import uvicorn
from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    HTTPException,
    Query,
    WebSocket,
    WebSocketDisconnect,
    status,
)
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func as sa_func
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

# ── Internal imports ──────────────────────────────────────────────────────────
from core.config import settings
from database import AsyncSessionLocal, get_session, init_db
from models import AnomalyEvent, Device, Report, Scan
from schemas import (
    AnalyzeResponse,
    AnomalyEventOut,
    DashboardResponse,
    DeviceDetailOut,
    DeviceOut,
    MLTrainResponse,
    ReportOut,
    ScanRequest,
    ScanResponse,
    ScanOut,
    ScanDetailOut,
)
from services import ml_engine, scanner
from services.llm_agents import run_dual_agent_analysis
from services.network_utils import get_auto_network_cidr

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
)
logger = logging.getLogger("iotguard.main")
 
# ── Configure PATH for Nmap ───────────────────────────────────────────────────
# Add the tools/nmap directory to the system PATH so python-nmap can find it.
nmap_abs_path = os.path.abspath(os.path.join(os.path.dirname(__file__), settings.NMAP_DIR))
if nmap_abs_path not in os.environ["PATH"]:
    os.environ["PATH"] = nmap_abs_path + os.pathsep + os.environ["PATH"]
    logger.info("🛠️  Added Nmap to PATH: %s", nmap_abs_path)

# ── Shared in-process alert queue ─────────────────────────────────────────────
# Services import this queue to push anomaly notifications without coupling
# themselves to FastAPI internals.
alert_queue: asyncio.Queue[dict] = asyncio.Queue()


# ── Lifespan (startup / shutdown) ─────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Async context manager called once by FastAPI at startup and shutdown.
    Preferred over deprecated @app.on_event("startup") hooks.

    Also starts a single background task to drain the alert_queue and
    broadcast messages to all connected WebSocket clients.  This avoids
    the race condition that occurred when each client spawned its own
    drain task competing on the same queue.
    """
    logger.info("⚡  IoTGuard starting up …")
    await init_db()  # Create all tables if they don't exist
    logger.info("✅  Database initialised")

    # Start the single alert-queue consumer as a background task
    drain_task = asyncio.create_task(_drain_alert_queue())
    logger.info("📢  Alert queue drain task started")

    yield  # ← application runs here

    drain_task.cancel()
    try:
        await drain_task
    except asyncio.CancelledError:
        pass
    logger.info("🛑  IoTGuard shutting down …")


# ── FastAPI application ────────────────────────────────────────────────────────
app = FastAPI(
    title="IoTGuard API",
    description="Local IoT vulnerability scanner with ML anomaly detection and LLM analysis.",
    version="1.0.0",
    lifespan=lifespan,
)

# Allow the local frontend dev server to call the API.
# Tighten `allow_origins` to a specific origin in production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ═══════════════════════════════════════════════════════════════════════════════
#  REST ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════════════


async def _post_scan_analysis(device_ids: list[int]) -> None:
    """
    Background task to automatically run ML anomaly detection and 
    LLM dual-agent analysis for newly scanned devices.
    """
    logger.info("⚙️  Starting background analysis for %d devices...", len(device_ids))
    async with AsyncSessionLocal() as db:
        for device_id in device_ids:
            try:
                result = await db.execute(select(Device).where(Device.id == device_id))
                device = result.scalar_one_or_none()
                if not device:
                    continue

                # Run ML Prediction
                anomaly_score, is_anomalous = await ml_engine.predict(device)

                # Persist anomaly and trigger report ONLY if anomalous
                if is_anomalous:
                    logger.warning("🚨  Device %s flagged as ANOMALOUS (score=%.4f). Generating report...", device.ip_address, anomaly_score)
                    
                    event = AnomalyEvent(
                        device_id=device.id,
                        anomaly_score=anomaly_score,
                        description=f"Isolation Forest flagged device {device.ip_address} (score={anomaly_score:.4f})"
                    )
                    db.add(event)
                    await db.flush()

                    await alert_queue.put(
                        {
                            "type": "anomaly_detected",
                            "device_id": device.id,
                            "ip": device.ip_address,
                            "score": anomaly_score,
                            "message": event.description,
                        }
                    )

                    # Generate LLM Report
                    attacker_chain, defender_mitigation = await run_dual_agent_analysis(device)
                    
                    report = Report(
                        device_id=device.id,
                        anomaly_score=anomaly_score,
                        is_anomalous=is_anomalous,
                        attacker_chain=attacker_chain,
                        defender_mitigation=defender_mitigation,
                    )
                    db.add(report)
                    await db.flush()

                await db.commit()
            except Exception as e:
                logger.error("❌  Error analyzing device %d: %s", device_id, e)
                await db.rollback()
    
    logger.info("✅  Background analysis complete.")


async def _run_background_scan(network_cidr: str) -> None:
    """
    Background task that drives Nmap, persists discovered devices,
    and then hands off to the ML/LLM analysis pipeline.
    """
    logger.info("🔍  Background scan started for network: %s", network_cidr)

    # Create Scan record
    async with AsyncSessionLocal() as db:
        scan = Scan(network_cidr=network_cidr, status="running")
        db.add(scan)
        await db.commit()
        await db.refresh(scan)
        scan_id = scan.id

    # Notify the frontend immediately that scanning has begun
    await alert_queue.put(
        {
            "type": "scan_started",
            "network": network_cidr,
            "message": f"Scanning {network_cidr} …",
        }
    )

    try:
        # Run the real Nmap network discovery (two-phase: ping sweep → deep scan)
        raw_devices = await scanner.discover_devices(network_cidr)
    except Exception as exc:
        logger.error("❌  Scanner crashed: %s", exc)
        await alert_queue.put(
            {
                "type": "scan_failed",
                "network": network_cidr,
                "message": f"Scan failed: {exc}",
            }
        )
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(Scan).where(Scan.id == scan_id))
            scan_obj = result.scalar_one()
            scan_obj.status = "failed"
            scan_obj.completed_at = datetime.now(timezone.utc)
            await db.commit()
        return

    persisted_ids = []
    
    async with AsyncSessionLocal() as db:
        for raw in raw_devices:
            # Create a new snapshot for this scan
            device = Device(
                scan_id=scan_id,
                ip_address=raw["ip"],
                mac_address=raw.get("mac"),
                os_fingerprint=raw.get("os"),
                device_type=raw.get("device_type"),
                os_version=raw.get("os_version"),
                open_ports=json.dumps(raw.get("open_ports", [])),
                hostname=raw.get("hostname"),
            )
            db.add(device)
            await db.flush()
            persisted_ids.append(device.id)

        # Update scan status
        result = await db.execute(select(Scan).where(Scan.id == scan_id))
        scan_obj = result.scalar_one()
        scan_obj.status = "completed"
        scan_obj.completed_at = datetime.now(timezone.utc)
        scan_obj.devices_found = len(persisted_ids)
        await db.commit()

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Device).where(Device.id.in_(persisted_ids)))
        persisted = result.scalars().all()
        device_ips = [d.ip_address for d in persisted]

    # Push a high-level alert to all connected WebSocket clients.
    await alert_queue.put(
        {
            "type": "scan_complete",
            "network": network_cidr,
            "devices_found": len(persisted_ids),
            "device_ips": device_ips,
        }
    )

    logger.info("✅  Scan complete. %d device(s) persisted.", len(persisted_ids))
    
    if persisted_ids:
        # spawn the ML/LLM analysis pipeline
        asyncio.create_task(_post_scan_analysis(persisted_ids))


# ── POST /api/scan ─────────────────────────────────────────────────────────────
@app.post(
    "/api/scan",
    response_model=ScanResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Trigger network discovery",
    tags=["Scanning"],
)
async def trigger_scan(
    payload: ScanRequest,
    background_tasks: BackgroundTasks,
) -> ScanResponse:
    """
    Kick off a network scan against the supplied CIDR range.

    If ``network_cidr`` is not provided in the request body, the server
    automatically detects the host machine's local IP address and derives
    a /24 CIDR block from it.  The auto-detected CIDR is also persisted to
    ``ip.json`` so the user can see (and override) it.

    The scan is queued as a background task. The endpoint immediately returns 
    HTTP 202 Accepted. The frontend listens to WebSockets for scan completion.
    """
    # ── Resolve network CIDR (auto-detect if not supplied) ────────────────
    network_cidr = payload.network_cidr
    if network_cidr is None:
        logger.info("🌐  No network_cidr provided — auto-detecting local network …")
        try:
            network_cidr = get_auto_network_cidr()
        except RuntimeError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=str(exc),
            )
        logger.info("🌐  Auto-detected network: %s", network_cidr)

    logger.info("🔍  Scan requested for network: %s. Kicking off background task...", network_cidr)

    background_tasks.add_task(_run_background_scan, network_cidr)

    return ScanResponse(
        message="Scan started in background",
        network=network_cidr,
        devices_found=0,
    )


# ── GET /api/devices ───────────────────────────────────────────────────────────
@app.get(
    "/api/devices",
    response_model=list[DeviceDetailOut],
    summary="List all discovered devices",
    tags=["Devices"],
)
async def list_devices(db: AsyncSession = Depends(get_session)) -> list[Device]:
    """
    Return devices that were discovered during the most recent completed scan.
    The `open_ports` column is stored as a JSON string; Pydantic will handle
    deserialisation via the `DeviceOut` schema's validator.
    """
    latest_scan_result = await db.execute(
        select(Scan).where(Scan.status == "completed").order_by(Scan.started_at.desc()).limit(1)
    )
    latest_scan = latest_scan_result.scalar_one_or_none()
    
    if not latest_scan:
        logger.info("📋  Returning 0 device(s) - no completed scans found.")
        return []

    result = await db.execute(
        select(Device).where(Device.scan_id == latest_scan.id).order_by(Device.discovered_at.desc())
    )
    devices = result.scalars().all()
    logger.info("📋  Returning %d device(s) for scan %d", len(devices), latest_scan.id)
    return list(devices)


# ── GET /api/scans ─────────────────────────────────────────────────────────────
@app.get(
    "/api/scans",
    response_model=list[ScanOut],
    summary="List all network scans",
    tags=["Scanning"],
)
async def list_scans(db: AsyncSession = Depends(get_session)) -> list[Scan]:
    """Return all historical scan sessions."""
    result = await db.execute(select(Scan).order_by(Scan.started_at.desc()))
    scans = result.scalars().all()
    return list(scans)


# ── GET /api/scans/{scan_id} ───────────────────────────────────────────────────
@app.get(
    "/api/scans/{scan_id}",
    response_model=ScanDetailOut,
    summary="Get details of a specific scan",
    tags=["Scanning"],
)
async def get_scan(scan_id: int, db: AsyncSession = Depends(get_session)) -> Scan:
    """Return a specific scan and the devices found during it."""
    result = await db.execute(select(Scan).where(Scan.id == scan_id))
    scan = result.scalar_one_or_none()
    
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
        
    return scan


# ── POST /api/ml/train ─────────────────────────────────────────────────────────
@app.post(
    "/api/ml/train",
    response_model=MLTrainResponse,
    summary="Train the Isolation Forest anomaly detector",
    tags=["ML"],
)
async def train_model(db: AsyncSession = Depends(get_session)) -> MLTrainResponse:
    """
    Pull all device records from the DB, extract feature vectors, and (re-)train
    the Isolation Forest model.  The fitted model is persisted to disk so the
    prediction endpoint can load it without re-training.

    In production you'd schedule this nightly or after every significant scan.
    """
    result = await db.execute(select(Device))
    devices = result.scalars().all()

    if not devices:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No devices in the database — run a scan first.",
        )

    metrics = await ml_engine.train(devices)
    logger.info("🤖  Isolation Forest trained. Metrics: %s", metrics)

    return MLTrainResponse(
        message="Model trained successfully",
        samples_used=metrics["samples"],
        model_path=metrics["model_path"],
    )


# ── POST /api/analyze/{device_id} ─────────────────────────────────────────────
@app.post(
    "/api/analyze/{device_id}",
    response_model=AnalyzeResponse,
    summary="Run dual-LLM Attacker / Defender analysis on a device",
    tags=["Analysis"],
)
async def analyze_device(
    device_id: int,
    db: AsyncSession = Depends(get_session),
) -> AnalyzeResponse:
    """
    Orchestrates the two-brain LLM pipeline for a specific device:

      1. Load device record from DB.
      2. Run the ML engine to get an anomaly score.
      3. If anomalous, persist an AnomalyEvent and push a WebSocket alert.
      4. Call the Attacker LLM (qwen2.5-coder) to generate an attack chain.
      5. Call the Defender LLM (qwen2.5) to generate mitigations.
      6. Persist the resulting Report and return it.

    The two Ollama calls are made SEQUENTIALLY (not concurrently) with
    keep_alive=0 so each model unloads from the RTX 3050 Ti's 4 GB VRAM
    before the next is loaded — preventing OOM errors.
    """
    # ── 1. Fetch device ───────────────────────────────────────────────────────
    result = await db.execute(select(Device).where(Device.id == device_id))
    device: Device | None = result.scalar_one_or_none()

    if device is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Device {device_id} not found.",
        )

    logger.info("🔬  Analysing device %s (%s)", device_id, device.ip_address)

    # ── 2. ML anomaly scoring ─────────────────────────────────────────────────
    anomaly_score, is_anomalous = await ml_engine.predict(device)

    # ── 3. Persist anomaly event if flagged ───────────────────────────────────
    if is_anomalous:
        event = AnomalyEvent(
            device_id=device.id,
            anomaly_score=anomaly_score,
            description=(
                f"Isolation Forest flagged device {device.ip_address} "
                f"(score={anomaly_score:.4f})"
            ),
        )
        db.add(event)
        await db.flush()

        # Broadcast live alert to WebSocket subscribers
        await alert_queue.put(
            {
                "type": "anomaly_detected",
                "device_id": device_id,
                "ip": device.ip_address,
                "score": anomaly_score,
                "message": event.description,
            }
        )

    # ── 4 & 5. Dual-LLM pipeline (sequential, VRAM-safe) ─────────────────────
    attacker_chain, defender_mitigation = await run_dual_agent_analysis(device)

    # ── 6. Persist report ─────────────────────────────────────────────────────
    report = Report(
        device_id=device.id,
        anomaly_score=anomaly_score,
        is_anomalous=is_anomalous,
        attacker_chain=attacker_chain,
        defender_mitigation=defender_mitigation,
    )
    db.add(report)
    await db.flush()
    await db.refresh(report)

    logger.info("📝  Report %d saved for device %s", report.id, device.ip_address)

    return AnalyzeResponse(
        device_id=device_id,
        ip_address=device.ip_address,
        anomaly_score=anomaly_score,
        is_anomalous=is_anomalous,
        attacker_chain=attacker_chain,
        defender_mitigation=defender_mitigation,
        report_id=report.id,
    )


# ── GET /api/devices/{device_id} ───────────────────────────────────────────────
@app.get(
    "/api/devices/{device_id}",
    response_model=DeviceDetailOut,
    summary="Get a single device with its reports & anomalies",
    tags=["Devices"],
)
async def get_device(
    device_id: int,
    db: AsyncSession = Depends(get_session),
) -> Device:
    """
    Return a single device by its primary key, including nested lists of
    all related anomaly events and security reports.  Relationships are
    loaded eagerly via SQLAlchemy's ``selectin`` strategy.
    """
    result = await db.execute(select(Device).where(Device.id == device_id))
    device = result.scalar_one_or_none()

    if device is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Device {device_id} not found.",
        )

    return device


# ── DELETE /api/devices/{device_id} ────────────────────────────────────────────
@app.delete(
    "/api/devices/{device_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a device and all related data",
    tags=["Devices"],
)
async def delete_device(
    device_id: int,
    db: AsyncSession = Depends(get_session),
):
    """
    Remove a device record from the database.  CASCADE foreign keys ensure
    that all associated anomaly events and reports are deleted automatically.
    """
    result = await db.execute(select(Device).where(Device.id == device_id))
    device = result.scalar_one_or_none()

    if device is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Device {device_id} not found.",
        )

    await db.delete(device)
    await db.flush()
    logger.info("🗑️  Device %d (%s) deleted.", device_id, device.ip_address)


# ── GET /api/reports ───────────────────────────────────────────────────────────
@app.get(
    "/api/reports",
    response_model=list[ReportOut],
    summary="List all security reports",
    tags=["Reports"],
)
async def list_reports(
    device_id: int | None = Query(default=None, description="Filter by device ID"),
    db: AsyncSession = Depends(get_session),
) -> list[Report]:
    """
    Return all security reports, newest first.  Optionally filter by
    ``device_id`` to see only reports for a specific device.
    """
    stmt = select(Report).order_by(Report.generated_at.desc())
    if device_id is not None:
        stmt = stmt.where(Report.device_id == device_id)

    result = await db.execute(stmt)
    reports = result.scalars().all()
    logger.info("📋  Returning %d report(s)", len(reports))
    return list(reports)


# ── GET /api/reports/{report_id} ───────────────────────────────────────────────
@app.get(
    "/api/reports/{report_id}",
    response_model=ReportOut,
    summary="Get a single security report",
    tags=["Reports"],
)
async def get_report(
    report_id: int,
    db: AsyncSession = Depends(get_session),
) -> Report:
    """
    Return a single security report by its primary key.  Contains the full
    attacker chain and defender mitigation text for rendering in the frontend.
    """
    result = await db.execute(select(Report).where(Report.id == report_id))
    report = result.scalar_one_or_none()

    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Report {report_id} not found.",
        )

    return report


# ── GET /api/anomalies ─────────────────────────────────────────────────────────
@app.get(
    "/api/anomalies",
    response_model=list[AnomalyEventOut],
    summary="List anomaly events",
    tags=["Anomalies"],
)
async def list_anomalies(
    device_id: int | None = Query(default=None, description="Filter by device ID"),
    acknowledged: bool | None = Query(default=None, description="Filter by ack status"),
    db: AsyncSession = Depends(get_session),
) -> list[AnomalyEvent]:
    """
    Return all anomaly events, newest first.  Supports optional filters:

    - ``device_id``: only show events for a specific device.
    - ``acknowledged``: ``true`` for reviewed events, ``false`` for pending.
    """
    stmt = select(AnomalyEvent).order_by(AnomalyEvent.detected_at.desc())
    if device_id is not None:
        stmt = stmt.where(AnomalyEvent.device_id == device_id)
    if acknowledged is not None:
        stmt = stmt.where(AnomalyEvent.acknowledged == acknowledged)

    result = await db.execute(stmt)
    events = result.scalars().all()
    logger.info("📋  Returning %d anomaly event(s)", len(events))
    return list(events)


# ── PATCH /api/anomalies/{event_id}/acknowledge ───────────────────────────────
@app.patch(
    "/api/anomalies/{event_id}/acknowledge",
    response_model=AnomalyEventOut,
    summary="Acknowledge an anomaly event",
    tags=["Anomalies"],
)
async def acknowledge_anomaly(
    event_id: int,
    db: AsyncSession = Depends(get_session),
) -> AnomalyEvent:
    """
    Mark an anomaly event as reviewed / handled by an operator.  Once
    acknowledged, the event will no longer appear in the "unacknowledged"
    filter and will not count toward the dashboard's pending-alert total.
    """
    result = await db.execute(
        select(AnomalyEvent).where(AnomalyEvent.id == event_id)
    )
    event = result.scalar_one_or_none()

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Anomaly event {event_id} not found.",
        )

    event.acknowledged = True
    await db.flush()
    await db.refresh(event)
    logger.info("✅  Anomaly event %d acknowledged.", event_id)
    return event


# ── GET /api/dashboard ─────────────────────────────────────────────────────────
@app.get(
    "/api/dashboard",
    response_model=DashboardResponse,
    summary="System overview statistics",
    tags=["Dashboard"],
)
async def dashboard(
    db: AsyncSession = Depends(get_session),
) -> DashboardResponse:
    """
    Return aggregated statistics for the IoTGuard system dashboard:

    - Total discovered devices
    - Total security reports generated
    - Total / unacknowledged anomaly events
    - Timestamp of the latest scan (most recent ``discovered_at``)
    """
    latest_scan_result = await db.execute(
        select(Scan).where(Scan.status == "completed").order_by(Scan.started_at.desc()).limit(1)
    )
    latest_scan_obj = latest_scan_result.scalar_one_or_none()

    if latest_scan_obj:
        total_devices = (
            await db.execute(
                select(sa_func.count(Device.id)).where(Device.scan_id == latest_scan_obj.id)
            )
        ).scalar_one()
    else:
        total_devices = 0

    total_reports = (
        await db.execute(select(sa_func.count(Report.id)))
    ).scalar_one()

    total_anomalies = (
        await db.execute(select(sa_func.count(AnomalyEvent.id)))
    ).scalar_one()

    unacked_anomalies = (
        await db.execute(
            select(sa_func.count(AnomalyEvent.id)).where(
                AnomalyEvent.acknowledged == False  # noqa: E712
            )
        )
    ).scalar_one()

    return DashboardResponse(
        total_devices=total_devices,
        total_reports=total_reports,
        total_anomalies=total_anomalies,
        unacked_anomalies=unacked_anomalies,
        latest_scan=latest_scan_obj.started_at if latest_scan_obj else None,
        latest_scan_id=latest_scan_obj.id if latest_scan_obj else None,
    )


# ═══════════════════════════════════════════════════════════════════════════════
#  WEBSOCKET ENDPOINT
# ═══════════════════════════════════════════════════════════════════════════════


class ConnectionManager:
    """
    Tracks all active WebSocket connections.

    Using a simple set; for production with many concurrent clients consider
    a Redis pub/sub backend instead of an in-process queue.
    """

    def __init__(self) -> None:
        self.active: set[WebSocket] = set()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self.active.add(ws)
        logger.info("🔌  WS client connected. Total: %d", len(self.active))

    def disconnect(self, ws: WebSocket) -> None:
        self.active.discard(ws)
        logger.info("🔌  WS client disconnected. Total: %d", len(self.active))

    async def broadcast(self, message: dict) -> None:
        """Send a JSON message to every connected client."""
        dead: set[WebSocket] = set()
        for ws in self.active:
            try:
                await ws.send_json(message)
            except Exception:
                dead.add(ws)
        # Clean up broken connections
        self.active -= dead


manager = ConnectionManager()


async def _drain_alert_queue() -> None:
    """
    Single background task that continuously drains the alert_queue and
    broadcasts each message to all connected WebSocket clients.

    Started once during app lifespan — NOT per-client.  This prevents the
    race condition where multiple WS clients each spawned their own drain
    task, all competing on the same asyncio.Queue.

    Alerts pushed while no WS clients are connected are still consumed
    (preventing unbounded queue growth) but silently dropped.
    """
    while True:
        alert = await alert_queue.get()
        try:
            if manager.active:
                await manager.broadcast(alert)
            else:
                logger.debug("Alert dropped (no WS clients): %s", alert.get("type"))
        finally:
            alert_queue.task_done()


@app.websocket("/ws/alerts")
async def ws_alerts(websocket: WebSocket) -> None:
    """
    WebSocket endpoint that streams live anomaly alerts to the frontend.

    The client simply connects and receives broadcasts from the single
    background _drain_alert_queue task.  The endpoint blocks on
    `receive_text()` to detect disconnection; no per-client drain task
    is needed.
    """
    await manager.connect(websocket)
    try:
        while True:
            # Block until the client sends a message or disconnects.
            # This keeps the connection alive and detects disconnection.
            data = await websocket.receive_text()
            logger.debug("WS received: %s", data)
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(websocket)


# ═══════════════════════════════════════════════════════════════════════════════
#  HEALTH CHECK & SYSTEM INFO
# ═══════════════════════════════════════════════════════════════════════════════


@app.get("/health", tags=["Meta"], summary="Health check")
async def health_check() -> dict:
    return {"status": "ok", "version": app.version}


@app.get("/api/system-info", tags=["Meta"], summary="System environment info")
async def system_info() -> dict:
    """
    Return information about the runtime environment: detected local IP,
    network CIDR, Python version, and Nmap availability.  Useful for
    debugging and for the frontend dashboard.
    """
    import platform
    import shutil
    import subprocess

    from services.network_utils import detect_local_ip, derive_cidr, load_ip_json

    # Detect local IP
    try:
        local_ip = detect_local_ip()
        auto_cidr = derive_cidr(local_ip)
    except RuntimeError:
        local_ip = "unknown"
        auto_cidr = "unknown"

    # Nmap version
    nmap_path = shutil.which("nmap")
    nmap_version = "not found"
    if nmap_path:
        try:
            result = subprocess.run(
                ["nmap", "--version"],
                capture_output=True, text=True, timeout=5,
            )
            # First line typically: "Nmap version 7.99 ( https://nmap.org )"
            nmap_version = result.stdout.strip().split("\n")[0]
        except Exception:
            nmap_version = "installed but version unknown"

    # Ollama models
    ollama_models: list[str] = []
    ollama_path = shutil.which("ollama")
    if ollama_path:
        try:
            result = subprocess.run(
                ["ollama", "list"],
                capture_output=True, text=True, timeout=10,
            )
            ollama_models = [
                line for line in result.stdout.strip().split("\n")
                if line.strip()
            ]
        except Exception:
            ollama_models = ["installed but could not list models"]

    return {
        "local_ip": local_ip,
        "auto_detected_cidr": auto_cidr,
        "ip_json": load_ip_json(),
        "python_version": platform.python_version(),
        "nmap_version": nmap_version,
        "ollama_models": ollama_models,
        "api_version": app.version,
    }


# ═══════════════════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info",
    )
