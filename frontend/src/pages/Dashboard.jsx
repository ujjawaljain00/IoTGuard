import React from 'react';
import { useAPI } from '../hooks/useAPI';
import { fetchDashboardData } from '../services/api';
import QuickStats from '../components/dashboard/QuickStats';
import RecentAlerts from '../components/dashboard/RecentAlerts';
import NetworkHealth from '../components/dashboard/NetworkHealth';
import LoadingSpinner from '../components/common/LoadingSpinner';

const Dashboard = () => {
  const { data, loading, error, refetch } = useAPI(fetchDashboardData);

  if (loading) return <LoadingSpinner message="Gathering your network data..." />;
  if (error) return (
    <div className="p-4 bg-error-container/20 text-error border border-error-container">
      {error}
    </div>
  );
  if (!data) return null;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-headline-md text-text-heading">Command Center</h1>
        <p className="text-muted mt-1 font-body">Real-time network status and threat intelligence.</p>
      </div>

      <QuickStats stats={data.stats} />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 h-[400px]">
        <div className="lg:col-span-2">
          <RecentAlerts alerts={data.recentAlerts} />
        </div>
        <div className="lg:col-span-1">
          <NetworkHealth healthStatus={data.stats.networkHealth} onScanComplete={refetch} />
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
