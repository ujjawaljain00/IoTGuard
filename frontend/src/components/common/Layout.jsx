import React, { useState } from 'react';
import { Outlet } from 'react-router-dom';
import { Menu } from 'lucide-react';
import { Toaster } from 'react-hot-toast';
import Sidebar from './Sidebar';
import { useWebSocket } from '../../hooks/useWebSocket';

const Layout = () => {
  const [isSidebarOpen, setSidebarOpen] = useState(false);
  
  // Initialize websocket notifications
  useWebSocket();

  return (
    <div className="flex h-screen bg-surface-0 overflow-hidden">
      <Toaster 
        position="top-right"
        toastOptions={{
          style: {
            background: '#1E1E1E',
            color: '#e3e2e2',
            border: '1px solid #2A2A2A',
            fontFamily: "'Inter', sans-serif",
            fontSize: '14px',
          },
          success: {
            iconTheme: { primary: '#22c55e', secondary: '#000000' },
          },
          error: {
            iconTheme: { primary: '#ef4444', secondary: '#000000' },
          },
        }}
      />
      
      <Sidebar isOpen={isSidebarOpen} toggleSidebar={() => setSidebarOpen(!isSidebarOpen)} />
      
      <div className="flex-1 flex flex-col min-w-0">
        {/* Mobile Header */}
        <header className="h-14 lg:hidden bg-surface-1 border-b border-surface-border flex items-center px-4">
          <button 
            onClick={() => setSidebarOpen(true)}
            className="p-2 -ml-2 text-muted hover:text-primary transition-colors duration-[50ms]"
            id="mobile-menu-toggle"
          >
            <Menu className="w-6 h-6" />
          </button>
          <span className="ml-2 font-display font-bold text-lg text-primary tracking-tight">
            IOTGUARD
          </span>
        </header>

        {/* Main Content Area */}
        <main className="flex-1 overflow-y-auto p-4 lg:p-6">
          <div className="max-w-[1440px] mx-auto">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
};

export default Layout;
