import { useNavigate } from 'react-router-dom';
import { Tv, Camera, Thermometer, Laptop, HelpCircle, ChevronRight, Smartphone, FileText, Router, Server, Printer, Gamepad2 } from 'lucide-react';
import StatusBadge from '../common/StatusBadge';
import HelpTooltip from '../common/HelpTooltip';

const iconMap = {
  tv: Tv,
  camera: Camera,
  thermometer: Thermometer,
  laptop: Laptop,
  smartphone: Smartphone,
  router: Router,
  server: Server,
  printer: Printer,
  gamepad: Gamepad2,
};

const DeviceCard = ({ device }) => {
  const navigate = useNavigate();
  const Icon = iconMap[device.icon] || HelpCircle;

  const handleClick = () => {
    if (device.reportId) {
      navigate(`/reports#device-${device.id}`);
    }
  };

  return (
    <div 
      onClick={handleClick}
      className={`bg-surface-1 border border-surface-border p-4 transition-all duration-[50ms] ${
        device.reportId ? 'cursor-pointer hover:border-primary group' : 'cursor-default'
      }`}
    >
      <div className="flex items-start justify-between mb-3">
        <div className="p-2 bg-surface-0 border border-surface-border">
          <Icon className="w-5 h-5 text-primary" />
        </div>
        <StatusBadge status={device.status} />
      </div>
      
      <div>
        <h3 className={`font-display font-semibold text-text-primary transition-colors duration-[50ms] ${
          device.reportId ? 'group-hover:text-primary' : ''
        }`}>
          {device.name}
        </h3>
        <p className="text-code-sm text-muted mt-1 font-display">{device.ip}</p>
      </div>
      
      <div className="mt-3 pt-3 border-t border-surface-divider flex items-center justify-between">
        <div className="text-xs font-body">
          {device.issues > 0 ? (
            <span className="text-status-critical font-medium">{device.issues} issues found</span>
          ) : (
            <span className="text-status-safe font-medium flex items-center gap-1">
              Secure
              <HelpTooltip text="We didn't find any common vulnerabilities on this device." />
            </span>
          )}
        </div>
        {device.reportId && (
          <div className="flex items-center gap-1 text-[10px] font-bold text-primary tracking-widest uppercase opacity-0 group-hover:opacity-100 transition-opacity">
            <FileText className="w-3 h-3" />
            VIEW REPORT
          </div>
        )}
        <ChevronRight className={`w-4 h-4 text-muted transition-all duration-[50ms] ${
          device.reportId ? 'group-hover:text-primary group-hover:translate-x-0.5' : 'opacity-0'
        }`} />
      </div>
    </div>
  );
};

export default DeviceCard;
