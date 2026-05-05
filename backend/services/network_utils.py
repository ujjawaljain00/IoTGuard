"""
IoTGuard Backend — services/network_utils.py
===============================================
Network auto-detection utilities.

Provides functions to automatically discover the host machine's local IP
address and derive the corresponding /24 network CIDR — eliminating the
need for users to manually supply a network range.

Detection Strategy
-------------------
1. Open a UDP socket to a public DNS server (8.8.8.8:53).  No data is
   actually sent — the OS simply selects the outbound interface, which
   reveals the host's LAN IP address.
2. Replace the last octet with `0` and append `/24` to form a standard
   Class-C CIDR block (e.g. 10.217.237.153 → 10.217.237.0/24).
3. Persist the detected network to `ip.json` so it can be inspected or
   overridden manually between runs.

This approach works on Windows, Linux, and macOS without requiring
elevated privileges or external dependencies.
"""

from __future__ import annotations

import json
import logging
import os
import socket
from ipaddress import IPv4Network
from pathlib import Path

logger = logging.getLogger("iotguard.network_utils")

# Path to the persistent IP configuration file (data directory)
_IP_JSON_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "ip.json"


def detect_local_ip() -> str:
    """
    Detect the host machine's local (LAN) IP address.

    Opens a UDP socket aimed at Google Public DNS (8.8.8.8:53).  The OS
    kernel picks the correct outbound interface and assigns it a source
    address — that address is the host's LAN IP.  No packet is actually
    sent, so this works even without internet connectivity on most systems.

    Returns:
        The local IPv4 address as a string (e.g. "10.217.237.153").

    Raises:
        RuntimeError: If the IP cannot be determined.
    """
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            # Connect to an external address — no data is sent
            s.connect(("8.8.8.8", 53))
            local_ip: str = s.getsockname()[0]
        logger.info("🌐  Detected local IP: %s", local_ip)
        return local_ip
    except Exception as exc:
        logger.error("❌  Failed to detect local IP: %s", exc)
        raise RuntimeError(
            "Could not detect local IP address. "
            "Please provide network_cidr manually in the scan request."
        ) from exc


def derive_cidr(ip_address: str, prefix: int = 24) -> str:
    """
    Derive a network CIDR from a host IP address.

    Example:
        derive_cidr("10.217.237.153") → "10.217.237.0/24"

    Args:
        ip_address: A dotted-quad IPv4 address.
        prefix:     Subnet prefix length (default: 24 for a /24 block).

    Returns:
        The network address in CIDR notation (e.g. "10.217.237.0/24").
    """
    network = IPv4Network(f"{ip_address}/{prefix}", strict=False)
    cidr = str(network)
    logger.info("🔗  Derived network CIDR: %s (from %s)", cidr, ip_address)
    return cidr


def get_auto_network_cidr() -> str:
    """
    Full auto-detection pipeline: detect IP → derive CIDR → persist to ip.json.

    This is the primary function called by the scan endpoint when no
    network_cidr is provided in the request body.

    Returns:
        Network CIDR string (e.g. "10.217.237.0/24").
    """
    local_ip = detect_local_ip()
    cidr = derive_cidr(local_ip)

    # Persist to ip.json for visibility and manual override
    _save_to_ip_json(cidr)

    return cidr


def load_ip_json() -> dict | None:
    """
    Load the current contents of ip.json, if it exists and is valid JSON.

    Returns:
        Parsed dict or None if the file doesn't exist / is malformed.
    """
    if not _IP_JSON_PATH.exists():
        return None
    try:
        with open(_IP_JSON_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else None
    except (json.JSONDecodeError, OSError) as exc:
        logger.warning("⚠️  Could not read ip.json: %s", exc)
        return None


def _save_to_ip_json(cidr: str, timeout: int = 2, max_hosts: int = 254) -> None:
    """
    Write the detected network configuration to ip.json.

    Preserves existing timeout/max_hosts values if ip.json already exists,
    only updating the network_cidr field.

    Args:
        cidr:      The auto-detected network CIDR.
        timeout:   Default scan timeout (used only if ip.json doesn't exist).
        max_hosts: Default max hosts (used only if ip.json doesn't exist).
    """
    existing = load_ip_json()
    if existing is not None:
        existing["network_cidr"] = cidr
        data = existing
    else:
        data = {
            "network_cidr": cidr,
            "timeout": timeout,
            "max_hosts": max_hosts,
        }

    try:
        with open(_IP_JSON_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)
        logger.info("💾  Updated ip.json → %s", cidr)
    except OSError as exc:
        logger.warning("⚠️  Could not write ip.json: %s", exc)
