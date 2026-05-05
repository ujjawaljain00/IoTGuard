import React from 'react';
import { ShieldCheck, ShieldAlert } from 'lucide-react';
import toast from 'react-hot-toast';
import HelpTooltip from '../common/HelpTooltip';
import ScanningProgressBar from '../common/ScanningProgressBar';
import { triggerNetworkScan } from '../../services/api';

const NetworkHealth = ({ healthStatus, onScanComplete }) => {
  const [isScanning, setIsScanning] = React.useState(false);
  const [scanProgress, setScanProgress] = React.useState(0);
  const isHealthy = healthStatus !== 'Warning' && healthStatus !== 'Critical';

  const handleScan = async () => {
    setIsScanning(true);
    setScanProgress(0);

    // Simulate stepped progress for visual feedback
    const interval = setInterval(() => {
      setScanProgress(prev => {
        if (prev >= 90) { clearInterval(interval); return 90; }
        return prev + Math.random() * 15;
      });
    }, 400);

    try {
      await triggerNetworkScan();
      toast.success('Scan initiated in background...');
    } catch (error) {
      toast.error('Failed to start scan.');
      setIsScanning(false);
      setScanProgress(0);
      clearInterval(interval);
    }
  };

  React.useEffect(() => {
    const handleScanComplete = () => {
      setScanProgress(100);
      setTimeout(() => {
        setIsScanning(false);
        setScanProgress(0);
        if (onScanComplete) onScanComplete();
      }, 500);
    };
    
    window.addEventListener('iotguard:scan_complete', handleScanComplete);
    return () => window.removeEventListener('iotguard:scan_complete', handleScanComplete);
  }, [onScanComplete]);

  return (
    <div className="bg-surface-1 overflow-hidden h-full flex flex-col">
      {/* Header */}
      <div className="px-4 py-3 border-b border-surface-border flex items-center">
        <h3 className="text-label-caps text-primary">NETWORK STATUS</h3>
        <HelpTooltip text="A summary of your home Wi-Fi's safety. We analyze all connected devices to determine this." />
      </div>
      
      {/* Status Display */}
      <div className="p-6 flex-1 flex flex-col items-center justify-center text-center">
        <div className={`w-16 h-16 border-2 flex items-center justify-center mb-4 ${
          isHealthy 
            ? 'border-status-safe bg-status-safe/10' 
            : 'border-status-warning bg-status-warning/10'
        }`}>
          {isHealthy 
            ? <ShieldCheck className="w-8 h-8 text-status-safe" /> 
            : <ShieldAlert className="w-8 h-8 text-status-warning" />
          }
        </div>
        
        <h4 className="text-lg font-display font-bold text-text-primary mb-2">
          {isHealthy ? 'Network Secure' : 'Action Recommended'}
        </h4>
        
        <p className="text-sm text-muted mb-6 max-w-sm font-body">
          {isHealthy 
            ? "No glaring security holes detected. Keep it up."
            : "Devices flagged for review. Usually easy to fix."}
        </p>

        {/* Scanning Progress or Scan Button */}
        {isScanning ? (
          <div className="w-full max-w-xs">
            <ScanningProgressBar progress={scanProgress} />
          </div>
        ) : (
          <button 
            onClick={handleScan}
            className="btn-ghost text-sm"
            id="scan-trigger"
          >
            RUN NEW SCAN
          </button>
        )}
      </div>
    </div>
  );
};

export default NetworkHealth;
