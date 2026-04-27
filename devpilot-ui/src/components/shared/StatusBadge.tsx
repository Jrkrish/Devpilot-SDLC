import React from 'react';

export type StatusVariant = 'pending' | 'running' | 'completed' | 'failed' | 'warning';

interface StatusBadgeProps {
  variant: StatusVariant;
  children: React.ReactNode;
  className?: string;
  showPulse?: boolean;
}

const variantStyles: Record<StatusVariant, string> = {
  pending: 'bg-gray-100 text-gray-600 border-gray-300',
  running: 'bg-blue-50 text-blue-600 border-blue-400',
  completed: 'bg-green-50 text-green-600 border-green-500',
  failed: 'bg-red-50 text-red-600 border-red-500',
  warning: 'bg-yellow-50 text-yellow-600 border-yellow-500',
};

const variantIcons: Record<StatusVariant, string> = {
  pending: '⏱️',
  running: '⚙️',
  completed: '✓',
  failed: '✕',
  warning: '⚠',
};

export const StatusBadge: React.FC<StatusBadgeProps> = ({
  variant,
  children,
  className = '',
  showPulse = true,
}) => {
  const shouldPulse = variant === 'running' && showPulse;

  return (
    <span
      className={`
        inline-flex items-center gap-1.5 px-3 py-1.5 
        rounded-full text-xs font-semibold 
        border uppercase tracking-wide
        transition-all duration-200
        ${variantStyles[variant]}
        ${shouldPulse ? 'animate-pulse' : ''}
        ${className}
      `}
    >
      <span className={`text-sm ${shouldPulse ? 'animate-spin' : ''}`}>
        {variantIcons[variant]}
      </span>
      {children}
    </span>
  );
};

export default StatusBadge;
