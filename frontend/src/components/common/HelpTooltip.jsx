import React, { useState } from 'react';
import { HelpCircle } from 'lucide-react';

const HelpTooltip = ({ text }) => {
  const [isVisible, setIsVisible] = useState(false);

  return (
    <div 
      className="relative inline-flex items-center ml-2"
      onMouseEnter={() => setIsVisible(true)}
      onMouseLeave={() => setIsVisible(false)}
      onClick={() => setIsVisible(!isVisible)} // For mobile touch
    >
      <HelpCircle className="w-4 h-4 text-muted hover:text-primary cursor-help transition-colors duration-[50ms]" />
      
      {isVisible && (
        <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 w-48 p-2 bg-surface-2 text-text-primary text-xs border border-surface-border shadow-none z-50 pointer-events-none font-body">
          {text}
          {/* Arrow */}
          <div className="absolute top-full left-1/2 -translate-x-1/2 border-4 border-transparent border-t-surface-2" />
        </div>
      )}
    </div>
  );
};

export default HelpTooltip;
