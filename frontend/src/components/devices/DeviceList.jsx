import React, { useState } from 'react';
import { Search } from 'lucide-react';
import DeviceCard from './DeviceCard';

const DeviceList = ({ devices }) => {
  const [searchTerm, setSearchTerm] = useState('');

  const filteredDevices = devices.filter(device => 
    device.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
    device.ip.includes(searchTerm)
  );

  return (
    <div className="space-y-4">
      {/* Search Bar */}
      <div className="relative">
        <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
          <Search className="h-4 w-4 text-muted" />
        </div>
        <input
          type="text"
          className="block w-full pl-10 pr-3 py-2 text-sm focus-glow"
          placeholder="Search devices by name or IP..."
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          id="device-search"
        />
      </div>

      {/* Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {filteredDevices.map(device => (
          <DeviceCard key={device.id} device={device} />
        ))}
      </div>

      {filteredDevices.length === 0 && (
        <div className="text-center py-12 text-muted bg-surface-1 border border-surface-border border-dashed">
          No devices found matching "{searchTerm}"
        </div>
      )}
    </div>
  );
};

export default DeviceList;
