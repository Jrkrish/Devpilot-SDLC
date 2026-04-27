"use client";

import { useWorkflowStore } from "@/lib/store/workflowStore";

export default function Header() {
  const { projectName, epicKey, currentPhase, useAgents, resetWorkflow } = useWorkflowStore();

  // Jira domain for links
  const JIRA_DOMAIN = 'sdlcproject.atlassian.net';

  return (
    <header className="fixed top-0 left-72 right-0 z-40 bg-[#161b22]/95 border-b border-[#30363d]">
      <div className="px-8 py-4">
        <div className="flex items-center justify-between">
          {/* Left Section */}
          <div className="flex items-center gap-6">
            {/* Breadcrumb */}
            <div className="flex items-center gap-2 text-sm">
              <span className="text-[#8b949e]">SDLC Workflow</span>
              {epicKey && (
                <>
                  <span className="text-[#6e7681]">/</span>
                  <a 
                    href={`https://${JIRA_DOMAIN}/browse/${epicKey}`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-[#2684FF] font-mono font-medium hover:underline"
                  >
                    {epicKey}
                  </a>
                </>
              )}
              {projectName && (
                <>
                  <span className="text-[#6e7681]">/</span>
                  <span className="text-white font-medium truncate max-w-[200px]">{projectName}</span>
                </>
              )}
            </div>
          </div>

          {/* Right Section */}
          <div className="flex items-center gap-4">
            {/* Status Indicators */}
            <div className="flex items-center gap-3">
              {/* Agent Mode Status */}
              <div className={`flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-medium ${
                useAgents 
                  ? 'bg-[#10b981]/15 text-[#10b981]' 
                  : 'bg-[#6e7681]/15 text-[#6e7681]'
              }`}>
                <span className={`w-2 h-2 rounded-full ${useAgents ? 'bg-[#10b981]' : 'bg-[#6e7681]'}`} />
                {useAgents ? 'AI Agents Active' : 'Standard Mode'}
              </div>

              {/* Current Phase Badge */}
              <div className="px-3 py-1.5 bg-[#0052CC]/15 text-[#2684FF] rounded-full text-xs font-medium">
                {currentPhase}
              </div>
            </div>

            {/* Divider */}
            <div className="w-px h-8 bg-[#30363d]" />

            {/* Action Buttons */}
            <div className="flex items-center gap-2">
              {/* Jira Link */}
              <a 
                href={`https://${JIRA_DOMAIN}/jira/software/projects/DEV/boards`}
                target="_blank"
                rel="noopener noreferrer"
                className="p-2 text-[#8b949e] hover:text-[#2684FF] hover:bg-[#0052CC]/10 rounded-lg transition-all"
                title="Open Jira Board"
              >
                <svg className="w-5 h-5" viewBox="0 0 24 24" fill="currentColor">
                  <path d="M11.53 2.3L11.1 2.86c-.41.52-.78 1.09-1.11 1.69-.41.75-.77 1.54-1.07 2.35-.42 1.13-.73 2.3-.95 3.49-.16.88-.27 1.78-.33 2.68-.04.58-.06 1.16-.05 1.75.01.78.05 1.56.13 2.33.1.95.26 1.89.47 2.81.18.81.41 1.6.69 2.37.24.66.52 1.31.84 1.93l.38.73c.1.18.32.25.5.16l.13-.07c.17-.09.24-.3.16-.47l-.38-.73c-.3-.59-.56-1.2-.78-1.83-.26-.73-.47-1.48-.64-2.25-.2-.88-.35-1.78-.44-2.68-.08-.74-.12-1.48-.13-2.23-.01-.56.01-1.12.05-1.67.06-.87.17-1.73.33-2.58.21-1.15.51-2.28.91-3.36.29-.78.63-1.53 1.02-2.24.32-.58.68-1.13 1.07-1.64l.4-.52c.12-.16.09-.38-.07-.5-.15-.12-.37-.09-.49.07z"/>
                  <path d="M12.47 2.3l.43.56c.39.52.75 1.07 1.07 1.64.39.71.73 1.46 1.02 2.24.4 1.08.7 2.21.91 3.36.16.85.27 1.71.33 2.58.04.55.06 1.11.05 1.67-.01.75-.05 1.49-.13 2.23-.09.9-.24 1.8-.44 2.68-.17.77-.38 1.52-.64 2.25-.22.63-.48 1.24-.78 1.83l-.38.73c-.08.17-.01.38.16.47l.13.07c.18.09.4.02.5-.16l.38-.73c.32-.62.6-1.27.84-1.93.28-.77.51-1.56.69-2.37.21-.92.37-1.86.47-2.81.08-.77.12-1.55.13-2.33.01-.59-.01-1.17-.05-1.75-.06-.9-.17-1.8-.33-2.68-.22-1.19-.53-2.36-.95-3.49-.3-.81-.66-1.6-1.07-2.35-.33-.6-.7-1.17-1.11-1.69l-.43-.56c-.12-.16-.34-.19-.5-.07-.15.12-.18.34-.06.5z"/>
                </svg>
              </a>

              {/* Settings */}
              <button className="p-2 text-[#8b949e] hover:text-white hover:bg-[#1c2128] rounded-lg transition-all">
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                </svg>
              </button>

              {/* Reset Workflow Button */}
              <button 
                onClick={resetWorkflow}
                className="flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-[#0052CC] to-[#2684FF] hover:from-[#0047b3] hover:to-[#1a75e8] text-white text-sm font-medium rounded-lg shadow-lg shadow-[#0052CC]/20 transition-all"
              >
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                </svg>
                New Workflow
              </button>
            </div>
          </div>
        </div>
      </div>
    </header>
  );
}
