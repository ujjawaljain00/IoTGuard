import asyncio
import json
import random
import sys
import os
from datetime import datetime, timezone

# Add parent directory to path to allow importing from backend
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import AsyncSessionLocal, init_db
from models import Scan, Device

# ── DEVICE TEMPLATES ──────────────────────────────────────────────────────────
TEMPLATES = [
    {
        "type": "Smart Camera",
        "os": "Hikvision IP Camera (Linux-based)",
        "os_version": "5.5.0",
        "hostname": "cam-front-door",
        "ports": [
            {"port": 80, "proto": "tcp", "service": "http", "state": "open", "banner": "Hikvision-Webs"},
            {"port": 554, "proto": "tcp", "service": "rtsp", "state": "open", "banner": "RTSP Server"},
            {"port": 8000, "proto": "tcp", "service": "http-alt", "state": "open", "banner": "Hikvision Data"},
        ]
    },
    {
        "type": "Smart Bulb",
        "os": "FreeRTOS",
        "os_version": "10.4.3",
        "hostname": "kasa-bulb-living",
        "ports": [
            {"port": 9999, "proto": "tcp", "service": "tplink-iot", "state": "open", "banner": "TP-Link Proprietary"},
        ]
    },
    {
        "type": "IoT Hub",
        "os": "Philips Hue Bridge (embedded Linux)",
        "os_version": "1.46.194615",
        "hostname": "hue-bridge",
        "ports": [
            {"port": 80, "proto": "tcp", "service": "http", "state": "open", "banner": "nginx"},
            {"port": 443, "proto": "tcp", "service": "https", "state": "open", "banner": "nginx"},
            {"port": 1900, "proto": "udp", "service": "upnp", "state": "open", "banner": "SSD/1.0"},
        ]
    },
    {
        "type": "Smart Thermostat",
        "os": "Google Nest OS",
        "os_version": "6.2-27",
        "hostname": "nest-thermostat",
        "ports": [
            {"port": 80, "proto": "tcp", "service": "http", "state": "open", "banner": "Nest-Web"},
        ]
    },
    {
        "type": "Embedded IoT Device",
        "os": "VxWorks",
        "os_version": "6.9",
        "hostname": "industrial-sensor-01",
        "ports": [
            {"port": 23, "proto": "tcp", "service": "telnet", "state": "open", "banner": "VxWorks login:"},
            {"port": 80, "proto": "tcp", "service": "http", "state": "open", "banner": "Mini-Web"},
        ]
    },
    {
        "type": "Router / Gateway",
        "os": "OpenWrt",
        "os_version": "21.02.3",
        "hostname": "iot-gateway",
        "ports": [
            {"port": 22, "proto": "tcp", "service": "ssh", "state": "open", "banner": "Dropbear sshd"},
            {"port": 80, "proto": "tcp", "service": "http", "state": "open", "banner": "LuCI console"},
            {"port": 53, "proto": "tcp", "service": "dns", "state": "open", "banner": "dnsmasq"},
        ]
    },
    {
        "type": "Linux Server / Computer",
        "os": "Ubuntu",
        "os_version": "22.04 LTS",
        "hostname": "raspberrypi-lab",
        "ports": [
            {"port": 22, "proto": "tcp", "service": "ssh", "state": "open", "banner": "OpenSSH 8.9p1"},
            {"port": 8080, "proto": "tcp", "service": "http-proxy", "state": "open", "banner": "Node.js app"},
        ]
    },
    {
        "type": "Workstation",
        "os": "Microsoft Windows",
        "os_version": "11",
        "hostname": "work-laptop-01",
        "ports": [
            {"port": 135, "proto": "tcp", "service": "msrpc", "state": "open", "banner": None},
            {"port": 445, "proto": "tcp", "service": "microsoft-ds", "state": "open", "banner": "Windows 11 Pro"},
            {"port": 3389, "proto": "tcp", "service": "ms-wbt-server", "state": "open", "banner": "RDP"},
        ]
    },
    {
        "type": "Smart Speaker",
        "os": "Amazon Echo OS",
        "os_version": "FireOS 7.5",
        "hostname": "echo-dot-bedroom",
        "ports": [
            {"port": 8080, "proto": "tcp", "service": "http", "state": "open", "banner": "Amazon-Web-Service"},
        ]
    },
    {
        "type": "Printer",
        "os": "HP LaserJet Firmware",
        "os_version": "20230510",
        "hostname": "office-printer-hp",
        "ports": [
            {"port": 80, "proto": "tcp", "service": "http", "state": "open", "banner": "HP-HTTP-Server"},
            {"port": 443, "proto": "tcp", "service": "https", "state": "open", "banner": "HP-HTTP-Server"},
            {"port": 9100, "proto": "tcp", "service": "jetdirect", "state": "open", "banner": None},
        ]
    }
]

def gen_mac():
    return ":".join(["{:02x}".format(random.randint(0, 255)) for _ in range(6)])

async def seed_lab(count: int = 100):
    print(f"Starting Virtual IoT Lab Seeding: {count} devices...")
    await init_db()
    
    async with AsyncSessionLocal() as db:
        # 1. Create a "Simulation Scan"
        scan = Scan(
            network_cidr="10.0.0.0/24",
            status="completed",
            devices_found=count,
            completed_at=datetime.now(timezone.utc)
        )
        db.add(scan)
        await db.commit()
        await db.refresh(scan)
        
        print(f"Created Scan session #{scan.id}")
        
        # 2. Generate devices
        for i in range(count):
            template = random.choice(TEMPLATES)
            ip = f"10.0.0.{10 + i}"
            mac = gen_mac()
            
            ports = list(template["ports"])
            if random.random() > 0.8:
                ports.append({
                    "port": random.randint(10000, 60000),
                    "proto": "tcp",
                    "service": "unknown",
                    "state": "open",
                    "banner": None
                })
            
            if random.random() > 0.9 and template["type"] != "Embedded IoT Device":
                ports.append({
                    "port": 23,
                    "proto": "tcp",
                    "service": "telnet",
                    "state": "open",
                    "banner": "Custom Backdoor"
                })

            device = Device(
                scan_id=scan.id,
                ip_address=ip,
                mac_address=mac,
                hostname=f"{template['hostname']}-{i:02d}",
                os_fingerprint=f"{template['os']} {template['os_version']}",
                device_type=template["type"],
                os_version=template["os_version"],
                open_ports=json.dumps(ports)
            )
            db.add(device)
            
            if (i + 1) % 10 == 0:
                print(f"  Generated {i + 1}/{count} devices...")
        
        await db.commit()
        print(f"Seeding complete! 100 devices added to Scan #{scan.id}")

if __name__ == "__main__":
    count = 100
    if len(sys.argv) > 1:
        try:
            count = int(sys.argv[1])
        except ValueError:
            pass
            
    asyncio.run(seed_lab(count))
