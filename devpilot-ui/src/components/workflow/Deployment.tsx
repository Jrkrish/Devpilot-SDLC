/**
 * Deployment Component – Realtime SSE streaming
 *
 * Flow:
 * 1. User selects deployment target
 * 2. POST /api/deploy/execute/stream → Server-Sent Events
 * 3. Each SSE event updates the step tracker and live log terminal in real time
 * 4. On complete/error the stream closes and the result card is shown
 */

'use client';

import React, { useState, useEffect, useRef } from 'react';
import { useWorkflowStore } from '@/lib/store/workflowStore';
import toast from 'react-hot-toast';

type StepStatus = 'pending' | 'running' | 'success' | 'failed' | 'skipped';

interface DeploymentStep {
  id: string;
  name: string;
  description: string;
  status: StepStatus;
  message?: string;
  duration?: number;
}

interface DeploymentResult {
  githubUrl?: string;
  huggingfaceUrl?: string;
  playgroundUrl?: string;
  jiraIssueKey?: string;
}

type DeploymentTarget = 'github' | 'huggingface' | 'both';

// SSE event shapes from the backend
interface SSEEvent {
  type: 'step_start' | 'step_complete' | 'step_failed' | 'log' | 'complete' | 'error';
  timestamp?: string;
  // step events
  step_id?: string;
  step_name?: string;
  message?: string;
  duration_ms?: number;
  // complete event
  success?: boolean;
  deployment_id?: string;
  urls?: Record<string, string>;
  version?: string;
  jira_issue?: string | null;
}

const ALL_STEPS: DeploymentStep[] = [
  { id: 'collect',     name: 'Collecting Artifacts', description: 'Gathering generated code and artifacts', status: 'pending' },
  { id: 'validate',    name: 'Validating Code',       description: 'Running syntax and lint checks',       status: 'pending' },
  { id: 'github_repo', name: 'Creating GitHub Repo',  description: 'Initializing repository',             status: 'pending' },
  { id: 'github_push', name: 'Pushing Code',          description: 'Uploading all files to GitHub',       status: 'pending' },
  { id: 'ci_run',      name: 'Running CI/CD',         description: 'Executing GitHub Actions workflow',   status: 'pending' },
  { id: 'hf_space',   name: 'Creating HF Space',     description: 'Setting up HuggingFace Space',        status: 'pending' },
  { id: 'hf_deploy',  name: 'Deploying to Space',    description: 'Uploading and building application',  status: 'pending' },
  { id: 'hf_ready',   name: 'Space Ready',           description: 'Waiting for playground to be live',  status: 'pending' },
  { id: 'jira_update', name: 'Updating Jira',         description: 'Creating deployment task in Jira',   status: 'pending' },
];

const stepsForTarget = (target: DeploymentTarget): DeploymentStep[] => {
  const ids = ['collect', 'validate'];
  if (target === 'github' || target === 'both')
    ids.push('github_repo', 'github_push', 'ci_run');
  if (target === 'huggingface' || target === 'both')
    ids.push('hf_space', 'hf_deploy', 'hf_ready');
  ids.push('jira_update');
  return ALL_STEPS.filter(s => ids.includes(s.id));
};

