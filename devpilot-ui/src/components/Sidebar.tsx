"use client";

import { useWorkflowStore } from "@/lib/store/workflowStore";
import { LLM_PROVIDERS, PROVIDER_MODELS } from "@/lib/utils/constants";
import { LLMProvider } from "@/lib/types/workflow";
import { SDLCPhase } from "@/lib/types/jira";

interface SidebarProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
}

export default function Sidebar({ activeTab, setActiveTab }: SidebarProps) {
  const {
    projectName,
    epicKey,
    currentPhase,
    llmConfig,
    useAgents,
    updateLLMConfig,
    setUseAgents,
    resetWorkflow
  } = useWorkflowStore();

  // SDLC workflow tabs (5 phases - user stories in requirements, security in code, QA in testing)
  const workflowTabs = [
    { id: "requirements", label: "Requirements", icon: "📋", phase: 'requirements' as SDLCPhase },
    { id: "design", label: "Design", icon: "🎨", phase: 'design' as SDLCPhase },
    { id: "code", label: "Development", icon: "💻", phase: 'development' as SDLCPhase },
    { id: "tests", label: "Testing", icon: "🧪", phase: 'testing' as SDLCPhase },
    { id: "deployment", label: "Deploy", icon: "🚀", phase: 'deployment' as SDLCPhase },
  ];

  // System tabs (non-workflow)
  const systemTabs = [
    { id: "observability", label: "Observability", icon: "📊" },
  ];

  const JIRA_DOMAIN = 'sdlcproject.atlassian.net';

  return (
    <aside className="fixed top-0 left-0 w-72 h-screen bg-[#0a0a1a] border-r border-white/10 flex flex-col z-50 overflow-hidden">
      {/* Gradient accent line */}
      <div className="absolute top-0 right-0 w-px h-full bg-gradient-to-b from-purple-500/50 via-blue-500/30 to-transparent" />
      
      {/* Brand Header */}
      <div className="p-6 border-b border-white/5">
        <div className="flex items-center gap-3">
          <div className="relative">
            <div className="w-11 h-11 rounded-2xl bg-gradient-to-br from-violet-600 via-purple-600 to-blue-600 flex items-center justify-center shadow-lg shadow-purple-500/25">
              <span className="text-white font-bold text-xl">D</span>
            </div>
            <div className="absolute -bottom-1 -right-1 w-4 h-4 rounded-full bg-emerald-500 border-2 border-[#0a0a1a] flex items-center justify-center">
              <span className="text-[8px]">✓</span>
            </div>
          </div>
          <div>
            <h1 className="text-xl font-bold bg-gradient-to-r from-white to-white/70 bg-clip-text text-transparent">
              DevPilot
            </h1>
            <p className="text-[11px] text-white/40 font-medium tracking-wide">AI-POWERED SDLC</p>
          </div>
        </div>

        {/* Epic Badge */}
        {epicKey && (
          <a
            href={`https://${JIRA_DOMAIN}/browse/${epicKey}`}
            target="_blank"
            rel="noopener noreferrer"
            className="mt-4 flex items-center gap-2 px-3 py-2 bg-white/5 hover:bg-white/10 border border-white/10 rounded-xl transition-all group"
          >
            <div className="w-6 h-6 rounded-lg bg-gradient-to-br from-blue-500 to-blue-600 flex items-center justify-center text-white text-[10px] font-bold">
              E
            </div>
            <span className="text-blue-400 font-mono text-sm font-semibold">{epicKey}</span>
            <svg className="w-3.5 h-3.5 text-white/30 group-hover:text-blue-400 ml-auto transition-colors" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
            </svg>
          </a>
        )}
      </div>

      {/* Navigation */}
      <nav className="flex-1 overflow-y-auto p-4 scrollbar-thin scrollbar-thumb-white/10 scrollbar-track-transparent">
        <p className="text-[10px] font-bold text-white/30 uppercase tracking-widest px-3 mb-3">
          Workflow Phases
        </p>
        <div className="space-y-1">
          {workflowTabs.map((item, index) => {
            const isActive = activeTab === item.id;
            const isCurrent = currentPhase === item.phase;
            
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-200 group relative ${
                  isActive
                    ? "bg-gradient-to-r from-violet-600/20 to-purple-600/10 text-white border border-violet-500/30"
                    : "text-white/60 hover:bg-white/5 hover:text-white border border-transparent"
                }`}
              >
                {/* Active indicator */}
                {isActive && (
                  <div className="absolute left-0 top-1/2 -translate-y-1/2 w-1 h-6 bg-gradient-to-b from-violet-500 to-purple-500 rounded-r-full" />
                )}
                
                <span className="text-base w-6 text-center opacity-80 group-hover:opacity-100 transition-opacity">
                  {item.icon}
                </span>
                <span className="flex-1 text-left">{item.label}</span>
                
                {/* Step number */}
                <span className={`text-[10px] font-bold w-5 h-5 rounded-lg flex items-center justify-center transition-all ${
                  isActive 
                    ? 'bg-violet-500/30 text-violet-300' 
                    : 'bg-white/5 text-white/30 group-hover:bg-white/10'
                }`}>
                  {index + 1}
                </span>
                
                {/* Current phase indicator */}
                {isCurrent && (
                  <span className="w-2 h-2 bg-emerald-500 rounded-full" />
                )}
              </button>
            );
          })}
        </div>

        {/* System Section */}
        <p className="text-[10px] font-bold text-white/30 uppercase tracking-widest px-3 mb-3 mt-6">
          System
        </p>
        <div className="space-y-1">
          {systemTabs.map((item) => {
            const isActive = activeTab === item.id;
            
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-200 group relative ${
                  isActive
                    ? "bg-gradient-to-r from-violet-600/20 to-purple-600/10 text-white border border-violet-500/30"
                    : "text-white/60 hover:bg-white/5 hover:text-white border border-transparent"
                }`}
              >
                {isActive && (
                  <div className="absolute left-0 top-1/2 -translate-y-1/2 w-1 h-6 bg-gradient-to-b from-violet-500 to-purple-500 rounded-r-full" />
                )}
                
                <span className="text-base w-6 text-center opacity-80 group-hover:opacity-100 transition-opacity">
                  {item.icon}
                </span>
                <span className="flex-1 text-left">{item.label}</span>
              </button>
            );
          })}
        </div>
      </nav>

      {/* LLM Configuration Panel */}
      <div className="p-4 border-t border-white/5 bg-black/20">
        <div className="flex items-center justify-between mb-3">
          <p className="text-[10px] font-bold text-white/30 uppercase tracking-widest">
            AI Configuration
          </p>
          <div className={`flex items-center gap-1.5 px-2 py-1 rounded-full text-[10px] font-semibold ${
            useAgents ? 'bg-emerald-500/20 text-emerald-400' : 'bg-white/5 text-white/40'
          }`}>
            <span className={`w-1.5 h-1.5 rounded-full ${useAgents ? 'bg-emerald-500' : 'bg-white/40'}`} />
            {useAgents ? 'Agents ON' : 'Standard'}
          </div>
        </div>
        
        {/* Provider & Model */}
        <div className="grid grid-cols-2 gap-2 mb-3">
          <select
            value={llmConfig.provider}
            onChange={(e) => {
              const provider = e.target.value as LLMProvider;
              const models = PROVIDER_MODELS[provider];
              updateLLMConfig({ provider, model: models[0] });
            }}
            className="px-2.5 py-2 text-xs bg-white/5 border border-white/10 rounded-xl text-white focus:outline-none focus:border-violet-500/50 transition-all appearance-none cursor-pointer hover:bg-white/10"
          >
            {Object.values(LLM_PROVIDERS).map((provider) => (
              <option key={provider} value={provider} className="bg-[#0a0a1a]">
                {provider}
              </option>
            ))}
          </select>
          <select
            value={llmConfig.model}
            onChange={(e) => updateLLMConfig({ model: e.target.value })}
            className="px-2.5 py-2 text-xs bg-white/5 border border-white/10 rounded-xl text-white focus:outline-none focus:border-violet-500/50 transition-all appearance-none cursor-pointer hover:bg-white/10"
          >
            {PROVIDER_MODELS[llmConfig.provider]?.map((model: string) => (
              <option key={model} value={model} className="bg-[#0a0a1a]">
                {model.length > 15 ? model.slice(0, 15) + '...' : model}
              </option>
            ))}
          </select>
        </div>

        {/* API Key */}
        <input
          type="password"
          value={llmConfig.apiKey}
          onChange={(e) => updateLLMConfig({ apiKey: e.target.value })}
          placeholder="Enter API Key..."
          className="w-full px-3 py-2 mb-3 text-xs bg-white/5 border border-white/10 rounded-xl text-white placeholder-white/30 focus:outline-none focus:border-violet-500/50 transition-all"
        />

        {/* Controls Row */}
        <div className="flex items-center gap-2">
          <label className="flex items-center gap-2 flex-1 cursor-pointer group">
            <div className="relative">
              <input
                type="checkbox"
                checked={useAgents}
                onChange={(e) => setUseAgents(e.target.checked)}
                className="sr-only"
              />
              <div className={`w-8 h-5 rounded-full transition-all duration-200 ${
                useAgents ? 'bg-gradient-to-r from-violet-600 to-purple-600' : 'bg-white/10'
              }`}>
                <div className={`absolute top-0.5 w-4 h-4 rounded-full bg-white shadow-md transition-all duration-200 ${
                  useAgents ? 'left-3.5' : 'left-0.5'
                }`} />
              </div>
            </div>
            <span className="text-[11px] text-white/50 group-hover:text-white/70 transition-colors">Multi-Agent</span>
          </label>
          
          <button
            onClick={resetWorkflow}
            className="flex items-center gap-1.5 px-3 py-1.5 bg-red-500/10 hover:bg-red-500/20 text-red-400 text-[11px] font-medium rounded-lg transition-all border border-red-500/20"
          >
            <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
            Reset
          </button>
        </div>
      </div>

      {/* Footer Status */}
      <div className="p-4 bg-gradient-to-t from-black/40 to-transparent">
        <div className="flex items-center justify-between text-[10px]">
          <span className="text-white/30">Phase</span>
          <span className="text-violet-400 font-medium capitalize">{currentPhase.replace('_', ' ')}</span>
        </div>
      </div>
    </aside>
  );
}
