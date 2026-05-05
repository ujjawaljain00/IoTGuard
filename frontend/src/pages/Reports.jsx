import React from 'react';
import { ShieldAlert, CheckCircle, Clock, Swords, ShieldCheck } from 'lucide-react';
import { useAPI } from '../hooks/useAPI';
import { fetchReports } from '../services/api';
import LoadingSpinner from '../components/common/LoadingSpinner';
import TerminalOutput from '../components/common/TerminalOutput';
import { formatDate } from '../utils/formatters';

const Reports = () => {
  const { data: reports, loading, error } = useAPI(fetchReports);

  if (loading) return <LoadingSpinner message="Loading your security reports..." />;
  if (error) return (
    <div className="p-4 bg-error-container/20 text-error border border-error-container">
      {error}
    </div>
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-headline-md text-text-heading">Security Reports</h1>
        <p className="text-muted mt-1 font-body">Detailed analysis and mitigation steps for detected anomalies.</p>
      </div>

      {reports && reports.length > 0 ? (
        <div className="space-y-6">
          {reports.map((report) => (
            <div key={report.id} className="bg-surface-1 overflow-hidden border border-surface-border">
              {/* Report Header */}
              <div className="bg-status-critical/10 border-b border-status-critical/20 p-4 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <ShieldAlert className="w-5 h-5 text-status-critical" />
                  <div>
                    <h3 className="font-display font-bold text-text-primary">
                      Vulnerability — Device #{report.device_id}
                    </h3>
                    <p className="text-sm text-status-warning mt-0.5 font-display">
                      Anomaly Score: {report.anomaly_score.toFixed(4)}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-1.5 text-sm text-muted font-display">
                  <Clock className="w-4 h-4" />
                  <span>{formatDate(report.generated_at)}</span>
                </div>
              </div>
              
              {/* Report Body */}
              <div className="p-6 space-y-6">
                {/* Attacker Chain */}
                <div>
                  <div className="flex items-center gap-2 mb-3">
                    <Swords className="w-4 h-4 text-status-critical" />
                    <h4 className="text-label-caps text-status-critical">ATTACKER EXPLOIT CHAIN</h4>
                  </div>
                  <TerminalOutput 
                    title="EXPLOIT SIMULATION" 
                    lines={report.attacker_chain 
                      ? report.attacker_chain.split('\n').map(line => ({ 
                          text: line, 
                          type: line.includes('CRITICAL') || line.includes('exploit') ? 'error' : 
                                line.includes('WARNING') ? 'warning' : 'default' 
                        }))
                      : []} 
                  />
                </div>

                {/* Defender Mitigation */}
                <div>
                  <div className="flex items-center gap-2 mb-3">
                    <ShieldCheck className="w-4 h-4 text-status-safe" />
                    <h4 className="text-label-caps text-status-safe">DEFENDER MITIGATION</h4>
                  </div>
                  <div className="bg-surface-0 border border-surface-border p-4 text-sm text-text-primary whitespace-pre-wrap font-body leading-relaxed">
                    {report.defender_mitigation}
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="flex flex-col items-center justify-center h-[40vh] text-center">
          <div className="p-4 border border-status-safe bg-status-safe/10 mb-4">
            <CheckCircle className="w-10 h-10 text-status-safe" />
          </div>
          <h2 className="text-xl font-display font-bold text-text-primary mb-2">No Reports Found</h2>
          <p className="text-muted max-w-md font-body">
            Your network is looking secure. No actionable vulnerabilities detected.
          </p>
        </div>
      )}
    </div>
  );
};

export default Reports;
