import React from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Layout from './components/common/Layout';
import Dashboard from './pages/Dashboard';
import Devices from './pages/Devices';
import Reports from './pages/Reports';
import Architecture from './pages/Architecture';
import History from './pages/History';
import ScanHistoryDetail from './pages/ScanHistoryDetail';

import Landing from './pages/Landing';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route element={<Layout />}>
          <Route path="dashboard" element={<Dashboard />} />
          <Route path="devices" element={<Devices />} />
          <Route path="history" element={<History />} />
          <Route path="history/:scanId" element={<ScanHistoryDetail />} />
          <Route path="reports" element={<Reports />} />
          <Route path="architecture" element={<Architecture />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
