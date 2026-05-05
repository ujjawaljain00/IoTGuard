import React from 'react';
import { ShieldAlert, Smartphone, Activity } from 'lucide-react';
import HelpTooltip from '../common/HelpTooltip';

const StatCard = ({ title, value, subtitle, icon: Icon, accentColor, tooltip }) => (
  <div className="bg-surface-1 p-5 border-l-2 flex items-start gap-4" style={{ borderLeftColor: accentColor }}>
    <div className="p-2.5 bg-surface-0 border border-surface-border">
      <Icon className="w-5 h-5" style={{ color: accentColor }} />
    </div>
    <div>
      <div className="flex items-center text-label-caps text-muted mb-1.5">
        {title}
        {tooltip && <HelpTooltip text={tooltip} />}
      </div>
      <div className="text-2xl font-display font-bold text-text-primary">{value}</div>
      {subtitle && <div className="text-xs text-muted mt-1 font-body">{subtitle}</div>}
    </div>
  </div>
);

const QuickStats = ({ stats }) => {
  if (!stats) return null;

  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
      <StatCard 
        title="NETWORK HEALTH"
        value={stats.networkHealth}
        subtitle="Based on recent scans"
        icon={Activity}
        accentColor={stats.networkHealth === 'Warning' ? '#f59e0b' : '#22c55e'}
        tooltip="An overall score of your home network's security status."
      />
      <StatCard 
        title="TOTAL DEVICES"
        value={stats.totalDevices}
        subtitle="Connected right now"
        icon={Smartphone}
        accentColor="#ffb347"
        tooltip="All the phones, TVs, laptops, and smart devices connected to your Wi-Fi."
      />
      <StatCard 
        title="VULNERABLE"
        value={stats.vulnerableDevices}
        subtitle="Need your attention"
        icon={ShieldAlert}
        accentColor={stats.vulnerableDevices > 0 ? '#ef4444' : '#888888'}
        tooltip="Devices that might have weak passwords or need updates."
      />
    </div>
  );
};

export default QuickStats;
