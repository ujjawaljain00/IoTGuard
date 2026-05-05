import React from 'react';
import { useNavigate } from 'react-router-dom';

const Landing = () => {
  const navigate = useNavigate();

  const handleEnterDashboard = () => {
    navigate('/dashboard');
  };

  return (
    <div className="bg-black text-on-background selection:bg-primary/30 selection:text-primary min-h-screen font-body overflow-x-hidden relative">
      {/* Atmospheric Background Layers */}
      <div className="bg-grid-glow"></div>
      <div className="bg-overlay"></div>
      <div className="digital-rain"></div>
      <div className="tech-schematic-top"></div>
      <div className="tech-schematic-bottom"></div>

      {/* Corner Coordinate Markers */}
      <div className="fixed top-2 left-4 z-50 font-display text-[10px] text-primary/40 tracking-widest uppercase">
        SOC_SEC_NODE_01]
      </div>
      <div className="fixed top-2 right-4 z-50 font-display text-[10px] text-primary/40 tracking-widest uppercase">
        LOC_0x7FF_01
      </div>
      <div className="fixed bottom-2 left-4 z-50 font-display text-[10px] text-primary/40 tracking-widest uppercase">
        STATUS: NOMINAL
      </div>
      <div className="fixed bottom-2 right-4 z-50 font-display text-[10px] text-primary/40 tracking-widest uppercase">
        SEC_V6.4.2
      </div>

      {/* TopNavBar */}
      <nav className="fixed top-0 w-full z-50 flex justify-between items-center px-6 h-14 bg-black/90 border-b border-primary/10 backdrop-blur-md">
        <div className="flex items-center gap-2">
          <div className="text-lg font-bold tracking-[0.3em] text-primary font-display uppercase">
            IOTGUARD
          </div>
        </div>
        <div className="flex items-center gap-6">
          <button 
            onClick={handleEnterDashboard}
            className="bg-primary/10 border border-primary/30 text-primary px-5 py-1.5 font-display tracking-[0.2em] uppercase text-[10px] font-bold hover:bg-primary hover:text-black transition-all"
          >
            INITIALIZE_SOC
          </button>
        </div>
      </nav>

      <main className="pt-14 relative">
        <div className="scan-line"></div>

        {/* Hero Section */}
        <section className="relative min-h-[85vh] flex flex-col items-center justify-center overflow-hidden">
          <div className="relative z-10 text-center px-6 max-w-4xl mx-auto">
            <div className="mb-2 font-display text-[11px] text-primary/60 tracking-[0.5em] uppercase">
              Boot Sequence Initiated... 100%
            </div>
            <h1 className="font-display text-[72px] md:text-[130px] font-bold leading-none mb-6 text-white tracking-tighter mix-blend-difference uppercase">
              IOT<span className="text-primary">GUARD</span>
            </h1>
            <p className="font-display text-xl md:text-2xl text-zinc-400 max-w-2xl mx-auto mb-12 tracking-tight">
              Vigilance at the Edge. Orchestrating the <span className="text-primary/80">FastAPI Engine</span> &amp; <span className="text-primary/80">Ollama Local Server</span> for autonomous industrial security.
            </p>
            <div className="flex flex-col sm:flex-row gap-6 justify-center">
              <button 
                onClick={handleEnterDashboard}
                className="tech-border bg-primary text-black font-display font-bold text-[14px] px-12 py-4 hover:scale-[1.02] transition-all flex items-center justify-center gap-3 group tracking-[0.2em] uppercase"
              >
                EXECUTE_MAIN_ROUTINE
                <span className="material-symbols-outlined group-hover:translate-x-1 transition-transform">terminal</span>
              </button>
            </div>
          </div>
        </section>

        {/* Technical Modular Grid */}
        <section className="py-24 px-6 max-w-7xl mx-auto relative z-10">
          <div className="grid grid-cols-1 md:grid-cols-12 gap-6">
            {/* Terminal Box 1: Traffic Analysis */}
            <div className="md:col-span-8 group tech-border bg-surface-1/50 backdrop-blur-sm overflow-hidden flex flex-col">
              <div className="terminal-header uppercase">
                <span>PATH: /SYSTEM/NETWORK_TOPOLOGY</span>
                <span>RUNNING_NMAP_DAEMON</span>
              </div>
              <div className="p-8 flex flex-col md:row gap-8">
                <div className="md:w-1/2">
                  <span className="text-primary font-display font-bold text-[10px] mb-4 block tracking-[0.3em] uppercase">RECONNAISSANCE ENGINE</span>
                  <h3 className="font-display text-2xl font-bold text-white mb-4 uppercase">Deep Learning Traffic Analysis</h3>
                  <p className="text-zinc-400 font-body text-sm mb-6 leading-relaxed">
                    Leveraging <span className="text-primary/60 font-bold">Nmap binaries</span> with auto-detecting CIDR logic to map the entire IoT landscape. Persistent storage managed via <span className="text-primary/60 font-bold">SQLite: iotguard.db</span>.
                  </p>
                  <div className="flex gap-4">
                    <div className="h-1 flex-1 bg-primary/10 overflow-hidden"><div className="h-full bg-primary/50 w-3/4"></div></div>
                    <div className="h-1 flex-1 bg-primary/10 overflow-hidden"><div className="h-full bg-primary/50 w-1/2"></div></div>
                  </div>
                </div>
                <div className="md:w-1/2 relative min-h-[200px] bg-black/40 border border-primary/5 overflow-hidden">
                  <div className="absolute top-2 right-2 text-[8px] font-display text-primary animate-pulse uppercase">REC_ACTIVE</div>
                  {/* Decorative lines */}
                  <div className="absolute inset-0 flex items-center justify-center opacity-20">
                     <div className="w-full h-[1px] bg-primary/30 rotate-12"></div>
                     <div className="w-full h-[1px] bg-primary/30 -rotate-12"></div>
                  </div>
                </div>
              </div>
            </div>

            {/* Terminal Box 2: Logs */}
            <div className="md:col-span-4 tech-border bg-surface-1/80 flex flex-col">
              <div className="terminal-header uppercase">
                <span>LIVE_STDOUT</span>
                <span className="material-symbols-outlined text-[10px]">close</span>
              </div>
              <div className="p-6 font-display text-[11px] flex-grow space-y-3">
                <div className="flex gap-2">
                  <span className="text-zinc-600">[0.001ms]</span>
                  <span className="text-primary font-bold">INFO:</span>
                  <span className="text-zinc-400">Loading Isolation Forest model...</span>
                </div>
                <div className="flex gap-2">
                  <span className="text-zinc-600">[0.142ms]</span>
                  <span className="text-primary font-bold">INFO:</span>
                  <span className="text-zinc-400">Memory safety check: OK</span>
                </div>
                <div className="flex gap-2">
                  <span className="text-zinc-600">[0.849ms]</span>
                  <span className="text-status-warning font-bold">WARN:</span>
                  <span className="text-zinc-400">Device ID:743 deviation detected</span>
                </div>
                <div className="flex gap-2">
                  <span className="text-zinc-600">[1.002ms]</span>
                  <span className="text-primary font-bold">INFO:</span>
                  <span className="text-zinc-400">Triggering Ollama analysis...</span>
                </div>
                <div className="mt-8 border-t border-primary/10 pt-4">
                  <div className="text-[9px] text-zinc-500 uppercase mb-2">ML Engine Diagnostics</div>
                  <div className="grid grid-cols-2 gap-2">
                    <div className="bg-black/40 p-2 border border-primary/5">
                      <div className="text-primary text-sm font-bold">98.4%</div>
                      <div className="text-[8px] text-zinc-500">ACCURACY</div>
                    </div>
                    <div className="bg-black/40 p-2 border border-primary/5">
                      <div className="text-primary text-sm font-bold">12ms</div>
                      <div className="text-[8px] text-zinc-500">LATENCY</div>
                    </div>
                  </div>
                </div>
              </div>
              <button 
                onClick={handleEnterDashboard}
                className="p-3 bg-primary/10 text-primary font-display text-[10px] tracking-widest hover:bg-primary/20 transition-all border-t border-primary/10 uppercase"
              >
                OPEN_LOG_SUBSYSTEM &gt;
              </button>
            </div>

            {/* Terminal Box 3: LLM Isolation */}
            <div className="md:col-span-12 tech-border bg-surface-1/50 backdrop-blur-sm overflow-hidden">
              <div className="terminal-header uppercase">
                <span>PATH: /SYSTEM/FORENSICS/DUAL_BRAIN</span>
                <span>AGENT_STATUS: ACTIVE</span>
              </div>
              <div className="p-8 flex flex-col md:flex-row items-center gap-12">
                <div className="hidden md:block w-1/4">
                  <div className="aspect-square bg-black border border-primary/20 relative flex items-center justify-center p-4 overflow-hidden">
                    <div className="text-primary/20 text-[60px] material-symbols-outlined">psychology</div>
                  </div>
                </div>
                <div className="flex-1">
                  <div className="flex items-center gap-4 mb-4">
                    <span className="w-2 h-2 rounded-full bg-primary animate-pulse"></span>
                    <span className="text-primary font-display font-bold text-[10px] tracking-[0.4em] uppercase">DUAL-BRAIN LLM PIPELINE</span>
                  </div>
                  <h3 className="font-display text-3xl font-bold text-white mb-4 uppercase tracking-tighter">ML-Driven Isolation</h3>
                  <p className="text-zinc-400 font-body text-base leading-relaxed max-w-3xl">
                    A sophisticated <span className="text-primary/80 font-bold uppercase">Attacker/Defender</span> pipeline powered by Ollama. Generates detailed forensic narratives and mitigation plans using a <span className="text-primary/80 font-bold uppercase">memory-safe unloading</span> mechanism (keep_alive=0) to ensure zero VRAM exhaustion.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Pipeline Visualization */}
        <section className="py-24 bg-black relative overflow-hidden border-y border-primary/10">
          <div className="absolute inset-0 opacity-[0.03] pointer-events-none">
            <svg className="w-full h-full" preserveAspectRatio="none" viewBox="0 0 100 100">
              <line stroke="#ffb347" strokeWidth="0.1" x1="0" x2="100" y1="50" y2="50"></line>
              <line stroke="#ffb347" strokeWidth="0.1" x1="50" x2="50" y1="0" y2="100"></line>
            </svg>
          </div>
          <div className="max-w-7xl mx-auto px-6 relative z-10">
            <div className="text-center mb-20">
              <div className="font-display text-primary text-[10px] tracking-[0.6em] mb-4 uppercase">VIGILANCE_FRAMEWORK_V4</div>
              <h2 className="font-display text-4xl md:text-5xl font-bold text-white mb-4 uppercase tracking-tighter">Threat Analysis Pipeline</h2>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-12 relative">
              {/* Connectors for Desktop */}
              <div className="hidden md:block absolute top-12 left-[33%] right-[33%] h-[1px] bg-primary/20"></div>
              
              {/* Phase 1 */}
              <div className="flex flex-col items-center text-center group">
                <div className="w-24 h-24 bg-black border border-primary/20 flex items-center justify-center mb-8 relative group-hover:border-primary transition-all duration-500">
                  <div className="absolute -top-2 -left-2 text-[8px] font-display text-primary/40 uppercase">PHASE_01</div>
                  <span className="material-symbols-outlined text-primary/60 text-[40px]">target</span>
                </div>
                <h4 className="font-display text-white mb-4 uppercase tracking-[0.2em] text-lg font-bold">Scan &amp; Discovery</h4>
                <p className="text-zinc-500 font-body text-sm px-6">
                  Executing asynchronous Nmap sweeps to identify active assets and network entry points.
                </p>
              </div>

              {/* Phase 2 */}
              <div className="flex flex-col items-center text-center group">
                <div className="w-24 h-24 bg-black border border-primary/20 flex items-center justify-center mb-8 relative group-hover:border-primary transition-all duration-500">
                  <div className="absolute -top-2 -left-2 text-[8px] font-display text-primary/40 uppercase">PHASE_02</div>
                  <span className="material-symbols-outlined text-primary/60 text-[40px]">query_stats</span>
                </div>
                <h4 className="font-display text-white mb-4 uppercase tracking-[0.2em] text-lg font-bold">ML Detection</h4>
                <p className="text-zinc-500 font-body text-sm px-6">
                  Anomalies processed through the <span className="text-primary/40 uppercase font-bold">Isolation Forest model</span> to identify behavioral deviations.
                </p>
              </div>

              {/* Phase 3 */}
              <div className="flex flex-col items-center text-center group">
                <div className="w-24 h-24 bg-black border border-primary/20 flex items-center justify-center mb-8 relative group-hover:border-primary transition-all duration-500">
                  <div className="absolute -top-2 -left-2 text-[8px] font-display text-primary/40 uppercase">PHASE_03</div>
                  <span className="material-symbols-outlined text-primary/60 text-[40px]">schema</span>
                </div>
                <h4 className="font-display text-white mb-4 uppercase tracking-[0.2em] text-lg font-bold">Dual-Agent Analysis</h4>
                <p className="text-zinc-500 font-body text-sm px-6">
                  Attacker/Defender agents generate remediation chains via Ollama local inference.
                </p>
              </div>
            </div>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="w-full py-12 border-t border-primary/10 bg-black relative z-10 overflow-hidden">
        <div className="absolute top-0 left-0 w-full h-[1px] bg-gradient-to-r from-transparent via-primary/20 to-transparent"></div>
        <div className="max-w-7xl mx-auto px-8">
          <div className="flex flex-col md:flex-row justify-between items-center gap-8">
            <div className="flex flex-col items-center md:items-start gap-2">
              <div className="text-primary font-bold font-display text-[16px] tracking-[0.4em] uppercase">
                IOTGUARD_SOC
              </div>
              <div className="text-[9px] text-zinc-600 font-display tracking-widest uppercase">Encryption: AES-256-GCM Active</div>
            </div>
            <div className="flex flex-wrap justify-center gap-8">
              <a className="text-zinc-600 hover:text-primary font-display text-[10px] tracking-widest uppercase transition-colors" href="#">NODE_STATUS</a>
              <a className="text-zinc-600 hover:text-primary font-display text-[10px] tracking-widest uppercase transition-colors" href="#">SEC_PROTOCOL_V4</a>
              <a className="text-zinc-600 hover:text-primary font-display text-[10px] tracking-widest uppercase transition-colors" href="#">API_ENDPOINT</a>
              <a className="text-zinc-600 hover:text-primary font-display text-[10px] tracking-widest uppercase transition-colors" href="#">CORE_LICENSE</a>
            </div>
            <div className="text-right">
              <p className="text-zinc-600 font-display text-[9px] tracking-widest uppercase">
                © 2024 IOTGUARD SYSTEMS. ALL RIGHTS RESERVED.
              </p>
              <div className="text-[8px] text-primary/30 mt-1 uppercase">ESTABLISHING SECURE HANDSHAKE... SUCCESS</div>
            </div>
          </div>
        </div>
      </footer>

      {/* Background patterns */}
      <div className="bg-data-pattern" style={{ top: '20%', left: '2%' }}>LAT: 37.7749° N</div>
      <div className="bg-data-pattern" style={{ top: '22%', left: '2%' }}>LNG: 122.4194° W</div>
      <div className="bg-data-pattern" style={{ bottom: '15%', right: '5%' }}>SYS_CLOCK: 0x4A2F</div>
      <div className="bg-data-pattern" style={{ top: '50%', right: '2%', transform: 'rotate(90deg)' }}>NETWORK_SEGMENT_A_PRIMARY</div>
      <div className="bg-data-pattern" style={{ top: '10%', right: '20%', opacity: 0.1 }}>////////////////////////////////////////////////////////////////////</div>
    </div>
  );
};

export default Landing;
