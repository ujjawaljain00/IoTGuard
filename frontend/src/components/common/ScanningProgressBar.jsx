import React from 'react';

/**
 * Segmented (stepped) progress bar that reinforces the digital/binary
 * nature of the system. Each segment fills independently.
 */
const ScanningProgressBar = ({ progress = 0, segments = 12, label = 'SCANNING' }) => {
  const filledSegments = Math.round((progress / 100) * segments);

  return (
    <div className="w-full">
      {label && (
        <div className="flex items-center justify-between mb-2">
          <span className="text-label-caps text-primary">{label}</span>
          <span className="text-code-sm text-muted">{Math.round(progress)}%</span>
        </div>
      )}
      <div className="flex gap-[2px]">
        {Array.from({ length: segments }).map((_, i) => (
          <div
            key={i}
            className={`h-2 flex-1 transition-colors duration-[50ms] ${
              i < filledSegments 
                ? 'bg-primary' 
                : 'bg-surface-border'
            }`}
          />
        ))}
      </div>
    </div>
  );
};

export default ScanningProgressBar;
