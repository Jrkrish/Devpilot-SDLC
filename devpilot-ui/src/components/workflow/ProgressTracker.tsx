/**
 * Progress Tracker Component
 * Premium SDLC workflow progress indicator
 */

'use client';

import React from 'react';
import { useWorkflowStore } from '@/lib/store/workflowStore';
import { useUIStore } from '@/lib/store/uiStore';
import { SDLCPhase } from '@/lib/types/jira';

// Map SDLCPhase to tab ID
const PHASE_TO_TAB: Record<SDLCPhase, string> = {
  'requirements': 'requirements',
  'design': 'design',
  'development': 'code',
  'testing': 'tests',
  'deployment': 'deployment',
  'completed': 'deployment',
};

// SDLC Phases (5 phases - user stories in requirements, security in code, QA in testing)
const JIRA_SDLC_PHASES: { id: SDLCPhase; name: string; icon: string }[] = [
  { id: 'requirements', name: 'Req', icon: '📋' },
  { id: 'design', name: 'Design', icon: '🎨' },
  { id: 'development', name: 'Dev', icon: '💻' },
  { id: 'testing', name: 'Test', icon: '🧪' },
  { id: 'deployment', name: 'Deploy', icon: '🚀' },
];

export const ProgressTracker: React.FC = () => {
  const { epicKey, currentPhase, phaseResults } = useWorkflowStore();
  const { setActiveTab } = useUIStore();

  const handlePhaseClick = (phase: SDLCPhase) => {
    const tabId = PHASE_TO_TAB[phase];
    if (tabId) setActiveTab(tabId);
  };

  const getPhaseStatus = (phase: SDLCPhase): 'completed' | 'current' | 'pending' => {
    const phaseOrder: SDLCPhase[] = ['requirements', 'design', 'development', 'testing', 'deployment'];
    const phaseResult = phaseResults[phase];
    if (phaseResult?.status === 'completed') return 'completed';
    const currentIndex = phaseOrder.indexOf(currentPhase);
    const phaseIndex = phaseOrder.indexOf(phase);
    if (phaseIndex < currentIndex) return 'completed';
    if (phaseIndex === currentIndex) return 'current';
    return 'pending';
  };

  const calculateProgress = (): number => {
    if (!epicKey) return 0;
    const phaseOrder: SDLCPhase[] = ['requirements', 'design', 'development', 'testing', 'deployment'];
    let completed = 0;
    for (const phase of phaseOrder) {
      if (phaseResults[phase]?.status === 'completed') completed++;
    }
    return Math.round((completed / phaseOrder.length) * 100);
  };

  const progress = calculateProgress();
  const JIRA_DOMAIN = 'sdlcproject.atlassian.net';

  return (
    <div className="relative bg-[#0f0f23] border border-white/10 rounded-2xl p-5 mb-6">
      <div className="absolute inset-0 bg-gradient-to-r from-violet-500/5 via-transparent to-blue-500/5 rounded-2xl pointer-events-none" />
      
      <div className="relative flex items-center gap-5">
        {epicKey && (
          <a
            href={`https://${JIRA_DOMAIN}/browse/${epicKey}`}
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-2 px-3 py-2 bg-blue-500/10 border border-blue-500/20 rounded-xl hover:bg-blue-500/20 transition-all group"
          >
            <div className="w-6 h-6 rounded-lg bg-gradient-to-br from-blue-500 to-blue-600 flex items-center justify-center text-white text-[10px] font-bold">
              E
            </div>
            <span className="text-blue-400 font-mono text-sm font-semibold">{epicKey}</span>
          </a>
        )}

        <div className="flex-1 relative">
          <div className="absolute top-4 left-6 right-6 h-0.5 bg-white/5 rounded-full overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-violet-500 via-purple-500 to-blue-500 rounded-full transition-all duration-700"
              style={{ width: `${progress}%` }}
            />
          </div>

          <div className="relative flex justify-between">
            {JIRA_SDLC_PHASES.map((phase) => {
              const status = getPhaseStatus(phase.id);
              const phaseResult = phaseResults[phase.id];
              const issueCount = phaseResult?.jiraIssues?.length || 0;
              
              return (
                <button
                  key={phase.id}
                  onClick={() => handlePhaseClick(phase.id)}
                  className="flex flex-col items-center cursor-pointer group"
                >
                  <div className="relative">
                    <div className={`
                      w-8 h-8 rounded-full flex items-center justify-center text-sm transition-all duration-300
                      ${status === 'completed' 
                        ? 'bg-gradient-to-br from-emerald-500 to-emerald-600 text-white shadow-lg shadow-emerald-500/25' 
                        : status === 'current'
                        ? 'bg-gradient-to-br from-violet-500 to-purple-600 text-white shadow-lg shadow-violet-500/25'
                        : 'bg-white/5 text-white/30 group-hover:bg-white/10'}
                    `}>
                      {status === 'completed' ? '✓' : phase.icon}
                    </div>
                    
                    {issueCount > 0 && (
                      <span className="absolute -top-1 -right-1 w-4 h-4 bg-blue-500 text-white text-[9px] font-bold rounded-full flex items-center justify-center">
                        {issueCount}
                      </span>
                    )}
                  </div>
                  
                  <span className={`
                    mt-2 text-[10px] font-medium transition-colors
                    ${status === 'completed' ? 'text-emerald-400' : status === 'current' ? 'text-white' : 'text-white/30 group-hover:text-white/50'}
                  `}>
                    {phase.name}
                  </span>
                </button>
              );
            })}
          </div>
        </div>

        <div className="flex items-center gap-3">
          <div className="relative w-12 h-12">
            <svg className="w-12 h-12 transform -rotate-90">
              <circle cx="24" cy="24" r="20" stroke="currentColor" strokeWidth="4" fill="none" className="text-white/5" />
              <circle cx="24" cy="24" r="20" stroke="url(#progressGradient)" strokeWidth="4" fill="none"
                strokeDasharray={`${progress * 1.256} 999`} strokeLinecap="round" className="transition-all duration-700" />
              <defs>
                <linearGradient id="progressGradient" x1="0%" y1="0%" x2="100%" y2="0%">
                  <stop offset="0%" stopColor="#8b5cf6" />
                  <stop offset="100%" stopColor="#3b82f6" />
                </linearGradient>
              </defs>
            </svg>
            <span className="absolute inset-0 flex items-center justify-center text-xs font-bold text-white">
              {progress}%
            </span>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ProgressTracker;
