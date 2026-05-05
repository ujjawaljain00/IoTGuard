export const formatDate = (dateString) => {
  if (!dateString) return 'Unknown';
  const options = { year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' };
  return new Date(dateString).toLocaleDateString(undefined, options);
};

export const getStatusColor = (status) => {
  switch (status?.toLowerCase()) {
    case 'safe':
    case 'green':
    case 'secure':
      return 'border-status-safe text-status-safe bg-status-safe/10';
    case 'warning':
    case 'yellow':
    case 'vulnerable':
      return 'border-status-warning text-status-warning bg-status-warning/10';
    case 'danger':
    case 'red':
    case 'critical':
      return 'border-status-critical text-status-critical bg-status-critical/10';
    default:
      return 'border-muted text-muted bg-muted/10';
  }
};
