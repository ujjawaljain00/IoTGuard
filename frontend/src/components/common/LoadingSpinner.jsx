import React from 'react';
import { Loader2 } from 'lucide-react';

const LoadingSpinner = ({ message = "Analyzing your network..." }) => {
  return (
    <div className="flex flex-col items-center justify-center p-8 space-y-4">
      <Loader2 className="w-8 h-8 text-primary animate-spin" />
      <p className="text-muted font-display font-medium tracking-wide">{message}</p>
    </div>
  );
};

export default LoadingSpinner;
