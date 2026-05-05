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

  // Helper to map OS or hostname to icon
  const getIconForDevice = (device) => {
    const text = `${device.hostname || ''} ${device.os_fingerprint || ''}`.toLowerCase();
    if (text.includes('tv') || text.includes('lg') || text.includes('samsung')) return 'tv';
    if (text.includes('cam') || text.includes('camera')) return 'camera';
    if (text.includes('thermostat') || text.includes('nest')) return 'thermometer';
    if (text.includes('mobile') || text.includes('phone') || text.includes('ios') || text.includes('android')) return 'smartphone';
    return 'laptop';
  };

  return devicesData.map(device => {
    // Count how many anomalies belong to this device
    const issues = unackedAnomalies.filter(a => a.device_id === device.id).length;
    
    let status = 'Safe';
    if (issues > 0) {
      // Find the worst anomaly score
      const deviceAnomalies = unackedAnomalies.filter(a => a.device_id === device.id);
      const minScore = Math.min(...deviceAnomalies.map(a => a.anomaly_score));
      status = minScore < -0.2 ? 'Critical' : 'Warning';
    }

    return {
      id: device.id,
      name: device.hostname || device.os_fingerprint || 'Unknown Device',
      ip: device.ip_address,
      status: status,
      icon: getIconForDevice(device),
      issues: issues,
      lastSeen: formatDate(device.last_seen_at)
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
