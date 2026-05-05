import { useEffect } from 'react';
import toast from 'react-hot-toast';

export const useWebSocket = () => {
  useEffect(() => {
    // Connect to the WebSocket endpoint via Vite proxy
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws/alerts`;
    
    let ws = null;
    let reconnectTimeout = null;

    const connect = () => {
      ws = new WebSocket(wsUrl);

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          
          if (data.type === 'scan_started') {
            toast.loading(`Scanning network ${data.network} …`, {
              id: 'scan-progress',
              duration: 120000,
            });
          } else if (data.type === 'scan_complete') {
            toast.dismiss('scan-progress');
            toast.success(`Scan Complete! Found ${data.devices_found} devices.`, {
              duration: 5000,
            });
            window.dispatchEvent(new CustomEvent('iotguard:scan_complete', { detail: data }));
          } else if (data.type === 'scan_failed') {
            toast.dismiss('scan-progress');
            toast.error(data.message || 'Scan failed.', { duration: 6000 });
            window.dispatchEvent(new CustomEvent('iotguard:scan_complete', { detail: data }));
          } else if (data.type === 'anomaly_detected') {
            toast('Suspicious activity detected!', {
              icon: '⚠️',
              style: {
                borderRadius: '0px',
                background: '#1E1E1E',
                color: '#ffb4ab',
                border: '1px solid #93000a'
              },
            });
          }
        } catch (error) {
          console.error("Failed to parse websocket message", error);
        }
      };

      ws.onclose = () => {
        // Attempt to reconnect after 5 seconds
        reconnectTimeout = setTimeout(connect, 5000);
      };
    };

    connect();

    return () => {
      if (reconnectTimeout) clearTimeout(reconnectTimeout);
      if (ws) {
        ws.onclose = null; // Prevent reconnect logic on unmount
        ws.close();
      }
    };
  }, []);
};
