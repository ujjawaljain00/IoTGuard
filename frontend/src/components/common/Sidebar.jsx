import React from 'react';
import { NavLink } from 'react-router-dom';
import { LayoutDashboard, Shield, FileText, Smartphone, X, Terminal, History } from 'lucide-react';

const Sidebar = ({ isOpen, toggleSidebar }) => {
  const navItems = [
    { name: 'DASHBOARD', icon: LayoutDashboard, path: '/dashboard' },
    { name: 'DEVICES', icon: Smartphone, path: '/devices' },
    { name: 'HISTORY', icon: History, path: '/history' },
    { name: 'REPORTS', icon: FileText, path: '/reports' },
    { name: 'ARCHITECTURE', icon: Shield, path: '/architecture' },
  ];

  return (
    <>
      {/* Mobile Overlay */}
      {isOpen && (
        <div 
          className="fixed inset-0 bg-black/70 z-40 lg:hidden"
          onClick={toggleSidebar}
        />
      )}

      {/* Sidebar Container */}
      <aside className={`
        fixed top-0 left-0 z-50 h-full w-56 bg-surface-1 border-r border-surface-border
        transform transition-transform duration-200 ease-in-out lg:translate-x-0 lg:static
        ${isOpen ? 'translate-x-0' : '-translate-x-full'}
      `}>
        {/* Brand Header */}
        <div className="h-14 flex items-center justify-between px-4 border-b border-surface-border">
          <div className="flex items-center gap-2">
            <Terminal className="w-5 h-5 text-primary" />
            <span className="font-display font-bold text-base tracking-widest text-primary">
              IOTGUARD
            </span>
          </div>
          <button 
            onClick={toggleSidebar} 
            className="lg:hidden text-muted hover:text-primary transition-colors duration-[50ms]"
            id="sidebar-close"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Navigation */}
        <nav className="p-3 space-y-0.5">
          {navItems.map((item) => (
            <NavLink
              key={item.name}
              to={item.path}
              onClick={() => toggleSidebar()}
              className={({ isActive }) => `
                flex items-center gap-3 px-3 py-2.5 text-label-caps text-xs font-display font-bold tracking-widest
                transition-colors duration-[50ms] border-l-2
                ${isActive 
                  ? 'text-primary border-primary bg-primary/5' 
                  : 'text-muted border-transparent hover:text-text-primary hover:bg-surface-2/30'
                }
              `}
              id={`nav-${item.name.toLowerCase()}`}
            >
              <item.icon className="w-4 h-4" />
              {item.name}
            </NavLink>
          ))}
        </nav>

        {/* Bottom Status */}
        <div className="absolute bottom-0 left-0 right-0 p-4 border-t border-surface-border">
          <div className="flex items-center gap-2">
            <div className="w-2 h-2 bg-status-safe animate-pulse-amber" />
            <span className="text-code-sm text-muted">System Online</span>
          </div>
        </div>
      </aside>
    </>
  );
};

export default Sidebar;
