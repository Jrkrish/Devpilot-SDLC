'use client';

import React, { useEffect } from 'react';

export type ToastVariant = 'success' | 'error' | 'warning' | 'info';

export interface ToastProps {
  id: string;
  variant: ToastVariant;
  title: string;
  message?: string;
  duration?: number;
  onClose: (id: string) => void;
}

const variantStyles: Record<ToastVariant, { bg: string; border: string; icon: string; iconBg: string }> = {
  success: {
    bg: 'bg-white',
    border: 'border-l-4 border-green-500',
    icon: '✓',
    iconBg: 'bg-green-500',
  },
  error: {
    bg: 'bg-white',
    border: 'border-l-4 border-red-500',
    icon: '✕',
    iconBg: 'bg-red-500',
  },
  warning: {
    bg: 'bg-white',
    border: 'border-l-4 border-yellow-500',
    icon: '⚠',
    iconBg: 'bg-yellow-500',
  },
  info: {
    bg: 'bg-white',
    border: 'border-l-4 border-blue-500',
    icon: 'ℹ',
    iconBg: 'bg-blue-500',
  },
};

export const Toast: React.FC<ToastProps> = ({
  id,
  variant,
  title,
  message,
  duration = 5000,
  onClose,
}) => {
  const styles = variantStyles[variant];

  useEffect(() => {
    if (duration > 0) {
      const timer = setTimeout(() => {
        onClose(id);
      }, duration);

      return () => clearTimeout(timer);
    }
  }, [id, duration, onClose]);

  return (
    <div
      className={`
        ${styles.bg} ${styles.border}
        rounded-lg shadow-lg border border-gray-200
        p-4 mb-3 min-w-[320px] max-w-md
        animate-toast-in
        flex items-start gap-3
      `}
      role="alert"
    >
      {/* Icon */}
      <div
        className={`
          ${styles.iconBg}
          w-8 h-8 rounded-full
          flex items-center justify-center
          text-white font-bold text-sm
          flex-shrink-0
        `}
      >
        {styles.icon}
      </div>

      {/* Content */}
      <div className="flex-1 min-w-0">
        <h4 className="font-semibold text-gray-900 text-sm mb-1">{title}</h4>
        {message && (
          <p className="text-gray-600 text-sm leading-relaxed">{message}</p>
        )}
      </div>

      {/* Close Button */}
      <button
        onClick={() => onClose(id)}
        className="
          text-gray-400 hover:text-gray-600
          transition-colors duration-200
          flex-shrink-0 -mt-1 -mr-1
          focus:outline-none focus:ring-2 focus:ring-gray-300 rounded
        "
        aria-label="Close notification"
      >
        <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
        </svg>
      </button>
    </div>
  );
};

export default Toast;
