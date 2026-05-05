import React from 'react';
import { AlertCircle, AlertTriangle, ArrowRight, ShieldCheck } from 'lucide-react';
import { Link } from 'react-router-dom';

const RecentAlerts = ({ alerts }) => {
  if (!alerts || alerts.length === 0) {
    return (
      <div className="bg-surface-1 p-6 text-center h-full flex flex-col justify-center">
        <div className="w-12 h-12 border border-status-safe bg-status-safe/10 flex items-center justify-center mx-auto mb-3">
          <ShieldCheck className="w-6 h-6 text-status-safe" />
        </div>
        <h3 className="font-display font-bold text-text-primary mb-1">ALL CLEAR</h3>
        <p className="text-sm text-muted">No new security issues detected on your network.</p>
      </div>
    );
  }

  return (
    <div className="bg-surface-1 overflow-hidden h-full flex flex-col">
      {/* Header */}
      <div className="px-4 py-3 border-b border-surface-border flex items-center justify-between">
        <h3 className="text-label-caps text-primary">RECENT ALERTS</h3>
        <span className="text-xs font-display font-bold px-2 py-0.5 bg-status-critical/15 text-status-critical border border-status-critical/30">
          {alerts.length} NEW
        </span>
      </div>
      
      {/* Alert List */}
      <div className="flex-1 overflow-y-auto">
        {alerts.map((alert, index) => (
          <div 
            key={alert.id} 
            className={`p-4 flex gap-3 hover:bg-surface-0/50 transition-colors duration-[50ms] ${
              index < alerts.length - 1 ? 'border-b border-surface-divider' : ''
            }`}
          >
            <div className="flex-shrink-0 mt-0.5">
              {alert.type === 'critical' ? (
                <AlertCircle className="w-4 h-4 text-status-critical" />
              ) : (
                <AlertTriangle className="w-4 h-4 text-status-warning" />
              )}
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-display font-semibold text-text-primary truncate">
                {alert.title}
              </p>
              <p className="text-sm text-muted mt-1 line-clamp-2 font-body">
                {alert.message}
              </p>
              <div className="flex items-center gap-4 mt-2">
                <span className="text-xs text-muted-dim font-display">{alert.time}</span>
                <Link 
                  to={`/reports#device-${alert.device_id}`}
                  className="text-xs font-display font-bold text-primary hover:text-primary-bright flex items-center gap-1 tracking-wider uppercase transition-colors duration-[50ms]"
                >
                  Fix it <ArrowRight className="w-3 h-3" />
                </Link>
              </div>
            </div>
          </div>
        ))}
      </div>
      
      {/* Footer */}
      <div className="p-3 border-t border-surface-border text-center">
        <Link 
          to="/reports" 
          className="text-sm font-display font-bold text-primary hover:text-primary-bright tracking-wider uppercase transition-colors duration-[50ms]"
        >
          VIEW ALL REPORTS
        </Link>
      </div>
    </div>
  );
};

export default RecentAlerts;
