"""
IoTGuard Backend — services/scanner.py
========================================
Real network discovery service using python-nmap.

Uses a **two-phase scan strategy** for speed:
  Phase 1 — Fast ping sweep (-sn -T5) to find alive hosts.
  Phase 2 — Deep scan (-O -sV) only on the alive hosts found in Phase 1,
            with a per-host timeout to prevent hangs.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import nmap

logger = logging.getLogger("iotguard.scanner")

# Maximum time (seconds) Nmap may spend on a single host during the deep scan.
_HOST_TIMEOUT = "30s"


def _phase1_discover_alive(nm: nmap.PortScanner, network_cidr: str) -> list[str]:
    """
    Phase 1: Fast ping sweep to discover which hosts are alive.
    Uses -sn (no port scan) + -T5 (insane timing) for speed.
    Falls back to treating the gateway + local IP as alive if the sweep
    finds nothing (common on mobile hotspots that block ICMP).
    """
    logger.info("📡 Phase 1: Ping sweep on %s …", network_cidr)

    try:
        nm.scan(
            hosts=network_cidr,
            arguments="-sn -T5 --max-retries 0",
        )
    except Exception as e:
        logger.warning("⚠️  Ping sweep failed: %s — will try -Pn fallback", e)
        return []

    alive = list(nm.all_hosts())
    logger.info("📡 Phase 1 complete: %d host(s) responded to ping.", len(alive))

    if not alive:
        # On mobile hotspots the gateway often blocks pings.  Derive the
        # gateway IP (.1) and the local IP (.2) from the CIDR as fallbacks
        # so the deep scan at least tries them with -Pn.
        import ipaddress
        try:
            net = ipaddress.ip_network(network_cidr, strict=False)
            fallback = [str(net.network_address + 1)]  # e.g. x.x.x.1
            # Also include .2 through .5 as likely candidates
            for offset in range(2, min(6, net.num_addresses)):
                fallback.append(str(net.network_address + offset))
            logger.info(
                "📡 No hosts responded to ping. Using fallback IPs: %s",
                ", ".join(fallback),
            )
            return fallback
        except Exception:
            pass

    return alive


def _phase2_deep_scan(
    nm: nmap.PortScanner, alive_hosts: list[str]
) -> list[dict]:
    """
    Phase 2: Run service / OS detection only on hosts known to be alive.
    Uses -Pn (skip host discovery — we already know they're up) and
    --host-timeout to cap time per host.
    """
    targets = " ".join(alive_hosts)
    logger.info(
        "🔬 Phase 2: Deep scan on %d host(s): %s …",
        len(alive_hosts),
        targets,
    )

    try:
        nm.scan(
            hosts=targets,
            arguments=(
                "-Pn "           # Skip discovery, we know they're alive
                "-sV "           # Service version detection
                "-O "            # OS fingerprinting
                "-F "            # Fast — top 100 ports only
                "--open "        # Only report open ports
                "-T4 "           # Aggressive timing
                "--max-retries 1 "
                f"--host-timeout {_HOST_TIMEOUT}"
            ),
        )
    except nmap.PortScannerError as e:
        logger.error(
            "❌ Nmap deep scan failed. Is the nmap binary installed and "
            "added to PATH?  Error: %s",
            e,
        )
        return []
    except Exception as e:
        logger.error("❌ Unexpected scanner error: %s", e)
        return []

    devices: list[dict] = []

    for host in nm.all_hosts():
        # Get basic info
        mac = nm[host]["addresses"].get("mac", None)

        # Nmap often returns [{"name": "", "type": ""}] — treat empty names
        # as missing so we store NULL in the DB rather than an empty string.
        raw_hostname = (
            nm[host]["hostnames"][0]["name"]
            if nm[host]["hostnames"]
            else None
        )
        hostname = raw_hostname or None

        # Extract OS fingerprint (take the highest accuracy match)
        os_match = None
        if "osmatch" in nm[host] and len(nm[host]["osmatch"]) > 0:
            os_match = nm[host]["osmatch"][0]["name"]

        # Extract open ports
        open_ports = []
        for proto in nm[host].all_protocols():
            for port in nm[host][proto]:
                state = nm[host][proto][port]["state"]
                if state == "open":
                    svc = nm[host][proto][port]
                    open_ports.append(
                        {
                            "port": port,
                            "proto": proto,
                            "service": svc.get("name", "unknown"),
                            "state": state,
                            "banner": svc.get("version", "") or None,
                        }
                    )

        devices.append(
            {
                "ip": host,
                "mac": mac,
                "os": os_match,
                "hostname": hostname,
                "open_ports": open_ports,
            }
        )

    return devices


def _run_nmap_scan(network_cidr: str) -> list[dict]:
    """
    Synchronous entry point that orchestrates both scan phases.
    Called from a background thread via ``run_in_executor``.
    """
    logger.info(
        "📡 Starting two-phase Nmap scan on %s …", network_cidr
    )

    nm = nmap.PortScanner()

    # ── Phase 1: who is alive? ────────────────────────────────────────────
    alive = _phase1_discover_alive(nm, network_cidr)

    if not alive:
        logger.warning("⚠️  No alive hosts found on %s.", network_cidr)
        return []

    # ── Phase 2: deep scan alive hosts ────────────────────────────────────
    devices = _phase2_deep_scan(nm, alive)

    logger.info("✅ Scan complete. Found %d active device(s).", len(devices))
    return devices


async def discover_devices(network_cidr: str) -> list[dict]:
    """
    Async wrapper for the Nmap scan to prevent blocking the FastAPI event loop.
    """
    loop = asyncio.get_running_loop()
    # Run the blocking Nmap call in a background thread
    devices = await loop.run_in_executor(None, _run_nmap_scan, network_cidr)
    return devices