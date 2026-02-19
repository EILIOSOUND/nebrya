import React from 'react';
import { cn } from '../lib/utils';

const statusConfig = {
  draft: {
    label: 'Brouillon',
    className: 'bg-zinc-500/20 text-zinc-400 border-zinc-500/30',
  },
  script_ready: {
    label: 'Script prêt',
    className: 'bg-blue-500/20 text-blue-400 border-blue-500/30',
  },
  producing: {
    label: 'En production',
    className: 'bg-amber-500/20 text-amber-400 border-amber-500/30 animate-pulse',
  },
  completed: {
    label: 'Terminé',
    className: 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30',
  },
  uploaded: {
    label: 'Publié',
    className: 'bg-fuchsia-500/20 text-fuchsia-400 border-fuchsia-500/30',
  },
  failed: {
    label: 'Échoué',
    className: 'bg-red-500/20 text-red-400 border-red-500/30',
  },
};

const StatusBadge = ({ status, size = 'default' }) => {
  const config = statusConfig[status] || statusConfig.draft;

  const sizeClasses = {
    sm: 'px-2 py-0.5 text-xs',
    default: 'px-3 py-1 text-xs',
    lg: 'px-4 py-1.5 text-sm',
  };

  return (
    <span
      className={cn(
        'inline-flex items-center rounded-full font-semibold border',
        config.className,
        sizeClasses[size]
      )}
      data-testid={`status-badge-${status}`}
    >
      <span
        className={cn(
          'w-1.5 h-1.5 rounded-full mr-2',
          status === 'draft' && 'bg-zinc-400',
          status === 'script_ready' && 'bg-blue-400',
          status === 'producing' && 'bg-amber-400',
          status === 'completed' && 'bg-emerald-400',
          status === 'uploaded' && 'bg-fuchsia-400',
          status === 'failed' && 'bg-red-400'
        )}
      />
      {config.label}
    </span>
  );
};

export default StatusBadge;
