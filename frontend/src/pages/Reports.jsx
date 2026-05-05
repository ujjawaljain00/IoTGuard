import React, { useEffect, useMemo } from 'react';
import { useLocation } from 'react-router-dom';
import { ShieldAlert, CheckCircle, Clock, Swords, ShieldCheck, AlertTriangle } from 'lucide-react';
import { useAPI } from '../hooks/useAPI';
import { fetchReports } from '../services/api';
import LoadingSpinner from '../components/common/LoadingSpinner';
import { formatDate } from '../utils/formatters';

// ── Lightweight Markdown → HTML Renderer ──────────────────────────────────────
// Converts the structured Markdown output from our LLM agents into rich HTML.
// Handles: ### headers, **bold**, `code`, ```, - lists, numbered lists, --- hr
function renderMarkdown(text) {
  if (!text) return '';

  const lines = text.split('\n');
  const htmlParts = [];
  let inList = false;
  let listType = null; // 'ul' or 'ol'
  let inCodeBlock = false;
  let codeBuffer = [];

  const closePendingList = () => {
    if (inList) {
      htmlParts.push(listType === 'ol' ? '</ol>' : '</ul>');
      inList = false;
      listType = null;
    }
  };

  const inlineFormat = (line) => {
    return line
      .replace(/`([^`]+)`/g, '<code>$1</code>')
      .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
      .replace(/\*([^*]+)\*/g, '<em>$1</em>');
  };

  for (const rawLine of lines) {
    const line = rawLine;

    // Code block toggle
    if (line.trim().startsWith('```')) {
      if (inCodeBlock) {
        htmlParts.push(`<pre><code>${codeBuffer.join('\n')}</code></pre>`);
        codeBuffer = [];
        inCodeBlock = false;
      } else {
        closePendingList();
        inCodeBlock = true;
      }
      continue;
    }

    if (inCodeBlock) {
      codeBuffer.push(line.replace(/</g, '&lt;').replace(/>/g, '&gt;'));
      continue;
    }

    // Horizontal rule
    if (line.trim().match(/^-{3,}$/) || line.trim().match(/^\*{3,}$/)) {
      closePendingList();
      htmlParts.push('<hr/>');
      continue;
    }

    // Headers
    if (line.trim().startsWith('### ')) {
      closePendingList();
      htmlParts.push(`<h3>${inlineFormat(line.trim().slice(4))}</h3>`);
      continue;
    }
    if (line.trim().startsWith('## ')) {
      closePendingList();
      htmlParts.push(`<h3>${inlineFormat(line.trim().slice(3))}</h3>`);
      continue;
    }

    // Unordered list item
    if (line.trim().match(/^[-*]\s+/)) {
      if (!inList || listType !== 'ul') {
        closePendingList();
        htmlParts.push('<ul>');
        inList = true;
        listType = 'ul';
      }
      htmlParts.push(`<li>${inlineFormat(line.trim().replace(/^[-*]\s+/, ''))}</li>`);
      continue;
    }

    // Ordered list item
    if (line.trim().match(/^\d+\.\s+/)) {
      if (!inList || listType !== 'ol') {
        closePendingList();
        htmlParts.push('<ol>');
        inList = true;
        listType = 'ol';
      }
      htmlParts.push(`<li>${inlineFormat(line.trim().replace(/^\d+\.\s+/, ''))}</li>`);
      continue;
    }

    // Blank line
    if (line.trim() === '') {
      closePendingList();
      continue;
    }

    // Regular paragraph
    closePendingList();
    htmlParts.push(`<p>${inlineFormat(line)}</p>`);
  }

  closePendingList();
  if (inCodeBlock && codeBuffer.length > 0) {
    htmlParts.push(`<pre><code>${codeBuffer.join('\n')}</code></pre>`);
  }

  return htmlParts.join('\n');
}

