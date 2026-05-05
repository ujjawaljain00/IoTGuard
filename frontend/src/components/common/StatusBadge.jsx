import React from 'react';
import { getStatusColor } from '../../utils/formatters';
import { cn } from '../../utils/helpers';

const StatusBadge = ({ status, className }) => {
  const colorClass = getStatusColor(status);
  
  return (
    <span className={cn(
      'px-2.5 py-0.5 text-xs font-display font-bold tracking-wider uppercase border',
      colorClass, 
      className
    )}>
      {status}
    </span>
  );
};

export default StatusBadge;
