import { formatDate } from '../utils/formatters';

export const fetchDashboardData = async () => {
  const [dashboardRes, anomaliesRes] = await Promise.all([
    fetch('/api/dashboard'),
    fetch('/api/anomalies?acknowledged=false')
  ]);

  if (!dashboardRes.ok || !anomaliesRes.ok) {
    throw new Error('Failed to fetch dashboard data');
  }

  const dashboardData = await dashboardRes.json();
  const unackedAnomalies = await anomaliesRes.json();

  return {
    stats: {
      totalDevices: dashboardData.total_devices,
      vulnerableDevices: dashboardData.unacked_anomalies,
      networkHealth: dashboardData.unacked_anomalies > 0 ? 'Warning' : 'Safe',
      lastScan: dashboardData.latest_scan
    },
    recentAlerts: unackedAnomalies.map(a => ({
      id: a.id,
      device_id: a.device_id,
      type: a.anomaly_score < -0.2 ? 'critical' : 'warning',
      title: 'Suspicious Activity Detected',
      message: a.description,
      time: formatDate(a.detected_at)
    }))
  };
};

export const fetchDevices = async () => {
  const [devicesRes, anomaliesRes] = await Promise.all([
    fetch('/api/devices'),
    fetch('/api/anomalies?acknowledged=false')
  ]);

  if (!devicesRes.ok || !anomaliesRes.ok) {
    throw new Error('Failed to fetch devices');
  }

  const devicesData = await devicesRes.json();
  const unackedAnomalies = await anomaliesRes.json();

  /**
   * Classify device icon using ALL available signals:
   * - OS fingerprint (now a composite: OS | Vendor: X | script output)
   * - Hostname
   * - Open port numbers (e.g. 554=RTSP→camera, 9100=printer, 1883=MQTT IoT)
   * - Service banners (product strings from nmap -sV)
   */
  const getIconForDevice = (device) => {
    const fingerprint = (device.os_fingerprint || '').toLowerCase();
    const hostname = (device.hostname || '').toLowerCase();
    const allText = `${hostname} ${fingerprint}`.toLowerCase();
    
    // Build a set of open port numbers for fast lookup
    const ports = new Set((device.open_ports || []).map(p => p.port));
    // Concatenate all service banners
    const banners = (device.open_ports || [])
      .map(p => `${p.service || ''} ${p.banner || ''}`)
      .join(' ')
      .toLowerCase();
    const fullText = `${allText} ${banners}`;

    // ── Routers / Gateways ────────────────────────────────────────────────
    if (
      fullText.includes('router') || fullText.includes('gateway') ||
      fullText.includes('mikrotik') || fullText.includes('openwrt') ||
      fullText.includes('dd-wrt') || fullText.includes('pfsense') ||
      fullText.includes('cisco') || fullText.includes('netgear') ||
      fullText.includes('asus router') || fullText.includes('tplink') ||
      fullText.includes('tp-link') || fullText.includes('ubiquiti') ||
      // Port 53 (DNS) + 80 strongly suggests a gateway
      (ports.has(53) && ports.has(80))
    ) return 'router';

    // ── Smart TVs / Streaming Devices ─────────────────────────────────────
    if (
      fullText.includes('smart tv') || fullText.includes('smarttv') ||
      fullText.includes('television') ||
      fullText.includes('lg electronics') || fullText.includes('lg webos') ||
      fullText.includes('samsung') && (fullText.includes('tv') || fullText.includes('tizen')) ||
      fullText.includes('sony') && fullText.includes('bravia') ||
      fullText.includes('roku') || fullText.includes('apple tv') ||
      fullText.includes('chromecast') || fullText.includes('fire tv') ||
      fullText.includes('androidtv') || fullText.includes('android tv') ||
      // DIAL protocol (port 8008/8009) is used by Chromecast/Android TV
      ports.has(8008) || ports.has(8009)
    ) return 'tv';

    // ── IP Cameras / DVRs / NVRs ──────────────────────────────────────────
    if (
      fullText.includes('camera') || fullText.includes('webcam') ||
      fullText.includes('hikvision') || fullText.includes('dahua') ||
      fullText.includes('axis') || fullText.includes('reolink') ||
      fullText.includes('nvr') || fullText.includes('dvr') ||
      fullText.includes('ipcam') || fullText.includes('netcam') ||
      // RTSP (554) is the dominant protocol for IP cameras
      ports.has(554) ||
      // Onvif port used by network cameras
      ports.has(8000) && fullText.includes('hikvision')
    ) return 'camera';

    // ── Printers ──────────────────────────────────────────────────────────
    if (
      fullText.includes('printer') || fullText.includes('print server') ||
      fullText.includes('canon') || fullText.includes('hp laserjet') ||
      fullText.includes('hp officejet') || fullText.includes('hp deskjet') ||
      fullText.includes('epson') || fullText.includes('brother') ||
      fullText.includes('xerox') || fullText.includes('lexmark') ||
      // JetDirect (9100) and IPP (631) are printer-specific protocols
      ports.has(9100) || ports.has(631) ||
      banners.includes('jetdirect') || banners.includes('printer')
    ) return 'printer';

    // ── NAS / Storage Devices ─────────────────────────────────────────────
    if (
      fullText.includes('synology') || fullText.includes('qnap') ||
      fullText.includes('nas ') || fullText.includes('diskstation') ||
      fullText.includes('netgear readynas') || fullText.includes('freenas') ||
      fullText.includes('truenas') || fullText.includes('openmediavault') ||
      // Samba (445) on non-Windows or NFS (2049) strongly suggests NAS
      (ports.has(2049)) ||
      (ports.has(445) && !fullText.includes('windows'))
    ) return 'server';

    // ── Smart Home / IoT Hubs & Devices ───────────────────────────────────
    if (
      fullText.includes('thermostat') || fullText.includes('nest') ||
      fullText.includes('ecobee') || fullText.includes('hue') ||
      fullText.includes('philips hue') || fullText.includes('smart plug') ||
      fullText.includes('homekit') || fullText.includes('home assistant') ||
      fullText.includes('zigbee') || fullText.includes('z-wave') ||
      fullText.includes('wemo') || fullText.includes('tuya') ||
      // MQTT is the dominant IoT messaging protocol
      ports.has(1883) || ports.has(8883)
    ) return 'thermometer';

    // ── Game Consoles ─────────────────────────────────────────────────────
    if (
      fullText.includes('playstation') || fullText.includes('xbox') ||
      fullText.includes('nintendo') || fullText.includes('steam link') ||
      // PlayStation Network port
      ports.has(3659)
    ) return 'gamepad';

    // ── Mobile Phones / Tablets ───────────────────────────────────────────
    if (
      fullText.includes('android') || fullText.includes('ios ') ||
      fullText.includes('iphone') || fullText.includes('ipad') ||
      fullText.includes('mobile') || fullText.includes('phone') ||
      fullText.includes('samsung') && !fullText.includes('tv') ||
      fullText.includes('oneplus') || fullText.includes('xiaomi') ||
      fullText.includes('oppo') || fullText.includes('vivo') ||
      fullText.includes('realme') || fullText.includes('huawei') && !fullText.includes('router')
    ) return 'smartphone';

    // ── Laptops / Desktops / Servers ──────────────────────────────────────
    // (Catch-all for anything that looks like a general-purpose computer)
    if (
      fullText.includes('linux') || fullText.includes('ubuntu') ||
      fullText.includes('debian') || fullText.includes('fedora') ||
      fullText.includes('windows') || fullText.includes('macos') ||
      fullText.includes('macbook') || fullText.includes('imac') ||
      fullText.includes('raspberry pi') ||
      // RDP (3389) or SSH (22) strongly implies a managed machine
      ports.has(3389) || ports.has(22)
    ) return 'laptop';

    return 'laptop'; // default fallback
  };

  /**
   * Extract a human-readable device name from all available signals.
   * Priority: hostname > vendor string (from fingerprint) > OS match > fallback
   */
  const getDeviceName = (device) => {
    if (device.hostname) return device.hostname;
    
    const fingerprint = device.os_fingerprint || '';
    
    // Try to extract vendor string from the composite fingerprint ("Vendor: XYZ")
    const vendorMatch = fingerprint.match(/Vendor:\s*([^|]+)/i);
    if (vendorMatch) return vendorMatch[1].trim();

    // Try to extract http-title from script metadata (often the device model name)
    const titleMatch = fingerprint.match(/http-title:\d+:\s*([^|]+)/i);
    if (titleMatch && !titleMatch[1].includes('redirect') && !titleMatch[1].includes('403')) {
      return titleMatch[1].trim();
    }

    // Fall back to first segment of the OS fingerprint (before any pipe)
    const firstSeg = fingerprint.split('|')[0].trim();
    if (firstSeg) return firstSeg.substring(0, 40); // cap length

    return `Device @ ${device.ip_address}`;
  };

  return devicesData.map(device => {
    // Count how many anomalies belong to this device (from current scan)
    const issues = unackedAnomalies.filter(a => a.device_id === device.id).length;
    const hasReports = device.reports && device.reports.length > 0;
    const totalIssues = issues + (device.reports?.length || 0);
    
    let status = 'Safe';
    if (hasReports) {
      status = 'Vulnerable';
    } else if (issues > 0) {
      // Find the worst anomaly score
      const deviceAnomalies = unackedAnomalies.filter(a => a.device_id === device.id);
      const minScore = Math.min(...deviceAnomalies.map(a => a.anomaly_score));
      status = minScore < -0.2 ? 'Critical' : 'Warning';
    }

    return {
      id: device.id,
      name: getDeviceName(device),
      ip: device.ip_address,
      status: status,
      icon: getIconForDevice(device),
      issues: totalIssues,
      lastSeen: formatDate(device.last_seen_at),
      reportId: hasReports ? device.reports[0].id : null
    };
  });
};

export const triggerNetworkScan = async () => {
  const res = await fetch('/api/scan', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({}) });
  if (!res.ok) throw new Error('Failed to start scan');
  return res.json();
};

export const fetchReports = async () => {
  const res = await fetch('/api/reports');
  if (!res.ok) throw new Error('Failed to fetch reports');
  return res.json();
};

export const fetchScans = async () => {
  const res = await fetch('/api/scans');
  if (!res.ok) throw new Error('Failed to fetch scans');
  return res.json();
};

export const fetchScanDetails = async (scanId) => {
  const res = await fetch(`/api/scans/${scanId}`);
  if (!res.ok) throw new Error('Failed to fetch scan details');
  return res.json();
};
