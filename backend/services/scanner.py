"""
IoTGuard Backend — services/scanner.py
========================================
Real network discovery service using python-nmap.

Uses a **two-phase scan strategy** for speed:
  Phase 1 — Fast ping sweep (-sn -T5) to find alive hosts.
  Phase 2 — Deep identification scan (-sV -sC -O) only on alive hosts,
            using NSE scripts for rich device fingerprinting.
"""

from __future__ import annotations

import asyncio
import logging
import re
from typing import Any

import nmap

logger = logging.getLogger("iotguard.scanner")

# Maximum time (seconds) Nmap may spend on a single host during the deep scan.
# Raised to 60s to allow NSE scripts (http-title, upnp-info, etc.) to complete.
_HOST_TIMEOUT = "60s"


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


def _extract_script_metadata(host_data: dict) -> str:
    """
    Extracts useful device identification strings from Nmap NSE script output.

    NSE scripts like http-title, http-server-header, snmp-sysdescr, and
    upnp-info produce human-readable strings that reliably identify device
    types (e.g., "Hikvision DVR", "Philips Hue", "Canon MG5700 series").

    Returns a pipe-separated string of key findings, or empty string if none.
    """
    metadata_parts: list[str] = []

    # Per-host scripts (e.g. upnp-info, smb-os-discovery)
    host_scripts = host_data.get("hostscript", [])
    for script in host_scripts:
        name = script.get("id", "")
        output = (script.get("output") or "").strip()
        if not output:
            continue
        # Truncate very long outputs; take first meaningful line
        first_line = output.split("\n")[0].strip()
        if len(first_line) > 2:
            metadata_parts.append(f"{name}: {first_line}")

    # Per-port scripts (e.g. http-title, banner)
    for proto in ["tcp", "udp"]:
        ports_data = host_data.get(proto, {})
        for port_num, port_info in ports_data.items():
            script_data = port_info.get("script", {})
            for script_name, output in script_data.items():
                output = (output or "").strip()
                if not output:
                    continue
                first_line = output.split("\n")[0].strip()
                if len(first_line) > 2:
                    metadata_parts.append(f"{script_name}:{port_num}: {first_line}")

    return " | ".join(metadata_parts[:8])  # cap to 8 entries to stay concise


def _identify_device(
    vendor_str: str | None, os_match: str | None, script_metadata: str | None, open_ports: list[dict]
) -> tuple[str | None, str | None]:
    """
    Heuristic engine to determine specific device type and OS version.
    """
    device_type = "Unknown Device"
    os_version = "Unknown"

    metadata = (script_metadata or "").lower()
    os_str = (os_match or "").lower()
    vendor = (vendor_str or "").lower()
    port_nums = [p["port"] for p in open_ports]
    services = [p["service"].lower() for p in open_ports]

    # ── 1. Device Type Heuristics ──────────────────────────────────────────
    if any(s in ["rtsp", "ippp"] for s in services) or "camera" in metadata or "hikvision" in vendor:
        device_type = "Smart Camera"
    elif any(s in ["upnp", "dlna"] for s in services) or "hue" in metadata or "bridge" in metadata:
        device_type = "IoT Hub"
    elif 9100 in port_nums or "printer" in metadata or "hp" in vendor:
        device_type = "Printer"
    elif "thermostat" in metadata or "nest" in metadata:
        device_type = "Smart Thermostat"
    elif "echo" in metadata or "alexa" in metadata or "google home" in metadata:
        device_type = "Smart Speaker"
    elif "windows" in os_str:
        device_type = "Workstation"
    elif "android" in os_str or "ios" in os_str or "iphone" in metadata:
        device_type = "Mobile Device"
    elif "openwrt" in os_str or "dd-wrt" in os_str or 53 in port_nums:
        device_type = "Router / Gateway"
    elif "linux" in os_str:
        device_type = "Linux Server / Computer"
    elif "vxworks" in os_str or "freertos" in os_str:
        device_type = "Embedded IoT Device"

    # ── 2. OS Version Heuristics ───────────────────────────────────────────
    # Try to find common version patterns like "Linux 5.4", "Windows 11", "Android 12"
    version_match = re.search(r"(\d+(\.\d+)+|\s\d+)", os_match or "")
    if version_match:
        os_version = version_match.group(1).strip()
    
    # Refine Windows version
    if "windows 11" in os_str:
        os_version = "11"
    elif "windows 10" in os_str:
        os_version = "10"
    
    # Refine OpenWrt version
    if "openwrt" in os_str:
        ovm = re.search(r"openwrt\s(\d+\.\d+)", os_str)
        if ovm:
            os_version = ovm.group(1)

    return device_type, os_version


