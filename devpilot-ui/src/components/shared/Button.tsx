/**
 * Button Component
 * Reusable button with variants and states
 */

import React from 'react';
import { clsx } from 'clsx';

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'success' | 'danger' | 'ghost';
  size?: 'sm' | 'md' | 'lg';
  fullWidth?: boolean;
  loading?: boolean;
  icon?: React.ReactNode;
}

export const Button: React.FC<ButtonProps> = ({
  children,
  variant = 'primary',
  size = 'md',
  fullWidth = false,
  loading = false,
  icon,
  className,
  disabled,
  ...props
}) => {
  const baseClasses = 'inline-flex items-center justify-center font-medium rounded-lg transition-all duration-200 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-offset-[#0e1117] disabled:opacity-50 disabled:cursor-not-allowed';

  const variantClasses = {
    primary: 'bg-gradient-to-r from-[#FF4B4B] to-[#FF6B6B] text-white hover:from-[#e04343] hover:to-[#e05858] focus:ring-[#FF4B4B]/50 shadow-lg shadow-[#FF4B4B]/20',
    secondary: 'bg-[#1c2128] text-white border border-[#30363d] hover:bg-[#21262d] hover:border-[#3d444d] focus:ring-[#30363d]',
    success: 'bg-gradient-to-r from-[#10b981] to-[#34d399] text-white hover:from-[#059669] hover:to-[#10b981] focus:ring-[#10b981]/50 shadow-lg shadow-[#10b981]/20',
    danger: 'bg-gradient-to-r from-[#ef4444] to-[#f87171] text-white hover:from-[#dc2626] hover:to-[#ef4444] focus:ring-[#ef4444]/50 shadow-lg shadow-[#ef4444]/20',
    ghost: 'bg-transparent text-[#c9d1d9] hover:bg-[#1c2128] hover:text-white focus:ring-[#30363d]',
  };

  const sizeClasses = {
    sm: 'px-3 py-1.5 text-sm',
    md: 'px-4 py-2 text-base',
    lg: 'px-6 py-3 text-lg',
  };

  const widthClass = fullWidth ? 'w-full' : '';

  return (
    <button
      className={clsx(
        baseClasses,
        variantClasses[variant],
        sizeClasses[size],
        widthClass,
        className
      )}
      disabled={disabled || loading}
      {...props}
    >
      {loading && (
        <svg
          className="animate-spin -ml-1 mr-2 h-4 w-4"
          xmlns="http://www.w3.org/2000/svg"
          fill="none"
          viewBox="0 0 24 24"
        >
          <circle
            className="opacity-25"
            cx="12"
            cy="12"
            r="10"
            stroke="currentColor"
            strokeWidth="4"
          />
          <path
            className="opacity-75"
            fill="currentColor"
            d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
          />
        </svg>
      )}
      {icon && <span className="mr-2">{icon}</span>}
      {children}
    </button>
  );
};
