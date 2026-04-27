/**
 * Input Component
 * Reusable form input with variants and states
 */

import React, { useId } from 'react';
import { clsx } from 'clsx';

export interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  helperText?: string;
  fullWidth?: boolean;
}

export const Input: React.FC<InputProps> = ({
  label,
  error,
  helperText,
  fullWidth = false,
  className,
  id,
  ...props
}) => {
  const generatedId = useId();
  const inputId = id || generatedId;

  const inputClasses = clsx(
    'px-4 py-2 border rounded-lg transition-colors duration-200',
    'bg-[#0e1117] text-white placeholder-[#6e7681]',
    'focus:outline-none focus:ring-2 focus:ring-[#FF4B4B]/50 focus:border-[#FF4B4B]',
    'disabled:bg-[#161b22] disabled:cursor-not-allowed disabled:text-[#6e7681]',
    error
      ? 'border-[#ef4444] focus:ring-[#ef4444]/50'
      : 'border-[#30363d] hover:border-[#3d444d]',
    fullWidth ? 'w-full' : '',
    className
  );

  return (
    <div className={fullWidth ? 'w-full' : ''}>
      {label && (
        <label
          htmlFor={inputId}
          className="block text-sm font-medium text-[#c9d1d9] mb-1"
        >
          {label}
        </label>
      )}
      <input id={inputId} className={inputClasses} {...props} />
      {error && <p className="mt-1 text-sm text-[#ef4444]">{error}</p>}
      {helperText && !error && (
        <p className="mt-1 text-sm text-[#8b949e]">{helperText}</p>
      )}
    </div>
  );
};

export interface TextareaProps
  extends React.TextareaHTMLAttributes<HTMLTextAreaElement> {
  label?: string;
  error?: string;
  helperText?: string;
  fullWidth?: boolean;
}

export const Textarea: React.FC<TextareaProps> = ({
  label,
  error,
  helperText,
  fullWidth = false,
  className,
  id,
  ...props
}) => {
  const textareaId = id || `textarea-${Math.random().toString(36).substr(2, 9)}`;

  const textareaClasses = clsx(
    'px-4 py-2 border rounded-lg transition-colors duration-200',
    'bg-[#0e1117] text-white placeholder-[#6e7681]',
    'focus:outline-none focus:ring-2 focus:ring-[#FF4B4B]/50 focus:border-[#FF4B4B]',
    'disabled:bg-[#161b22] disabled:cursor-not-allowed disabled:text-[#6e7681]',
    'resize-vertical',
    error
      ? 'border-[#ef4444] focus:ring-[#ef4444]/50'
      : 'border-[#30363d] hover:border-[#3d444d]',
    fullWidth ? 'w-full' : '',
    className
  );

  return (
    <div className={fullWidth ? 'w-full' : ''}>
      {label && (
        <label
          htmlFor={textareaId}
          className="block text-sm font-medium text-[#c9d1d9] mb-1"
        >
          {label}
        </label>
      )}
      <textarea id={textareaId} className={textareaClasses} {...props} />
      {error && <p className="mt-1 text-sm text-[#ef4444]">{error}</p>}
      {helperText && !error && (
        <p className="mt-1 text-sm text-[#8b949e]">{helperText}</p>
      )}
    </div>
  );
};
