import React, { useRef, useEffect } from 'react';
import { Terminal } from 'lucide-react';

/**
 * Dedicated log streaming component using Space Grotesk.
 * Mimics a terminal/console for real-time output display.
 */
const TerminalOutput = ({ lines = [], title = 'SYSTEM LOG', maxHeight = '240px' }) => {
  const scrollRef = useRef(null);

  // Auto-scroll to bottom when new lines arrive
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [lines]);

  return (
    <div className="bg-surface-0 border border-surface-border">
      {/* Terminal Header */}
      <div className="flex items-center gap-2 px-4 py-2 bg-surface-1 border-b border-surface-border">
        <Terminal className="w-3.5 h-3.5 text-primary" />
        <span className="text-label-caps text-primary text-[11px]">{title}</span>
      </div>

      {/* Terminal Body */}
      <div 
        ref={scrollRef}
        className="overflow-y-auto p-4 font-display"
        style={{ maxHeight }}
      >
        {lines.length === 0 ? (
          <div className="text-muted text-code-sm">
            <span className="text-primary">{'>'}</span> Awaiting input...
          </div>
        ) : (
          lines.map((line, i) => (
            <div key={i} className="text-code-sm leading-relaxed flex gap-2">
              <span className="text-muted select-none shrink-0 w-8 text-right">
                {String(i + 1).padStart(3, '0')}
              </span>
              <span className={
                line.type === 'error' ? 'text-status-critical' :
                line.type === 'warning' ? 'text-status-warning' :
                line.type === 'success' ? 'text-status-safe' :
                'text-text-primary'
              }>
                {typeof line === 'object' ? (line.text ?? '') : String(line)}
              </span>
            </div>
          ))
        )}
      </div>
    </div>
  );
};

export default TerminalOutput;
