import React from 'react';
import { Tv, Camera, Thermometer, Laptop, HelpCircle, ChevronRight, Smartphone } from 'lucide-react';
import StatusBadge from '../common/StatusBadge';
import HelpTooltip from '../common/HelpTooltip';

const iconMap = {
  tv: Tv,
  camera: Camera,
  thermometer: Thermometer,
  laptop: Laptop,
  smartphone: Smartphone,
};

const DeviceCard = ({ device }) => {
  const Icon = iconMap[device.icon] || HelpCircle;

  return (
    <div className="bg-surface-1 border border-surface-border p-4 cursor-pointer group hover:border-primary transition-colors duration-[50ms]">
      <div className="flex items-start justify-between mb-3">
        <div className="p-2 bg-surface-0 border border-surface-border">
          <Icon className="w-5 h-5 text-primary" />
        </div>
        <StatusBadge status={device.status} />
      </div>
      
      <div>
        <h3 className="font-display font-semibold text-text-primary group-hover:text-primary transition-colors duration-[50ms]">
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
        <ChevronRight className="w-4 h-4 text-muted group-hover:text-primary group-hover:translate-x-0.5 transition-all duration-[50ms]" />
      </div>
    </div>
  );
};

export default DeviceCard;