// ── Risk Badge Component ──────────────────────────────────────────────────────
const RiskBadge = ({ text }) => {
  const upper = (text || '').toUpperCase();
  if (upper.includes('CRITICAL')) {
    return (
      <span className="inline-flex items-center gap-1.5 px-3 py-1 bg-status-critical/15 border border-status-critical/30 text-status-critical font-display text-[11px] font-bold tracking-widest uppercase">
        <AlertTriangle className="w-3.5 h-3.5" /> CRITICAL
      </span>
    );
  }
  if (upper.includes('HIGH')) {
    return (
      <span className="inline-flex items-center gap-1.5 px-3 py-1 bg-status-warning/15 border border-status-warning/30 text-status-warning font-display text-[11px] font-bold tracking-widest uppercase">
        <AlertTriangle className="w-3.5 h-3.5" /> HIGH
      </span>
    );
  }
  if (upper.includes('MEDIUM')) {
    return (
      <span className="inline-flex items-center gap-1.5 px-3 py-1 bg-primary/15 border border-primary/30 text-primary font-display text-[11px] font-bold tracking-widest uppercase">
        MEDIUM
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1.5 px-3 py-1 bg-status-safe/15 border border-status-safe/30 text-status-safe font-display text-[11px] font-bold tracking-widest uppercase">
      LOW
    </span>
  );
};

// ── Detect risk from attacker chain text ──────────────────────────────────────
function detectRisk(attackerChain) {
  if (!attackerChain) return null;
  const upper = attackerChain.toUpperCase();
  if (upper.includes('**CRITICAL**') || upper.includes('RISK RATING') && upper.includes('CRITICAL')) return 'CRITICAL';
  if (upper.includes('**HIGH**') || upper.includes('RISK RATING') && upper.includes('HIGH')) return 'HIGH';
  if (upper.includes('**MEDIUM**')) return 'MEDIUM';
  if (upper.includes('**LOW**')) return 'LOW';
  return null;
}

// ═══════════════════════════════════════════════════════════════════════════════
const Reports = () => {
  const { data: reports, loading, error } = useAPI(fetchReports);
  const location = useLocation();

  useEffect(() => {
    if (!loading && reports && reports.length > 0 && location.hash) {
      const id = location.hash.replace('#', '');
      const element = document.getElementById(id);
      if (element) {
        // Small delay to ensure DOM has painted the list
        setTimeout(() => {
          element.scrollIntoView({ behavior: 'smooth', block: 'center' });
          // Optional highlight effect
          element.classList.add('ring-2', 'ring-primary', 'transition-all', 'duration-500');
          setTimeout(() => {
            element.classList.remove('ring-2', 'ring-primary');
          }, 2000);
        }, 100);
      }
    }
  }, [loading, reports, location.hash]);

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
        <div className="space-y-8">
          {reports.map((report) => {
            const risk = detectRisk(report.attacker_chain);
            return (
              <div 
                key={report.id} 
                id={`device-${report.device_id}`}
                className="bg-surface-1 overflow-hidden border border-surface-border scroll-mt-24"
              >
                {/* Report Header */}
                <div className="bg-status-critical/10 border-b border-status-critical/20 p-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
                  <div className="flex items-center gap-3">
                    <ShieldAlert className="w-5 h-5 text-status-critical flex-shrink-0" />
                    <div>
                      <h3 className="font-display font-bold text-text-primary">
                        Vulnerability Report — Device #{report.device_id}
                      </h3>
                      <div className="flex items-center gap-3 mt-1">
                        <span className="text-sm text-status-warning font-display">
                          Anomaly Score: {report.anomaly_score.toFixed(4)}
                        </span>
                        {risk && <RiskBadge text={risk} />}
                      </div>
                    </div>
                  </div>
                  <div className="flex items-center gap-1.5 text-sm text-muted font-display flex-shrink-0">
                    <Clock className="w-4 h-4" />
                    <span>{formatDate(report.generated_at)}</span>
                  </div>
                </div>
                
                {/* Report Body */}
                <div className="p-6 space-y-6">
                  {/* Attacker Chain */}
                  <div>
                    <div className="flex items-center gap-2 mb-4">
                      <div className="w-8 h-8 bg-status-critical/10 border border-status-critical/20 flex items-center justify-center">
                        <Swords className="w-4 h-4 text-status-critical" />
                      </div>
                      <div>
                        <h4 className="text-label-caps text-status-critical">ATTACKER EXPLOIT CHAIN</h4>
                        <p className="text-[10px] text-muted font-display mt-0.5">RED TEAM SIMULATION OUTPUT</p>
                      </div>
                    </div>
                    <div className="bg-surface-0 border border-surface-border p-5">
                      <div 
                        className="report-content"
                        dangerouslySetInnerHTML={{ __html: renderMarkdown(report.attacker_chain) }}
                      />
                    </div>
                  </div>

                  {/* Divider */}
                  <div className="flex items-center gap-4">
                    <div className="flex-1 h-px bg-surface-border" />
                    <span className="text-[10px] text-muted font-display tracking-widest uppercase">COUNTERMEASURES</span>
                    <div className="flex-1 h-px bg-surface-border" />
                  </div>

                  {/* Defender Mitigation */}
                  <div>
                    <div className="flex items-center gap-2 mb-4">
                      <div className="w-8 h-8 bg-status-safe/10 border border-status-safe/20 flex items-center justify-center">
                        <ShieldCheck className="w-4 h-4 text-status-safe" />
                      </div>
                      <div>
                        <h4 className="text-label-caps text-status-safe">DEFENDER MITIGATION PLAN</h4>
                        <p className="text-[10px] text-muted font-display mt-0.5">BLUE TEAM HARDENING REPORT</p>
                      </div>
                    </div>
                    <div className="bg-surface-0 border border-surface-border p-5">
                      <div 
                        className="report-content"
                        dangerouslySetInnerHTML={{ __html: renderMarkdown(report.defender_mitigation) }}
                      />
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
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

