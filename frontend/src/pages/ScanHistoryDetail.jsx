import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Calendar, Shield, Smartphone } from 'lucide-react';
import { fetchScanDetails } from '../services/api';
import DeviceList from '../components/devices/DeviceList';
import LoadingSpinner from '../components/common/LoadingSpinner';
import { formatDate } from '../utils/formatters';

const ScanHistoryDetail = () => {
  const { scanId } = useParams();
  const navigate = useNavigate();
  const [scan, setScan] = useState(null);
  const [devices, setDevices] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const loadData = async () => {
      try {
        setLoading(true);
        const scanData = await fetchScanDetails(scanId);
        setScan(scanData);
        
        // Transform devices using the same logic as fetchDevices
        // Since we don't have historical anomalies endpoint yet, we'll 
        // approximate it or just show the devices.
        // For a full implementation, we'd fetch historical anomalies too.
        
        const getIconForDevice = (device) => {
          const fingerprint = (device.os_fingerprint || '').toLowerCase();
          const hostname = (device.hostname || '').toLowerCase();
          const fullText = `${hostname} ${fingerprint}`.toLowerCase();
          const ports = new Set((device.open_ports || []).map(p => p.port));
          const banners = (device.open_ports || []).map(p => `${p.service || ''} ${p.banner || ''}`).join(' ').toLowerCase();
          const all = `${fullText} ${banners}`;

          if (all.includes('router') || all.includes('gateway') || all.includes('mikrotik') || all.includes('cisco') || all.includes('openwrt') || (ports.has(53) && ports.has(80))) return 'router';
          if (all.includes('smart tv') || all.includes('lg webos') || all.includes('tizen') || all.includes('bravia') || all.includes('roku') || all.includes('chromecast') || ports.has(8008) || ports.has(8009)) return 'tv';
          if (all.includes('camera') || all.includes('hikvision') || all.includes('dahua') || all.includes('reolink') || all.includes('nvr') || all.includes('dvr') || ports.has(554)) return 'camera';
          if (all.includes('printer') || all.includes('canon') || all.includes('epson') || all.includes('hp laserjet') || all.includes('brother') || ports.has(9100) || ports.has(631)) return 'printer';
          if (all.includes('synology') || all.includes('qnap') || all.includes('diskstation') || all.includes('freenas') || all.includes('truenas') || ports.has(2049)) return 'server';
          if (all.includes('thermostat') || all.includes('nest') || all.includes('hue') || all.includes('zigbee') || all.includes('tuya') || ports.has(1883) || ports.has(8883)) return 'thermometer';
          if (all.includes('playstation') || all.includes('xbox') || all.includes('nintendo') || ports.has(3659)) return 'gamepad';
          if (all.includes('android') || all.includes('iphone') || all.includes('ipad') || all.includes('mobile') || all.includes('phone') || all.includes('samsung') && !all.includes('tv') || all.includes('xiaomi') || all.includes('oneplus')) return 'smartphone';
          if (all.includes('linux') || all.includes('ubuntu') || all.includes('windows') || all.includes('macos') || all.includes('raspberry pi') || ports.has(22) || ports.has(3389)) return 'laptop';
          return 'laptop';
        };

        const getDeviceName = (device) => {
          if (device.hostname) return device.hostname;
          const fingerprint = device.os_fingerprint || '';
          const vendorMatch = fingerprint.match(/Vendor:\s*([^|]+)/i);
          if (vendorMatch) return vendorMatch[1].trim();
          const titleMatch = fingerprint.match(/http-title:\d+:\s*([^|]+)/i);
          if (titleMatch && !titleMatch[1].includes('redirect') && !titleMatch[1].includes('403')) return titleMatch[1].trim();
          const firstSeg = fingerprint.split('|')[0].trim();
          if (firstSeg) return firstSeg.substring(0, 40);
          return `Device @ ${device.ip_address}`;
        };

        const formattedDevices = (scanData.devices || []).map(device => {
          const hasReports = device.reports && device.reports.length > 0;
          const issueCount = (device.reports?.length || 0) + (device.anomaly_events?.length || 0);
          
          return {
            id: device.id,
            name: getDeviceName(device),
            ip: device.ip_address,
            status: hasReports ? 'Vulnerable' : 'Secure',
            icon: getIconForDevice(device),
            issues: issueCount,
            lastSeen: formatDate(device.last_seen_at),
            reportId: hasReports ? device.reports[0].id : null
          };
        });

        setDevices(formattedDevices);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    if (scanId) {
      loadData();
    }
  }, [scanId]);

  if (loading) return <LoadingSpinner message={`Loading details for Scan #${scanId}...`} />;
  if (error) return (
    <div className="space-y-4">
      <button 
        onClick={() => navigate('/history')}
        className="flex items-center gap-2 text-primary hover:text-primary-light transition-colors text-sm font-display font-bold tracking-widest"
      >
        <ArrowLeft className="w-4 h-4" /> BACK TO HISTORY
      </button>
      <div className="p-4 bg-error-container/20 text-error border border-error-container">
        {error}
      </div>
    </div>
  );

  return (
    <div className="space-y-6">
      {/* Header section with back button */}
      <div>
        <button 
          onClick={() => navigate('/history')}
          className="flex items-center gap-2 text-primary hover:text-primary-light transition-colors text-sm font-display font-bold tracking-widest mb-4"
        >
          <ArrowLeft className="w-4 h-4" /> BACK TO HISTORY
        </button>
        
        <div className="flex flex-col md:flex-row md:justify-between md:items-end gap-4">
          <div>
            <h1 className="text-headline-md text-text-heading flex items-center gap-3">
              Scan #{scan?.id} Results
            </h1>
            <div className="flex items-center gap-4 mt-2 text-muted font-body text-sm">
              <span className="flex items-center gap-1.5"><Calendar className="w-4 h-4"/> {formatDate(scan?.started_at)}</span>
              <span className="flex items-center gap-1.5"><Shield className="w-4 h-4"/> {scan?.network_cidr}</span>
            </div>
          </div>
          <span className="bg-surface-2 text-text-primary px-3 py-1 text-sm font-display font-bold border border-surface-border tracking-wider flex items-center gap-2">
            <Smartphone className="w-4 h-4"/> {devices.length} DEVICES
          </span>
        </div>
      </div>

      <DeviceList devices={devices} />
    </div>
  );
};

export default ScanHistoryDetail;
