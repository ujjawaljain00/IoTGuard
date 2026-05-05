"""
IoTGuard Backend — models.py
=============================
SQLAlchemy ORM models for the IoTGuard application.

Design decisions:
  - All models inherit from a shared `Base` (declarative_base) imported from
    `database.py`, ensuring a single metadata registry.
  - `open_ports` is stored as a JSON-serialised string rather than a separate
    table to keep the schema lean; parse with `json.loads()` when needed.
  - Timestamps use `server_default=func.now()` so SQLite's own clock is the
    source of truth — avoids timezone drift from Python-side `datetime.now()`.
  - Relationships are declared with `lazy="selectin"` so async code can access
    related objects without triggering implicit lazy-loads (which are forbidden
    in async SQLAlchemy sessions).
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


# ═══════════════════════════════════════════════════════════════════════════════
#  Scan
# ═══════════════════════════════════════════════════════════════════════════════

class Scan(Base):
    """
    Represents a single network scan session.

    Columns:
        id            — Auto-incrementing primary key.
        network_cidr  — The target network range (e.g., "192.168.1.0/24").
        status        — Current status: "running", "completed", "failed".
        started_at    — UTC timestamp when the scan started.
        completed_at  — UTC timestamp when the scan finished.
        devices_found — Number of devices discovered in this scan.

    Relationships:
        devices       — The devices discovered during this specific scan.
    """

    __tablename__ = "scans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    network_cidr: Mapped[str] = mapped_column(String(45), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="running")
    devices_found: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # ── Relationships ─────────────────────────────────────────────────────────
    devices: Mapped[list["Device"]] = relationship(
        "Device",
        back_populates="scan",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<Scan id={self.id} network={self.network_cidr} status={self.status}>"


# ═══════════════════════════════════════════════════════════════════════════════
#  Device
# ═══════════════════════════════════════════════════════════════════════════════

class Device(Base):
    """
    Represents a single network endpoint discovered during a specific scan.
    Note: Devices are now per-scan snapshots, so ip_address is not unique globally.

    Columns:
        id            — Auto-incrementing primary key.
        ip_address    — IPv4/IPv6 address (unique, used as natural key).
        mac_address   — Hardware MAC address; may be None for remote hosts.
        hostname      — Reverse-DNS or Nmap banner hostname.
        os_fingerprint — Nmap OS detection string (e.g., "Linux 5.4").
        open_ports    — JSON array of port dicts: [{"port": 22, "proto": "tcp",
                        "service": "ssh", "state": "open"}, …]
        discovered_at — UTC timestamp when the record was first created.
        last_seen_at  — UTC timestamp updated on every subsequent scan.

    Relationships:
        anomaly_events — Zero-or-more AnomalyEvent records linked to this device.
        reports        — Zero-or-more Report records linked to this device.
        scan           — The Scan session this device belongs to.
    """

    __tablename__ = "devices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scan_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("scans.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    ip_address: Mapped[str] = mapped_column(String(45), nullable=False, index=True)
    mac_address: Mapped[Optional[str]] = mapped_column(String(17), nullable=True)
    hostname: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    os_fingerprint: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    device_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    os_version: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Stored as a JSON string: "[{"port": 22, "proto": "tcp", ...}, ...]"
    # Use the `ports` property below for convenient access.
    open_ports: Mapped[str] = mapped_column(Text, nullable=False, default="[]")

    discovered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # ── Relationships ─────────────────────────────────────────────────────────
    scan: Mapped["Scan"] = relationship(
        "Scan",
        back_populates="devices",
        lazy="selectin",
    )
    anomaly_events: Mapped[list["AnomalyEvent"]] = relationship(
        "AnomalyEvent",
        back_populates="device",
        cascade="all, delete-orphan",
        lazy="selectin",  # Safe for async — issues a SELECT IN query
    )
    reports: Mapped[list["Report"]] = relationship(
        "Report",
        back_populates="device",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    # ── Convenience helpers ───────────────────────────────────────────────────

    @property
    def ports(self) -> list[dict]:
        """Return open_ports as a Python list (deserialised from JSON)."""
        try:
            return json.loads(self.open_ports)
        except (ValueError, TypeError):
            return []

    @property
    def port_numbers(self) -> list[int]:
        """Flat list of open port numbers — useful for ML feature extraction."""
        return [
            p["port"]
            for p in self.ports
            if isinstance(p.get("port"), int) and p["port"] > 0
        ]

    def __repr__(self) -> str:
        return f"<Device id={self.id} ip={self.ip_address} os={self.os_fingerprint!r}>"


# ═══════════════════════════════════════════════════════════════════════════════
#  AnomalyEvent
# ═══════════════════════════════════════════════════════════════════════════════

class AnomalyEvent(Base):
    """
    Records a single anomaly detection event flagged by the Isolation Forest.

    An anomaly event is created every time `ml_engine.predict()` returns
    `is_anomalous=True` for a device.  Multiple events per device are expected
    as the model learns more about the network baseline over time.

    Columns:
        id            — Auto-incrementing primary key.
        device_id     — Foreign key → Device.id.
        anomaly_score — Raw Isolation Forest decision score (negative = more
                        anomalous; 0 = boundary; positive = normal).
        description   — Human-readable summary of why this was flagged.
        detected_at   — UTC timestamp of detection.
        acknowledged  — Whether a human operator has reviewed this event.
    """

    __tablename__ = "anomaly_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    device_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("devices.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Isolation Forest score: negative values indicate anomalies
    anomaly_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    description: Mapped[str] = mapped_column(Text, nullable=False, default="")

    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Allows the frontend to mark events as "seen / handled"
    acknowledged: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # ── Relationship ──────────────────────────────────────────────────────────
    device: Mapped["Device"] = relationship(
        "Device",
        back_populates="anomaly_events",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return (
            f"<AnomalyEvent id={self.id} device_id={self.device_id} "
            f"score={self.anomaly_score:.4f} acked={self.acknowledged}>"
        )


# ═══════════════════════════════════════════════════════════════════════════════
#  Report
# ═══════════════════════════════════════════════════════════════════════════════

class Report(Base):
    """
    Stores the output of the dual-LLM analysis pipeline for a specific device.

    Each call to `POST /api/analyze/{device_id}` generates exactly one Report
    row, linking the Attacker-agent's attack-chain narrative and the
    Defender-agent's mitigation strategy to the analysed device.

    Columns:
        id                    — Auto-incrementing primary key.
        device_id             — Foreign key → Device.id.
        anomaly_score         — Isolation Forest score at the time of analysis.
        is_anomalous          — Boolean summary of the ML verdict.
        attacker_chain        — Full text output from the Attacker LLM
                                (qwen2.5-coder) — describes a realistic
                                exploitation chain for the device's findings.
        defender_mitigation   — Full text output from the Defender LLM
                                (qwen2.5) — describes specific hardening steps.
        generated_at          — UTC timestamp when the report was created.
        llm_attacker_model    — Model name used for the attacker agent.
        llm_defender_model    — Model name used for the defender agent.
    """

    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    device_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("devices.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    anomaly_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    is_anomalous: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # Raw LLM outputs — stored as plain text; no length limit (TEXT)
    attacker_chain: Mapped[str] = mapped_column(Text, nullable=False, default="")
    defender_mitigation: Mapped[str] = mapped_column(Text, nullable=False, default="")

    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Audit trail — which model versions produced this report
    llm_attacker_model: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        default="qwen2.5-coder:7b-instruct-q4_0",
    )
    llm_defender_model: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        default="qwen2.5:3b",
    )

    # ── Relationship ──────────────────────────────────────────────────────────
    device: Mapped["Device"] = relationship(
        "Device",
        back_populates="reports",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return (
            f"<Report id={self.id} device_id={self.device_id} "
            f"anomalous={self.is_anomalous}>"
        )
