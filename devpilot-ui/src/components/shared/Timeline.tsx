import React from 'react';
import StatusBadge, { StatusVariant } from './StatusBadge';

export interface TimelineEvent {
  id: string;
  title: string;
  description?: string;
  timestamp: string;
  status: 'pending' | 'active' | 'completed' | 'failed';
  icon?: string;
}

interface TimelineProps {
  events: TimelineEvent[];
  className?: string;
}

const statusToVariant: Record<string, StatusVariant> = {
  pending: 'pending',
  active: 'running',
  completed: 'completed',
  failed: 'failed',
};

const statusColors = {
  pending: {
    dot: 'bg-gray-300',
    line: 'bg-gray-200',
    ring: 'ring-gray-200',
  },
  active: {
    dot: 'bg-blue-500',
    line: 'bg-blue-200',
    ring: 'ring-blue-300',
  },
  completed: {
    dot: 'bg-green-500',
    line: 'bg-green-200',
    ring: 'ring-green-300',
  },
  failed: {
    dot: 'bg-red-500',
    line: 'bg-red-200',
    ring: 'ring-red-300',
  },
};

export const Timeline: React.FC<TimelineProps> = ({ events, className = '' }) => {
  return (
    <div className={`relative ${className}`}>
      {/* Timeline container */}
      <div className="space-y-6">
        {events.map((event, index) => {
          const colors = statusColors[event.status];
          const isLast = index === events.length - 1;

          return (
            <div key={event.id} className="relative flex gap-4">
              {/* Timeline line and dot */}
              <div className="relative flex flex-col items-center">
                {/* Dot */}
                <div
                  className={`
                    relative z-10
                    w-3 h-3 rounded-full
                    ${colors.dot}
                    ${event.status === 'active' ? `ring-4 ${colors.ring} animate-pulse` : ''}
                    transition-all duration-300
                  `}
                >
                  {event.status === 'completed' && (
                    <svg
                      className="absolute inset-0 w-3 h-3 text-white"
                      fill="currentColor"
                      viewBox="0 0 12 12"
                    >
                      <path d="M10 3L4.5 8.5L2 6" stroke="white" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round" />
                    </svg>
                  )}
                  {event.status === 'failed' && (
                    <svg
                      className="absolute inset-0 w-3 h-3 text-white"
                      fill="none"
                      viewBox="0 0 12 12"
                    >
                      <path d="M3 3L9 9M9 3L3 9" stroke="white" strokeWidth="2" strokeLinecap="round" />
                    </svg>
                  )}
                </div>

                {/* Vertical line */}
                {!isLast && (
                  <div
                    className={`
                      w-0.5 h-full min-h-[3rem] mt-1
                      ${colors.line}
                      transition-all duration-300
                    `}
                  />
                )}
              </div>

              {/* Event content */}
              <div className="flex-1 pb-8 animate-fade-in">
                {/* Header */}
                <div className="flex items-start justify-between gap-4 mb-2">
                  <div className="flex-1">
                    <h3 className="font-semibold text-gray-900 text-sm flex items-center gap-2">
                      {event.icon && <span className="text-base">{event.icon}</span>}
                      {event.title}
                    </h3>
                    <p className="text-xs text-gray-500 mt-1">{event.timestamp}</p>
                  </div>
                  <StatusBadge variant={statusToVariant[event.status]} showPulse={event.status === 'active'}>
                    {event.status}
                  </StatusBadge>
                </div>

                {/* Description */}
                {event.description && (
                  <div className="mt-2 p-3 bg-gray-50 rounded-lg border border-gray-200">
                    <p className="text-sm text-gray-700 leading-relaxed">{event.description}</p>
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* Empty state */}
      {events.length === 0 && (
        <div className="text-center py-12">
          <div className="text-4xl mb-3 opacity-50">📋</div>
          <h3 className="text-lg font-semibold text-gray-900 mb-2">No Events Yet</h3>
          <p className="text-gray-500 text-sm">Timeline events will appear here</p>
        </div>
      )}
    </div>
  );
};

export default Timeline;
