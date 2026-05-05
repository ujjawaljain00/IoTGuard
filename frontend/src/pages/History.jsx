import React from 'react';
import { useNavigate } from 'react-router-dom';
import { History as HistoryIcon, Search, Calendar, Shield, Smartphone } from 'lucide-react';
import { useAPI } from '../hooks/useAPI';
import { fetchScans } from '../services/api';
import LoadingSpinner from '../components/common/LoadingSpinner';
import { formatDate } from '../utils/formatters';

const History = () => {
  const navigate = useNavigate();
  const { data: scans, loading, error } = useAPI(fetchScans);

  if (loading) return <LoadingSpinner message="Loading scan history..." />;
  if (error) return (
    <div className="p-4 bg-error-container/20 text-error border border-error-container">
      {error}
    </div>
  );

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-end">
        <div>
          <h1 className="text-headline-md text-text-heading flex items-center gap-3">
            <HistoryIcon className="w-8 h-8 text-primary" />
            Scan History
          </h1>
          <p className="text-muted mt-1 font-body">Review past network scans and their discovered devices.</p>
        </div>
      </div>

      {scans && scans.length > 0 ? (
        <div className="grid gap-4">
          {scans.map((scan) => (
            <div 
              key={scan.id} 
              onClick={() => navigate(`/history/${scan.id}`)}
              className="bg-surface-1 border border-surface-border p-5 hover:border-primary/50 hover:bg-surface-2 transition-all cursor-pointer group flex flex-col sm:flex-row sm:items-center justify-between gap-4"
            >
              <div className="space-y-2">
                <div className="flex items-center gap-2">
                  <Search className="w-4 h-4 text-primary" />
                  <span className="font-display font-bold text-text-primary tracking-wider">
                    SCAN #{scan.id}
                  </span>
                  <span className={`px-2 py-0.5 text-[10px] font-bold tracking-widest uppercase border ${
                    scan.status === 'completed' ? 'border-status-safe text-status-safe bg-status-safe/10' :
                    scan.status === 'running' ? 'border-status-warning text-status-warning bg-status-warning/10' :
                    'border-status-critical text-status-critical bg-status-critical/10'
                  }`}>
                    {scan.status}
                  </span>
                </div>
                <div className="flex items-center gap-4 text-sm text-muted font-body">
                  <div className="flex items-center gap-1.5">
                    <Calendar className="w-4 h-4" />
                    <span>{formatDate(scan.started_at)}</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <Shield className="w-4 h-4" />
                    <span>{scan.network_cidr}</span>
                  </div>
                </div>
              </div>
              
              <div className="flex items-center gap-4">
                <div className="text-center px-4 py-2 bg-surface-0 border border-surface-border group-hover:border-primary/30 transition-colors">
                  <div className="text-2xl font-display font-bold text-primary">{scan.devices_found}</div>
                  <div className="text-[10px] font-bold tracking-widest text-muted uppercase flex items-center justify-center gap-1">
                    <Smartphone className="w-3 h-3" />
                    Devices
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="flex flex-col items-center justify-center h-[40vh] text-center border border-dashed border-surface-border bg-surface-1/50">
          <HistoryIcon className="w-12 h-12 text-muted mb-4" />
          <h2 className="text-xl font-display font-bold text-text-primary mb-2">No History Found</h2>
          <p className="text-muted max-w-md font-body">
            You haven't run any network scans yet. Go to the Dashboard to initiate your first scan.
          </p>
        </div>
      )}
    </div>
  );
};

export default History;
