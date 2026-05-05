import React from 'react';
import { Cpu, Network, ShieldCheck, BrainCircuit, Activity, Zap, ArrowRight } from 'lucide-react';

const Architecture = () => {
  return (
    <div className="space-y-8 max-w-4xl mx-auto py-6">
      {/* Page Header */}
      <div className="text-center">
        <h1 className="text-display-lg text-text-heading mb-3">Dual-Brain Architecture</h1>
        <p className="text-lg text-muted max-w-2xl mx-auto font-body">
          IoTGuard utilizes a unique hybrid approach to secure your network, combining rapid Machine Learning detection with deep-reasoning Large Language Models.
        </p>
      </div>

      {/* Architecture Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-12">
        {/* ML Brain */}
        <div className="bg-surface-1 border border-surface-border p-8 hover:border-primary transition-colors duration-[50ms] group">
          <div className="w-14 h-14 bg-surface-0 border border-primary/30 flex items-center justify-center mb-6">
            <Activity className="w-7 h-7 text-primary" />
          </div>
          <h2 className="text-xl font-display font-bold text-text-primary mb-4 group-hover:text-primary transition-colors duration-[50ms]">
            Fast Detection Brain
          </h2>
          <span className="text-label-caps text-primary mb-4 inline-block">MACHINE LEARNING</span>
          <p className="text-muted mb-6 font-body text-sm">
            An Isolation Forest ML model acts as the first line of defense. It continuously analyzes device fingerprints and open ports to instantly flag statistical anomalies.
          </p>
          <ul className="space-y-3">
            <li className="flex items-start gap-3 text-sm text-text-primary font-body">
              <Zap className="w-4 h-4 text-primary shrink-0 mt-0.5" />
              <span>Real-time anomaly scoring without latency.</span>
            </li>
            <li className="flex items-start gap-3 text-sm text-text-primary font-body">
              <Zap className="w-4 h-4 text-primary shrink-0 mt-0.5" />
              <span>Identifies zero-day deviations by learning your baseline.</span>
            </li>
            <li className="flex items-start gap-3 text-sm text-text-primary font-body">
              <Zap className="w-4 h-4 text-primary shrink-0 mt-0.5" />
              <span>Filters out safe traffic, reducing false positives.</span>
            </li>
          </ul>
        </div>

        {/* LLM Brain */}
        <div className="bg-surface-1 border border-surface-border p-8 hover:border-secondary transition-colors duration-[50ms] group">
          <div className="w-14 h-14 bg-surface-0 border border-secondary/30 flex items-center justify-center mb-6">
            <BrainCircuit className="w-7 h-7 text-secondary" />
          </div>
          <h2 className="text-xl font-display font-bold text-text-primary mb-4 group-hover:text-secondary transition-colors duration-[50ms]">
            Deep Reasoning Brain
          </h2>
          <span className="text-label-caps text-secondary mb-4 inline-block">LARGE LANGUAGE MODEL</span>
          <p className="text-muted mb-6 font-body text-sm">
            When the ML brain detects an anomaly, the dual-LLM system takes over. An "Attacker" model simulates exploit paths, while a "Defender" model formulates precise mitigations.
          </p>
          <ul className="space-y-3">
            <li className="flex items-start gap-3 text-sm text-text-primary font-body">
              <Zap className="w-4 h-4 text-secondary shrink-0 mt-0.5" />
              <span>Attacker Agent identifies potential exploit chains.</span>
            </li>
            <li className="flex items-start gap-3 text-sm text-text-primary font-body">
              <Zap className="w-4 h-4 text-secondary shrink-0 mt-0.5" />
              <span>Defender Agent generates actionable, human-readable fixes.</span>
            </li>
            <li className="flex items-start gap-3 text-sm text-text-primary font-body">
              <Zap className="w-4 h-4 text-secondary shrink-0 mt-0.5" />
              <span>Provides full context for complex security decisions.</span>
            </li>
          </ul>
        </div>
      </div>

      {/* Flow Indicator */}
      <div className="flex items-center justify-center gap-3 text-muted py-2">
        <div className="h-px flex-1 bg-surface-border" />
        <div className="flex items-center gap-2 text-label-caps text-primary">
          <span>SCAN</span>
          <ArrowRight className="w-4 h-4" />
          <span>DETECT</span>
          <ArrowRight className="w-4 h-4" />
          <span>ANALYZE</span>
          <ArrowRight className="w-4 h-4" />
          <span>MITIGATE</span>
        </div>
        <div className="h-px flex-1 bg-surface-border" />
      </div>

      {/* Orchestration Banner */}
      <div className="bg-surface-1 border border-surface-border p-8 text-center">
        <Network className="w-10 h-10 text-primary mx-auto mb-4" />
        <h3 className="text-xl font-display font-bold text-text-primary mb-2">Automated Orchestration</h3>
        <p className="text-muted max-w-xl mx-auto font-body text-sm">
          The moment a network scan completes, IoTGuard automatically routes discovered devices through both brains — no manual intervention required.
        </p>
      </div>
    </div>
  );
};

export default Architecture;
