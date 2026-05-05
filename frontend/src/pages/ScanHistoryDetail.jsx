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
          const text = `${device.hostname || ''} ${device.os_fingerprint || ''}`.toLowerCase();
          if (text.includes('tv') || text.includes('lg') || text.includes('samsung')) return 'tv';
          if (text.includes('cam') || text.includes('camera')) return 'camera';
          if (text.includes('thermostat') || text.includes('nest')) return 'thermometer';
          if (text.includes('mobile') || text.includes('phone') || text.includes('ios') || text.includes('android')) return 'smartphone';
          return 'laptop';
        };

        const formattedDevices = (scanData.devices || []).map(device => {
          return {
            id: device.id,
            name: device.hostname || device.os_fingerprint || 'Unknown Device',
            ip: device.ip_address,
            status: 'Historical', // Just a placeholder, would need historical anomaly data to be accurate
            icon: getIconForDevice(device),
            issues: 0, 
            lastSeen: formatDate(device.last_seen_at)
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