def _phase2_deep_scan(
    nm: nmap.PortScanner, alive_hosts: list[str]
) -> list[dict]:
    """
    Phase 2: Run comprehensive service/OS detection on hosts known to be alive.

    Improvements over the previous fast scan:
      - Removed -F (fast/top-100 ports) → now scans top 1000 ports
      - Added -sC (default NSE scripts) → extracts HTTP titles, device banners,
        UPnP info, SNMP descriptions, and more for precise device identification
      - --version-intensity 7 → maximum version probe depth
      - Host timeout raised to 60s to allow NSE scripts to complete
    """
    targets = " ".join(alive_hosts)
    logger.info(
        "🔬 Phase 2: Deep identification scan on %d host(s): %s …",
        len(alive_hosts),
        targets,
    )

    try:
        nm.scan(
            hosts=targets,
            arguments=(
                "-Pn "              # Skip discovery — hosts confirmed alive in Phase 1
                "-sV "              # Service/version detection
                "-sC "              # Default NSE scripts (http-title, banner, upnp-info, etc.)
                "-O "               # OS fingerprinting
                "--version-intensity 7 "   # Maximum version probe depth
                "--open "           # Only report open ports
                "-T4 "              # Aggressive timing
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
        host_data = nm[host]

        # ── Basic info ────────────────────────────────────────────────────
        mac = host_data["addresses"].get("mac", None)

        # Nmap often returns [{"name": "", "type": ""}] — treat empty names
        # as missing so we store NULL in the DB rather than an empty string.
        raw_hostname = (
            host_data["hostnames"][0]["name"]
            if host_data["hostnames"]
            else None
        )
        hostname = raw_hostname if raw_hostname else None

        # ── OS fingerprint ───────────────────────────────────────────────
        # Take the highest accuracy match; fall back to vendor from MAC OUI.
        os_match = None
        if "osmatch" in host_data and len(host_data["osmatch"]) > 0:
            os_match = host_data["osmatch"][0]["name"]

        # ── MAC Vendor (OUI lookup built into Nmap) ──────────────────────
        mac_vendor = host_data["addresses"].get("vendor", {})
        vendor_str = None
        if mac and mac_vendor:
            vendor_str = mac_vendor.get(mac)

        # ── NSE Script metadata ──────────────────────────────────────────
        # Key improvement: capture device-specific strings from HTTP titles,
        # UPnP, SNMP, banners etc. to identify device type and software config.
        script_metadata = _extract_script_metadata(host_data)

        # Build a composite OS/device description combining all available signals
        device_description_parts = []
        if os_match:
            device_description_parts.append(os_match)
        if vendor_str:
            device_description_parts.append(f"Vendor: {vendor_str}")
        if script_metadata:
            device_description_parts.append(script_metadata)

        final_os_fingerprint = " | ".join(device_description_parts) if device_description_parts else None

        # ── Open Ports ───────────────────────────────────────────────────
        open_ports = []
        for proto in host_data.all_protocols():
            for port in host_data[proto]:
                state = host_data[proto][port]["state"]
                if state == "open":
                    svc = host_data[proto][port]
                    # Combine product + version + extrainfo for richer banners
                    version = svc.get("version", "") or ""
                    extrainfo = svc.get("extrainfo", "") or ""
                    product = svc.get("product", "") or ""
                    banner_parts = [p for p in [product, version, extrainfo] if p]
                    banner = " ".join(banner_parts) or None

                    open_ports.append(
                        {
                            "port": port,
                            "proto": proto,
                            "service": svc.get("name", "unknown"),
                            "state": state,
                            "banner": banner,
                        }
                    )

        # ── Enhanced Identification ──────────────────────────────────────
        device_type, os_version = _identify_device(
            vendor_str, os_match, script_metadata, open_ports
        )

        devices.append(
            {
                "ip": host,
                "mac": mac,
                "os": final_os_fingerprint,
                "hostname": hostname,
                "device_type": device_type,
                "os_version": os_version,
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

    # ── Phase 2: deep identification scan on alive hosts ──────────────────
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