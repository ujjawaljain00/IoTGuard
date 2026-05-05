import React from 'react';
import { useAPI } from '../hooks/useAPI';
import { fetchDevices } from '../services/api';
import DeviceList from '../components/devices/DeviceList';
import LoadingSpinner from '../components/common/LoadingSpinner';

const Devices = () => {
  const { data: devices, loading, error } = useAPI(fetchDevices);

  if (loading) return <LoadingSpinner message="Finding your connected devices..." />;
  if (error) return (
    <div className="p-4 bg-error-container/20 text-error border border-error-container">
      {error}
    </div>
  );

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-end">
        <div>
          <h1 className="text-headline-md text-text-heading">Active Devices</h1>
          <p className="text-muted mt-1 font-body">Manage and review devices from your latest network scan.</p>
        </div>
        <span className="bg-primary/10 text-primary px-3 py-1 text-sm font-display font-bold border border-primary/20 tracking-wider">
          {devices?.length || 0} TOTAL
        </span>
      </div>

      <DeviceList devices={devices || []} />
    </div>
  );
};

export default Devices;