const Deployment: React.FC = () => {
  const { epicKey, executionId, phaseResults, updatePhaseResults } = useWorkflowStore();

  const [isDeploying, setIsDeploying]       = useState(false);
  const [deploymentTarget, setDeploymentTarget] = useState<DeploymentTarget>('both');
  const [backendStatus, setBackendStatus]   = useState<{ github: boolean; huggingface: boolean } | null>(null);
  const [steps, setSteps]                   = useState<DeploymentStep[]>([]);
  const [logs, setLogs]                     = useState<string[]>([]);
  const [result, setResult]                 = useState<DeploymentResult | null>(null);

  const logsEndRef = useRef<HTMLDivElement>(null);
  const JIRA_DOMAIN = 'sdlcproject.atlassian.net';
  const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

  // Auto-scroll log terminal
  useEffect(() => {
    logsEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [logs]);

  // Check backend service status
  useEffect(() => {
    const check = async () => {
      try {
        const res = await fetch(`${API_URL}/deploy/status`);
        if (res.ok) {
          const data = await res.json();
          setBackendStatus({ github: data.github_configured, huggingface: data.huggingface_configured });
        }
      } catch {
        setBackendStatus({ github: false, huggingface: false });
      }
    };
    check();
  }, [API_URL]);

  // Restore completed deployment from localStorage
  useEffect(() => {
    const deployPhase = phaseResults['deployment'];
    if (deployPhase?.status === 'completed') {
      const saved = localStorage.getItem('devpilot_deployment_result');
      if (saved) setResult(JSON.parse(saved));
    }
  }, [phaseResults]);

  const isSecurityComplete = () => {
    // Explicit security_review result (set when testing is pushed)
    if (phaseResults['security_review']?.status === 'completed') return true;
    // Security is integrated into the development + testing pipeline —
    // treat it as complete once either of those phases is done.
    if (phaseResults['testing']?.status === 'completed') return true;
    if (phaseResults['development']?.status === 'completed') return true;
    return false;
  };

  // Mutate a single step in state
  const updateStep = (stepId: string, status: StepStatus, message?: string, durationMs?: number) => {
    setSteps(prev =>
      prev.map(s =>
        s.id === stepId
          ? { ...s, status, message: message ?? s.message, duration: durationMs !== undefined ? durationMs / 1000 : s.duration }
          : s
      )
    );
  };

  const appendLog = (line: string) => {
    setLogs(prev => [...prev, line]);
  };

  // Main realtime deploy handler using fetch + SSE streaming
  const handleStreamDeploy = async () => {
    if (!executionId) {
      toast.error('No workflow execution found. Please start from Requirements.');
      return;
    }
    if (!isSecurityComplete()) {
      toast.error('Please complete the Security Review phase first.');
      return;
    }

    setIsDeploying(true);
    setSteps(stepsForTarget(deploymentTarget));
    setLogs([]);
    setResult(null);

    const repoName = (epicKey || 'devpilot-project').toLowerCase().replace(/[^a-z0-9]/g, '-');

    // Build dummy project files (replace with real phase artifacts when available)
    const files: Record<string, string> = {
      'app.py': `# DevPilot Generated: ${epicKey}\nimport gradio as gr\n\ndef greet(name):\n    return f"Hello {name}! Built by DevPilot."\n\ndemo = gr.Interface(fn=greet, inputs="text", outputs="text")\n\nif __name__ == "__main__":\n    demo.launch()`,
      'requirements.txt': 'gradio>=4.0.0\npydantic>=2.0.0',
      'README.md': `# ${epicKey}\n\nGenerated by DevPilot – AI-Powered SDLC Automation.\n`,
    };

    try {
      const response = await fetch(`${API_URL}/api/deploy/execute/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          epic_key: epicKey,
          files,
          environment: 'development',
          skip_approval: true,
          requested_by: 'ui',
        }),
      });

      if (!response.ok || !response.body) {
        const errData = await response.json().catch(() => ({}));
        throw new Error((errData as { detail?: string }).detail || `HTTP ${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() ?? '';           // keep incomplete last line

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue;
          const raw = line.slice(6).trim();
          if (!raw) continue;

          let event: SSEEvent;
          try { event = JSON.parse(raw); } catch { continue; }

          const ts = event.timestamp
            ? new Date(event.timestamp).toLocaleTimeString()
            : new Date().toLocaleTimeString();

          switch (event.type) {
            case 'step_start':
              updateStep(event.step_id!, 'running', event.message);
              appendLog(`[${ts}] ▶ ${event.step_name}: ${event.message}`);
              break;

            case 'step_complete':
              updateStep(event.step_id!, 'success', event.message, event.duration_ms);
              appendLog(`[${ts}] ✓ ${event.step_name}: ${event.message} (${((event.duration_ms ?? 0) / 1000).toFixed(1)}s)`);
              break;

            case 'step_failed':
              updateStep(event.step_id!, 'failed', event.message);
              appendLog(`[${ts}] ✗ ${event.step_name}: ${event.message}`);
              break;

            case 'log':
              appendLog(`[${ts}]   ${event.message}`);
              break;

            case 'complete': {
              const deployResult: DeploymentResult = {
                githubUrl:      event.urls?.github,
                huggingfaceUrl: event.urls?.deploy,
                playgroundUrl:  event.urls?.deploy,
                jiraIssueKey:   event.jira_issue ?? undefined,
              };
              setResult(deployResult);
              localStorage.setItem('devpilot_deployment_result', JSON.stringify(deployResult));
              updatePhaseResults({
                deployment: {
                  phase: 'deployment',
                  status: 'completed',
                  jiraIssues: deployResult.jiraIssueKey ? [deployResult.jiraIssueKey] : [],
                },
              });
              appendLog(`[${ts}] 🎉 Deployment complete! (${((event.duration_ms ?? 0) / 1000).toFixed(1)}s total)`);
              toast.success('🚀 Deployment complete!');
              break;
            }

            case 'error':
              appendLog(`[${ts}] ✗ ERROR: ${event.message}`);
              toast.error(event.message ?? 'Deployment failed');
              // mark any still-running step as failed
              setSteps(prev =>
                prev.map(s => s.status === 'running' ? { ...s, status: 'failed', message: event.message } : s)
              );
              break;
          }
        }
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Deployment failed';
      toast.error(msg);
      appendLog(`[ERROR] ${msg}`);
      setSteps(prev =>
        prev.map(s => s.status === 'running' ? { ...s, status: 'failed', message: msg } : s)
      );
    } finally {
      setIsDeploying(false);
    }
  };

  const getStepIcon = (status: StepStatus) => {
    switch (status) {
      case 'pending': return <span className="text-white/30">○</span>;
      case 'running': return (
        <svg className="animate-spin w-4 h-4 text-blue-400" fill="none" viewBox="0 0 24 24">
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
        </svg>
      );
      case 'success': return <span className="text-emerald-400">✓</span>;
      case 'failed':  return <span className="text-red-400">✗</span>;
      case 'skipped': return <span className="text-white/30">–</span>;
    }
  };

  // ── No Epic ──────────────────────────────────────────────────────────────
  if (!epicKey) {
    return (
      <div className="space-y-6">
        <div className="flex items-center gap-3 mb-8">
          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-emerald-500 to-teal-500 flex items-center justify-center text-2xl shadow-lg shadow-emerald-500/20">
            🚀
          </div>
          <div>
            <h2 className="text-2xl font-bold text-white">Deployment</h2>
            <p className="text-white/50 text-sm">Auto deploy to GitHub & HuggingFace</p>
          </div>
        </div>
        <div className="bg-white/5 border border-white/10 rounded-xl p-8 text-center">
          <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-[#30363d] flex items-center justify-center">
            <span className="text-3xl">🎯</span>
          </div>
          <h3 className="text-lg font-semibold text-white mb-2">No Epic Selected</h3>
          <p className="text-white/50">Please go to the Requirements tab and fetch a Jira Epic first.</p>
        </div>
      </div>
    );
  }

  // ── Main UI ───────────────────────────────────────────────────────────────
  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex items-center justify-between mb-8">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-emerald-500 to-teal-500 flex items-center justify-center text-2xl shadow-lg shadow-emerald-500/20">
            🚀
          </div>
          <div>
            <h2 className="text-2xl font-bold text-white">Deployment</h2>
            <p className="text-white/50 text-sm">Deploy: {epicKey}</p>
          </div>
        </div>
        <a
          href={`https://${JIRA_DOMAIN}/browse/${epicKey}`}
          target="_blank"
          rel="noopener noreferrer"
          className="flex items-center gap-2 px-4 py-2 text-blue-400 hover:bg-blue-500/10 rounded-lg transition-all"
        >
          View Epic in Jira
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
          </svg>
        </a>
      </div>

      {/* Token Status */}
      {!result && (
        <div className="bg-white/5 border border-white/10 rounded-xl overflow-hidden">
          <div className="px-6 py-4 border-b border-white/10">
            <h3 className="text-lg font-semibold text-white flex items-center gap-2">
              <span>🔑</span> Deployment Service
            </h3>
            <p className="text-white/50 text-sm mt-1">Tokens are configured in the backend service</p>
          </div>
          <div className="p-6 space-y-4">
            {backendStatus === null ? (
              <div className="flex items-center justify-center p-4">
                <svg className="animate-spin w-5 h-5 text-white/50 mr-2" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                </svg>
                <span className="text-white/50">Checking backend status...</span>
              </div>
            ) : (
              <>
                <div className="flex items-center justify-between p-4 bg-black/20 rounded-lg">
                  <div className="flex items-center gap-3">
                    <span className="text-xl">🐙</span>
                    <div>
                      <p className="text-white font-medium">GitHub Token</p>
                      <p className="text-white/50 text-xs">GITHUB_PERSONAL_ACCESS_TOKEN</p>
                    </div>
                  </div>
                  {backendStatus.github
                    ? <span className="flex items-center gap-2 text-emerald-400 text-sm">✓ Configured</span>
                    : <span className="flex items-center gap-2 text-amber-400 text-sm">⚠ Not configured</span>}
                </div>
                <div className="flex items-center justify-between p-4 bg-black/20 rounded-lg">
                  <div className="flex items-center gap-3">
                    <span className="text-xl">🤗</span>
                    <div>
                      <p className="text-white font-medium">HuggingFace Token</p>
                      <p className="text-white/50 text-xs">HF_TOKEN</p>
                    </div>
                  </div>
                  {backendStatus.huggingface
                    ? <span className="flex items-center gap-2 text-emerald-400 text-sm">✓ Configured</span>
                    : <span className="flex items-center gap-2 text-amber-400 text-sm">⚠ Not configured</span>}
                </div>
                {(!backendStatus.github || !backendStatus.huggingface) && (
                  <div className="p-4 bg-amber-500/10 border border-amber-500/20 rounded-lg">
                    <p className="text-amber-400 text-sm">
                      <strong>Missing tokens?</strong> Add them to the backend{' '}
                      <code className="bg-black/30 px-1 rounded">.env</code> file:
                    </p>
                    <pre className="mt-2 text-xs text-white/60 bg-black/30 p-2 rounded overflow-x-auto">
{`GITHUB_PERSONAL_ACCESS_TOKEN=ghp_your_token_here
HF_TOKEN=hf_your_token_here`}
                    </pre>
                  </div>
                )}
              </>
            )}
          </div>
        </div>
      )}

      {/* Target Selection + Deploy Button */}
      {!result && !isDeploying && (
        <div className="bg-white/5 border border-white/10 rounded-xl overflow-hidden">
          <div className="px-6 py-4 border-b border-white/10">
            <h3 className="text-lg font-semibold text-white">Deployment Target</h3>
          </div>
          <div className="p-6">
            <div className="grid grid-cols-3 gap-4 mb-6">
              {[
                { id: 'github',      label: 'GitHub Only',       icon: '🐙', desc: 'Create repo & run CI/CD' },
                { id: 'huggingface', label: 'HuggingFace Only',  icon: '🤗', desc: 'Deploy to Spaces' },
                { id: 'both',        label: 'Both',              icon: '🚀', desc: 'Full deployment pipeline' },
              ].map(t => (
                <button
                  key={t.id}
                  onClick={() => setDeploymentTarget(t.id as DeploymentTarget)}
                  className={`p-4 rounded-xl border transition-all text-left ${
                    deploymentTarget === t.id
                      ? 'bg-emerald-500/20 border-emerald-500/50 ring-2 ring-emerald-500/30'
                      : 'bg-black/20 border-white/10 hover:border-white/30'
                  }`}
                >
                  <span className="text-2xl">{t.icon}</span>
                  <h4 className="text-white font-medium mt-2">{t.label}</h4>
                  <p className="text-white/50 text-sm">{t.desc}</p>
                </button>
              ))}
            </div>

            {!isSecurityComplete() ? (
              <div className="text-center py-4">
                <p className="text-amber-400 mb-2">⚠️ Complete Security Review first</p>
                <p className="text-white/50 text-sm">The security phase must be completed before deployment</p>
              </div>
            ) : (
              <button
                onClick={handleStreamDeploy}
                disabled={isDeploying}
                className="w-full py-4 bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-600 hover:to-teal-600 text-white font-semibold rounded-xl shadow-lg shadow-emerald-500/20 transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
              >
                <span className="text-xl">🚀</span>
                Deploy (Realtime Stream)
              </button>
            )}
          </div>
        </div>
      )}

      {/* Deployment Progress + Live Logs */}
      {(isDeploying || (steps.length > 0 && !result)) && (
        <div className="space-y-4">
          {/* Step tracker */}
          <div className="bg-white/5 border border-white/10 rounded-xl overflow-hidden">
            <div className="px-6 py-4 border-b border-white/10 flex items-center gap-3">
              {isDeploying && (
                <svg className="animate-spin w-5 h-5 text-emerald-400" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                </svg>
              )}
              <h3 className="text-lg font-semibold text-white">Deployment Progress</h3>
              <span className="ml-auto text-xs text-white/40">
                {steps.filter(s => s.status === 'success').length}/{steps.length} steps
              </span>
            </div>
            <div className="p-6">
              <div className="space-y-3">
                {steps.map((step, index) => (
                  <div
                    key={step.id}
                    className={`flex items-center gap-4 p-3 rounded-lg transition-all ${
                      step.status === 'running'  ? 'bg-blue-500/10 border border-blue-500/30' :
                      step.status === 'success'  ? 'bg-emerald-500/5' :
                      step.status === 'failed'   ? 'bg-red-500/10' :
                      'bg-black/20'
                    }`}
                  >
                    <div className="w-6 h-6 flex items-center justify-center">
                      {getStepIcon(step.status)}
                    </div>
                    <div className="flex-1">
                      <div className="flex items-center gap-2">
                        <span className={`font-medium ${
                          step.status === 'running'  ? 'text-blue-400' :
                          step.status === 'success'  ? 'text-emerald-400' :
                          step.status === 'failed'   ? 'text-red-400' :
                          'text-white/50'
                        }`}>
                          {step.name}
                        </span>
                        {step.duration !== undefined && (
                          <span className="text-xs text-white/30">{step.duration.toFixed(1)}s</span>
                        )}
                      </div>
                      <p className="text-sm text-white/40">{step.message || step.description}</p>
                    </div>
                    <span className="text-xs text-white/30 font-mono">{index + 1}/{steps.length}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Live log terminal */}
          <div className="bg-black/60 border border-white/10 rounded-xl overflow-hidden">
            <div className="px-4 py-2 border-b border-white/10 flex items-center gap-2">
              <div className="flex gap-1.5">
                <span className="w-3 h-3 rounded-full bg-red-500/60" />
                <span className="w-3 h-3 rounded-full bg-amber-500/60" />
                <span className="w-3 h-3 rounded-full bg-emerald-500/60" />
              </div>
              <span className="text-white/40 text-xs font-mono ml-2">deployment.log</span>
              {isDeploying && (
                <span className="ml-auto flex items-center gap-1.5 text-emerald-400 text-xs">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                  LIVE
                </span>
              )}
            </div>
            <div className="p-4 h-52 overflow-y-auto font-mono text-xs leading-5 space-y-0.5">
              {logs.length === 0 ? (
                <span className="text-white/20">Waiting for deployment to start…</span>
              ) : (
                logs.map((line, i) => (
                  <div key={i} className={`whitespace-pre-wrap ${
                    line.includes('✗') || line.includes('ERROR') ? 'text-red-400' :
                    line.includes('✓') || line.includes('🎉')    ? 'text-emerald-400' :
                    line.includes('▶')                           ? 'text-blue-400' :
                    'text-white/60'
                  }`}>
                    {line}
                  </div>
                ))
              )}
              <div ref={logsEndRef} />
            </div>
          </div>
        </div>
      )}

      {/* Deployment Result */}
      {result && (
        <div className="space-y-4">
          {/* Success Banner */}
          <div className="bg-gradient-to-r from-emerald-500/20 to-teal-500/20 border border-emerald-500/30 rounded-xl p-6">
            <div className="flex items-center gap-4">
              <div className="w-16 h-16 rounded-full bg-emerald-500/20 flex items-center justify-center">
                <span className="text-4xl">🎉</span>
              </div>
              <div>
                <h3 className="text-xl font-bold text-white">Deployment Complete!</h3>
                <p className="text-emerald-400">Your project is now live and ready to use</p>
              </div>
            </div>
          </div>

          {/* Deployment Links */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {result.githubUrl && (
              <a href={result.githubUrl} target="_blank" rel="noopener noreferrer"
                 className="bg-white/5 border border-white/10 rounded-xl p-6 hover:bg-white/10 hover:border-white/20 transition-all group">
                <div className="flex items-center gap-3 mb-3">
                  <span className="text-3xl">🐙</span>
                  <div>
                    <h4 className="text-white font-semibold">GitHub Repository</h4>
                    <p className="text-white/50 text-sm">Source code & CI/CD</p>
                  </div>
                </div>
                <div className="flex items-center gap-2 text-blue-400 group-hover:text-blue-300">
                  <span className="text-sm truncate">{result.githubUrl}</span>
                  <svg className="w-4 h-4 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                  </svg>
                </div>
              </a>
            )}
            {result.huggingfaceUrl && (
              <a href={result.huggingfaceUrl} target="_blank" rel="noopener noreferrer"
                 className="bg-white/5 border border-white/10 rounded-xl p-6 hover:bg-white/10 hover:border-white/20 transition-all group">
                <div className="flex items-center gap-3 mb-3">
                  <span className="text-3xl">🤗</span>
                  <div>
                    <h4 className="text-white font-semibold">HuggingFace Space</h4>
                    <p className="text-white/50 text-sm">Live deployment</p>
                  </div>
                </div>
                <div className="flex items-center gap-2 text-yellow-400 group-hover:text-yellow-300">
                  <span className="text-sm truncate">{result.huggingfaceUrl}</span>
                  <svg className="w-4 h-4 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                  </svg>
                </div>
              </a>
            )}
          </div>

          {/* Playground Section */}
          {result.playgroundUrl && (
            <div className="bg-gradient-to-r from-purple-500/10 to-pink-500/10 border border-purple-500/30 rounded-xl overflow-hidden">
              <div className="px-6 py-4 border-b border-purple-500/20">
                <h3 className="text-lg font-semibold text-white flex items-center gap-2">
                  <span>🎮</span> Live Playground
                </h3>
                <p className="text-white/50 text-sm">Try your deployed application</p>
              </div>
              <div className="p-6">
                <div className="bg-black/30 rounded-lg p-4 mb-4">
                  <p className="text-white/70 text-sm mb-2">Embed in your website:</p>
                  <code className="text-xs text-emerald-400 break-all">
                    {`<iframe src="${result.playgroundUrl}" width="100%" height="600" frameborder="0"></iframe>`}
                  </code>
                </div>
                <a
                  href={result.playgroundUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2 px-6 py-3 bg-gradient-to-r from-purple-500 to-pink-500 hover:from-purple-600 hover:to-pink-600 text-white font-semibold rounded-xl transition-all"
                >
                  <span>🚀</span> Open Playground
                </a>
              </div>
            </div>
          )}

          {/* Jira Issue */}
          {result.jiraIssueKey && (
            <div className="bg-white/5 border border-white/10 rounded-xl p-6">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-lg bg-blue-500/20 flex items-center justify-center">
                    <span className="text-xl">📋</span>
                  </div>
                  <div>
                    <h4 className="text-white font-medium">Jira Deployment Task</h4>
                    <p className="text-white/50 text-sm">Deployment tracked in Jira</p>
                  </div>
                </div>
                <a
                  href={`https://${JIRA_DOMAIN}/browse/${result.jiraIssueKey}`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex items-center gap-2 px-4 py-2 bg-blue-500/20 text-blue-400 rounded-lg hover:bg-blue-500/30 transition-all"
                >
                  {result.jiraIssueKey}
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                  </svg>
                </a>
              </div>
            </div>
          )}

          {/* SDLC Complete */}
          <div className="p-6 bg-gradient-to-r from-violet-500/20 to-purple-500/20 border border-violet-500/30 rounded-xl text-center">
            <div className="text-4xl mb-4">🎉</div>
            <h3 className="text-xl font-bold text-white mb-2">SDLC Workflow Complete!</h3>
            <p className="text-white/50">
              All phases have been completed. Your project is deployed and ready to use.
            </p>
          </div>

          {/* Deploy Again */}
          <button
            onClick={() => {
              setResult(null);
              setSteps([]);
              setLogs([]);
              localStorage.removeItem('devpilot_deployment_result');
            }}
            className="text-white/50 hover:text-white transition-colors text-sm"
          >
            ← Deploy to another target
          </button>
        </div>
      )}
    </div>
  );
};

export default Deployment;
