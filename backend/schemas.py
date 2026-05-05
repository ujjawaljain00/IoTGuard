"""
IoTGuard Backend — schemas.py
==============================
Pydantic v2 models that define the shapes of API request bodies and response
payloads.  These are deliberately kept separate from the SQLAlchemy ORM models
in `models.py` to maintain a clean boundary between persistence and transport
layers.

Conventions used here:
  - Request models end in  `…Request`  (e.g. ScanRequest).
  - Response models end in `…Response` or `…Out` (e.g. ScanResponse, DeviceOut).
  - `model_config = ConfigDict(from_attributes=True)` is set on every response
    model that is constructed from a SQLAlchemy ORM instance, enabling the
    `.model_validate(orm_obj)` pattern.
  - Field validators use `@field_validator` (Pydantic v2 style).
  - All datetime fields are serialised as ISO-8601 strings via `datetime`.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


# ═══════════════════════════════════════════════════════════════════════════════
#  Shared / Primitive Schemas
# ═══════════════════════════════════════════════════════════════════════════════

class PortInfo(BaseModel):
    """
    Represents a single open port on a scanned device.

    Example:
        {"port": 22, "proto": "tcp", "service": "ssh", "state": "open"}
    """

    port: int = Field(..., ge=1, le=65535, description="Port number")
    proto: str = Field(default="tcp", pattern="^(tcp|udp)$", description="Protocol")
    service: Optional[str] = Field(default=None, description="Detected service name")
    state: str = Field(default="open", description="Port state (open / filtered)")
    banner: Optional[str] = Field(
        default=None,
        description="Optional service banner / version string",
    )

    model_config = ConfigDict(str_strip_whitespace=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  Scan
# ═══════════════════════════════════════════════════════════════════════════════

class ScanRequest(BaseModel):
    """
    Request body for `POST /api/scan`.

    All fields are optional.  If ``network_cidr`` is omitted (or the body is
    empty / ``{}``), the server will **auto-detect** the host machine's local
    IP address and derive a /24 CIDR block from it.

    Fields:
        network_cidr  — Target network in CIDR notation (e.g., "10.217.237.0/24").
                        If ``None``, the server auto-detects the local network.
        timeout       — Per-host timeout in seconds (default: 2).
        max_hosts     — Safety cap on how many hosts to scan (default: 254).
    """

    network_cidr: Optional[str] = Field(
        default=None,
        examples=["10.217.237.0/24"],
        description=(
            "CIDR range to scan, e.g. 10.217.237.0/24. "
            "Leave empty to auto-detect the local network."
        ),
    )
    timeout: int = Field(default=2, ge=1, le=30, description="Scan timeout per host (s)")
    max_hosts: int = Field(default=254, ge=1, le=1024, description="Max hosts to probe")

    @field_validator("network_cidr")
    @classmethod
    def validate_cidr(cls, v: str | None) -> str | None:
        """
        Lightweight CIDR format check.  Skips validation when the value is
        ``None`` (auto-detect mode).
        """
        if v is None:
            return v
        cidr_pattern = re.compile(
            r"^(\d{1,3}\.){3}\d{1,3}/\d{1,2}$"
        )
        if not cidr_pattern.match(v.strip()):
            raise ValueError(f"'{v}' is not a valid CIDR notation (e.g. 192.168.1.0/24)")
        return v.strip()


class ScanResponse(BaseModel):
    """Response body for `POST /api/scan`."""

    message: str
    network: str
    devices_found: int


class ScanOut(BaseModel):
    """Serialised Scan session for API responses."""

    id: int
    network_cidr: str
    status: str
    devices_found: int
    started_at: datetime
    completed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class ScanDetailOut(ScanOut):
    """Scan details including the discovered devices."""

    # Using 'Any' here temporarily to avoid circular reference, 
    # will type hint as list[DeviceOut] in endpoint or with update_forward_refs
    devices: list[Any] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  Device
# ═══════════════════════════════════════════════════════════════════════════════

class DeviceOut(BaseModel):
    """
    Serialised representation of a `Device` ORM model for API responses.

    The `open_ports` column in the DB is stored as a raw JSON string.
    The `@field_validator` below deserialises it into a Python list so the
    API consumer always receives a proper JSON array rather than an escaped
    string.
    """

    id: int
    scan_id: int
    ip_address: str
    mac_address: Optional[str] = None
    hostname: Optional[str] = None
    os_fingerprint: Optional[str] = None
    open_ports: list[PortInfo] = Field(default_factory=list)
    discovered_at: datetime
    last_seen_at: datetime

    # Enable construction from SQLAlchemy ORM instances
    model_config = ConfigDict(from_attributes=True)

    @field_validator("open_ports", mode="before")
    @classmethod
    def parse_open_ports(cls, v: Any) -> list[dict]:
        """
        Accept either:
          - A raw JSON string (as stored in SQLite)  → parse to list
          - A Python list (already deserialised)      → pass through
        """
        if isinstance(v, str):
            try:
                parsed = json.loads(v)
                if not isinstance(parsed, list):
                    return []
                return parsed
            except (ValueError, TypeError):
                return []
        if isinstance(v, list):
            return v
        return []


# ═══════════════════════════════════════════════════════════════════════════════
#  ML
# ═══════════════════════════════════════════════════════════════════════════════

class MLTrainResponse(BaseModel):
    """Response body for `POST /api/ml/train`."""

    message: str
    samples_used: int = Field(..., description="Number of device records used for training")
    model_path: str = Field(..., description="Path where the fitted model was serialised")


class MLPredictResult(BaseModel):
    """
    Internal schema returned by `ml_engine.predict()`.
    Not directly exposed as an API response but used to pass data between
    the service layer and the route handler.
    """

    device_id: int
    anomaly_score: float = Field(
        ...,
        description=(
            "Isolation Forest decision score. "
            "Negative → anomalous; positive → normal. "
            "Boundary at 0."
        ),
    )
    is_anomalous: bool


# ═══════════════════════════════════════════════════════════════════════════════
#  LLM Analysis
# ═══════════════════════════════════════════════════════════════════════════════

class AnalyzeResponse(BaseModel):
    """
    Response body for `POST /api/analyze/{device_id}`.

    Contains both the ML verdict and the full text outputs of both
    LLM agents so the frontend can render the complete security report.
    """

    device_id: int
    ip_address: str
    anomaly_score: float = Field(
        ...,
        description="Isolation Forest score (negative = anomalous)",
    )
    is_anomalous: bool
    attacker_chain: str = Field(
        ...,
        description="Attack chain narrative produced by the Attacker LLM agent",
    )
    defender_mitigation: str = Field(
        ...,
        description="Mitigation strategy produced by the Defender LLM agent",
    )
    report_id: int = Field(..., description="ID of the persisted Report record")


# ═══════════════════════════════════════════════════════════════════════════════
#  AnomalyEvent (read-only output)
# ═══════════════════════════════════════════════════════════════════════════════

class AnomalyEventOut(BaseModel):
    """Serialised AnomalyEvent for GET /api/anomalies and related endpoints."""

    id: int
    device_id: int
    anomaly_score: float
    description: str
    detected_at: datetime
    acknowledged: bool

    model_config = ConfigDict(from_attributes=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  Report (read-only output)
# ═══════════════════════════════════════════════════════════════════════════════

class ReportOut(BaseModel):
    """Serialised Report for GET /api/reports and related endpoints."""

    id: int
    device_id: int
    anomaly_score: float
    is_anomalous: bool
    attacker_chain: str
    defender_mitigation: str
    generated_at: datetime
    llm_attacker_model: str
    llm_defender_model: str

    model_config = ConfigDict(from_attributes=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  Device Detail (with nested reports & anomalies)
# ═══════════════════════════════════════════════════════════════════════════════

class DeviceDetailOut(DeviceOut):
    """
    Extended device view for GET /api/devices/{device_id}.

    Includes the device's full history of anomaly events and security reports,
    loaded eagerly via the SQLAlchemy ``selectin`` relationship strategy.
    """

    anomaly_events: list[AnomalyEventOut] = Field(default_factory=list)
    reports: list[ReportOut] = Field(default_factory=list)


# ═══════════════════════════════════════════════════════════════════════════════
#  Dashboard
# ═══════════════════════════════════════════════════════════════════════════════

class DashboardResponse(BaseModel):
    """
    Aggregated system overview returned by GET /api/dashboard.

    Provides at-a-glance metrics for the frontend dashboard page.
    """

    total_devices: int = Field(..., description="Number of discovered devices")
    total_reports: int = Field(..., description="Number of generated security reports")
    total_anomalies: int = Field(..., description="Total anomaly events recorded")
    unacked_anomalies: int = Field(
        ...,
        description="Anomaly events not yet acknowledged by an operator",
    )
    latest_scan: Optional[datetime] = Field(
        None,
        description="Timestamp of the latest scan",
    )
    latest_scan_id: Optional[int] = Field(
        None,
        description="ID of the latest scan",
    )


# ═══════════════════════════════════════════════════════════════════════════════
#  WebSocket Alert Payloads
# ═══════════════════════════════════════════════════════════════════════════════

class WSAlertBase(BaseModel):
    """
    Base schema for all WebSocket alert payloads.
    The `type` field acts as a discriminator for the frontend to route messages
    to the correct UI component.
    """

    type: str


class WSScanCompleteAlert(WSAlertBase):
    """Emitted when a network scan finishes."""

    type: str = "scan_complete"
    network: str
    devices_found: int
    device_ips: list[str]


class WSAnomalyAlert(WSAlertBase):
    """Emitted when the ML engine flags a device as anomalous."""

    type: str = "anomaly_detected"
    device_id: int
    ip: str
    score: float
    message: str
