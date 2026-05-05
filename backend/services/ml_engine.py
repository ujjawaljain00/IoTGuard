"""
IoTGuard Backend — services/ml_engine.py
==========================================
Isolation Forest anomaly detection engine.

Feature Engineering
--------------------
Each Device record is converted to a fixed-length numeric feature vector:
  [num_open_ports, has_telnet, has_ssh, has_rtsp, has_mqtt,
   has_http, has_https, port_entropy, os_risk_score]

The model is trained on the full device population; a low (negative)
decision score indicates the device deviates from the baseline and is
flagged as anomalous.
"""

from __future__ import annotations

import asyncio
import logging
import math
import os
from typing import TYPE_CHECKING

import joblib
import numpy as np
from sklearn.ensemble import IsolationForest

from core.config import settings

if TYPE_CHECKING:
    from models import Device

logger = logging.getLogger("iotguard.ml_engine")

# ── High-risk ports (presence → elevated risk score in feature vector) ─────────
TELNET_PORT   = 23
SSH_PORT      = 22
RTSP_PORT     = 554
MQTT_PORT     = 1883
HTTP_PORT     = 80
HTTPS_PORT    = 443

# Map OS keywords → numeric risk score (higher = riskier baseline)
_OS_RISK: dict[str, float] = {
    "vxworks": 0.9,
    "freertos": 0.8,
    "openwrt": 0.7,
    "raspbian": 0.5,
    "ubuntu": 0.4,
    "windows": 0.6,
    "android": 0.5,
}


def _extract_features(device: "Device") -> list[float]:
    """Convert a Device ORM instance to a numeric feature vector."""
    port_nums = set(device.port_numbers)
    num_ports = len(port_nums)

    # Binary presence flags for high-risk services
    has_telnet = float(TELNET_PORT in port_nums)
    has_ssh    = float(SSH_PORT    in port_nums)
    has_rtsp   = float(RTSP_PORT   in port_nums)
    has_mqtt   = float(MQTT_PORT   in port_nums)
    has_http   = float(HTTP_PORT   in port_nums)
    has_https  = float(HTTPS_PORT  in port_nums)

    # Shannon entropy of port numbers — high entropy = unusual port mix
    if port_nums:
        probs = [1.0 / num_ports] * num_ports
        entropy = abs(-sum(p * math.log2(p) for p in probs))
    else:
        entropy = 0.0

    # OS risk score
    os_str = (device.os_fingerprint or "").lower()
    os_risk = next((v for k, v in _OS_RISK.items() if k in os_str), 0.3)

    return [
        num_ports,
        has_telnet,
        has_ssh,
        has_rtsp,
        has_mqtt,
        has_http,
        has_https,
        entropy,
        os_risk,
    ]


async def train(devices: list["Device"]) -> dict:
    """
    Train an Isolation Forest on the current device population and persist
    the fitted model to disk.

    Runs in a thread pool executor to avoid blocking the event loop during
    the (synchronous) scikit-learn fit call.

    Returns:
        Dict with keys: samples, model_path
    """
    def _fit() -> dict:
        X = np.array([_extract_features(d) for d in devices])
        model = IsolationForest(
            n_estimators=200,
            contamination=settings.ML_CONTAMINATION,
            random_state=42,
            n_jobs=-1,
        )
        model.fit(X)
        os.makedirs(os.path.dirname(settings.ML_MODEL_PATH), exist_ok=True)
        joblib.dump(model, settings.ML_MODEL_PATH)
        return {"samples": len(X), "model_path": settings.ML_MODEL_PATH}

    loop = asyncio.get_running_loop()
    result = await loop.run_in_executor(None, _fit)
    logger.info("✅  IsolationForest trained on %d samples.", result["samples"])
    return result


async def predict(device: "Device") -> tuple[float, bool]:
    """
    Score a single device using the persisted Isolation Forest model.

    Returns:
        (anomaly_score: float, is_anomalous: bool)
        Score < 0 → anomalous; score > 0 → normal.

    Falls back to a heuristic score if the model file doesn't exist yet.
    """
    if not os.path.exists(settings.ML_MODEL_PATH):
        logger.warning("⚠️  Model not found at %s — using heuristic fallback.", settings.ML_MODEL_PATH)
        # Heuristic: flag if Telnet is open
        is_anomalous = TELNET_PORT in set(device.port_numbers)
        return (-0.5 if is_anomalous else 0.3), is_anomalous

    def _score() -> tuple[float, bool]:
        model: IsolationForest = joblib.load(settings.ML_MODEL_PATH)
        X = np.array([_extract_features(device)])
        score = float(model.decision_function(X)[0])
        is_anomalous = model.predict(X)[0] == -1
        return score, is_anomalous

    loop = asyncio.get_running_loop()
    score, is_anomalous = await loop.run_in_executor(None, _score)
    logger.info(
        "🔎  Device %s → score=%.4f  anomalous=%s",
        device.ip_address, score, is_anomalous,
    )
    return score, is_anomalous
