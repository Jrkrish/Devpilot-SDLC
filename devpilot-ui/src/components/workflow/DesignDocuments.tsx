/**
 * DesignDocuments Component — v4 (HLD-Only, Inline Diagrams)
 *
 * Tab 3 in the SDLC workflow. Single-view HLD design:
 *  • Multi-agent HLD workflow: Lead Architect → Software Architect → Review Board
 *  • Mermaid diagrams render inline within the HLD document via MarkdownRenderer
 *  • Gathered requirements (collapsible), review feedback, iteration metadata
 *  • HITL edit → Push to Jira flow (preserved)
 */

'use client';

import React, { useState, useEffect, useMemo } from 'react';
import { useWorkflowStore } from '@/lib/store/workflowStore';
import { useUIStore } from '@/lib/store/uiStore';
import { jiraWorkflowApi } from '@/lib/api/jiraWorkflow';
import type { HLDWorkflowResult } from '@/lib/api/jiraWorkflow';
import { MarkdownRenderer } from '@/components/shared/MarkdownRenderer';
import toast from 'react-hot-toast';

// ══════════════════════════════════════════════════════════
// TYPES
// ══════════════════════════════════════════════════════════

interface JiraStory {
  key: string;
  summary: string;
  status: string;
}

interface DesignDocument {
  id: string;
  title: string;
  content: string;
  type: 'functional' | 'technical';
}

type ViewState = 'initial' | 'generating' | 'review' | 'pushing' | 'complete';

// ══════════════════════════════════════════════════════════
// HELPERS
// ══════════════════════════════════════════════════════════
const parseMaybeJson = (value: unknown): unknown => {
  if (typeof value !== 'string') return value;
  const trimmed = value.trim();
  if (!trimmed) return '';
  if (!(trimmed.startsWith('{') || trimmed.startsWith('['))) return value;

  try {
    return JSON.parse(trimmed);
  } catch {
    // Some agent outputs are Python-like dict strings, so normalize and retry.
    try {
      const normalized = trimmed
        .replace(/\bNone\b/g, 'null')
        .replace(/\bTrue\b/g, 'true')
        .replace(/\bFalse\b/g, 'false')
        .replace(/([{,]\s*)'([^'\\]+?)'\s*:/g, '$1"$2":')
        .replace(/:\s*'([^'\\]*(?:\\.[^'\\]*)*)'/g, (_m, p1) => `: "${p1.replace(/"/g, '\\"')}"`)
        .replace(/([\[, ]+)\'([^'\\]*(?:\\.[^'\\]*)*)\'(?=\s*[,\]])/g, (_m, p1, p2) => `${p1}"${p2.replace(/"/g, '\\"')}"`);
      return JSON.parse(normalized);
    } catch {
      return value;
    }
  }
};

const toReadableLabel = (key: string): string =>
  key
    .replace(/_/g, ' ')
    .replace(/([a-z])([A-Z])/g, '$1 $2')
    .replace(/\s+/g, ' ')
    .trim()
    .replace(/^./, (c) => c.toUpperCase());

const asStringArray = (value: unknown): string[] => {
  const parsed = parseMaybeJson(value);
  if (Array.isArray(parsed)) {
    return parsed
      .map((v) => (v === null || v === undefined ? '' : typeof v === 'string' ? v : String(v)))
      .map((s) => s.trim())
      .filter(Boolean);
  }
  if (typeof parsed === 'string') {
    const trimmed = parsed.trim();
    return trimmed ? [trimmed] : [];
  }
  return [];
};

const asRecord = (value: unknown): Record<string, unknown> | null => {
  const parsed = parseMaybeJson(value);
  if (parsed && typeof parsed === 'object' && !Array.isArray(parsed)) return parsed as Record<string, unknown>;
  return null;
};

const listSection = (title: string, items: string[]): string => {
  if (!items.length) return `- **${title}:** N/A`;
  return `- **${title}:**\n${items.map((s) => `  - ${s}`).join('\n')}`;
};

const kvSection = (title: string, record: Record<string, unknown> | null): string => {
  if (!record) return `- **${title}:** N/A`;
  const entries = Object.entries(record);
  if (entries.length === 0) return `- **${title}:** N/A`;

  const lines = entries
    .map(([k, v]) => {
      const label = toReadableLabel(k);
      if (v === null || v === undefined || v === '') return `  - **${label}:** N/A`;
      if (typeof v === 'string' || typeof v === 'number' || typeof v === 'boolean') return `  - **${label}:** ${String(v)}`;
      // Keep nested objects readable but compact.
      const nested = JSON.stringify(parseMaybeJson(v), null, 2);
      return `  - **${label}:**\n\n\`\`\`json\n${nested}\n\`\`\``;
    })
    .join('\n');

  return `- **${title}:**\n${lines}`;
};

const formatLeadArchitectRequirements = (obj: Record<string, unknown>): string => {
  // Prefer the schema shown in the UI screenshot.
  const sector = typeof obj.sector === 'string' ? obj.sector : undefined;
  const drivers = asStringArray(obj.drivers);
  const functionalities = asStringArray(obj.functionalities ?? obj.functional_requirements ?? obj.functionalRequirements);
  const nfr = asRecord(obj.non_functional_requirement ?? obj.non_functional_requirements ?? obj.nonFunctionalRequirements);

  const looksLikeLeadArchitectSchema = Boolean(
    sector || drivers.length || functionalities.length || nfr
  );

  if (!looksLikeLeadArchitectSchema) {
    // Fallback: readable JSON
    return `\`\`\`json\n${JSON.stringify(obj, null, 2)}\n\`\`\``;
  }

  const parts: string[] = [];
  if (sector) parts.push(`- **Sector:** ${sector}`);
  parts.push(listSection('Drivers', drivers));
  parts.push(listSection('Functional Requirements', functionalities));
  parts.push(kvSection('Non-Functional Requirements', nfr));
  return parts.join('\n\n');
};

const formatRequirementsAsMarkdown = (value: unknown): string => {
  const parsedValue = parseMaybeJson(value);

  if (parsedValue === null || parsedValue === undefined || parsedValue === '') {
    return '_No gathered requirements available._';
  }

  if (typeof parsedValue === 'string') {
    return parsedValue;
  }

  if (Array.isArray(parsedValue)) {
    const items = parsedValue
      .map((v) => (v === null || v === undefined ? '' : typeof v === 'string' ? v : String(v)))
      .map((s) => s.trim())
      .filter(Boolean);
    return items.length ? items.map((s) => `- ${s}`).join('\n') : '- N/A';
  }

  if (typeof parsedValue === 'object') {
    const obj = parsedValue as Record<string, unknown>;
    return formatLeadArchitectRequirements(obj);
  }

  return String(parsedValue);
};

// ══════════════════════════════════════════════════════════
// MAIN COMPONENT
// ══════════════════════════════════════════════════════════

export const DesignDocuments: React.FC = () => {
  const {
    epicKey,
    executionId,
    phaseResults,
    setCurrentPhase,
    updatePhaseResults
  } = useWorkflowStore();

  const { setActiveTab } = useUIStore();

  // State
  const [viewState, setViewState] = useState<ViewState>('initial');
  const [userStories, setUserStories] = useState<JiraStory[]>([]);
  const [generatedDesign, setGeneratedDesign] = useState<DesignDocument[]>([]);
  const [createdJiraIssues, setCreatedJiraIssues] = useState<string[]>([]);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editContent, setEditContent] = useState('');

  // HLD state
  const [hldResult, setHldResult] = useState<HLDWorkflowResult | null>(null);

  const JIRA_DOMAIN = 'sdlcproject.atlassian.net';

  // Word count for HLD document
  const hldWordCount = useMemo(() => {
    if (!hldResult?.hldDocument) return 0;
    return hldResult.hldDocument.split(/\s+/).filter(Boolean).length;
  }, [hldResult?.hldDocument]);

  // Count architecture sections in HLD
  const sectionCount = useMemo(() => {
    if (!hldResult?.hldDocument) return 0;
    const headings = hldResult.hldDocument.match(/^#{1,3}\s+/gm);
    return headings ? headings.length : 0;
  }, [hldResult?.hldDocument]);

  // ── Load user stories from requirements phase ──
  useEffect(() => {
    const reqPhase = phaseResults['requirements'];
    const hasJiraIssues = reqPhase && reqPhase.jiraIssues && reqPhase.jiraIssues.length > 0;

    if (hasJiraIssues) {
      const fetchStories = async () => {
        const stories: JiraStory[] = [];
        for (const key of reqPhase.jiraIssues) {
          try {
            const issue = await jiraWorkflowApi.getIssue(key);
            stories.push({
              key: issue.key,
              summary: issue.summary || `User Story ${key}`,
              status: issue.status || 'To Do',
            });
          } catch {
            stories.push({ key, summary: `User Story ${key}`, status: 'To Do' });
          }
        }
        setUserStories(stories);
      };
      fetchStories();
    } else if (epicKey) {
      const fetchStoriesFromEpic = async () => {
        try {
          const epicStories = await jiraWorkflowApi.getEpicStories(epicKey);
          if (epicStories && epicStories.length > 0) {
            const stories: JiraStory[] = epicStories.map((s: any) => ({
              key: s.key,
              summary: s.summary || `Story ${s.key}`,
              status: s.status || 'To Do',
            }));
            setUserStories(stories);
            updatePhaseResults({
              requirements: {
                phase: 'requirements',
                status: 'completed',
                jiraIssues: stories.map((s) => s.key),
              },
            });
          }
        } catch (err) {
          console.error('Failed to fetch stories from epic:', err);
        }
      };
      fetchStoriesFromEpic();
    }

    // Restore completed state
    const designPhase = phaseResults['design'];
    if (designPhase && designPhase.status === 'completed') {
      setViewState('complete');
      if (designPhase.jiraIssues) setCreatedJiraIssues(designPhase.jiraIssues);
    }
  }, [phaseResults, epicKey]);

  // ── Handlers ──

  const handleGenerateDesign = async () => {
    if (!executionId) {
      toast.error('No workflow execution found. Please start from Requirements.');
      return;
    }
    if (userStories.length === 0) {
      toast.error('No user stories found. Complete the User Stories phase first.');
      return;
    }

    setViewState('generating');

    try {
      const response = await jiraWorkflowApi.generateDesignPreview(executionId, epicKey || undefined);

      if (response.documents && response.documents.length > 0) {
        const designDocs: DesignDocument[] = response.documents.map((d: any) => ({
          id: d.id,
          title: d.title,
          content: d.content,
          type: d.type === 'technical' ? 'technical' : 'functional',
        }));
        setGeneratedDesign(designDocs);

        // Capture HLD workflow result (primary output)
        if (response.hld) {
          setHldResult(response.hld);
        }

        setViewState('review');
        toast.success(
          response.hld?.hldDocument
            ? `HLD generated — ${response.hld.iteration} iteration(s), status: ${response.hld.status?.replace(/_/g, ' ')}`
            : `Generated ${designDocs.length} design documents`
        );
      } else {
        toast.error('No design documents were generated');
        setViewState('initial');
      }
    } catch (error: any) {
      console.error('Design generation failed:', error);
      toast.error(error.message || 'Failed to generate design documents');
      setViewState('initial');
    }
  };

  const handlePushToJira = async () => {
    if (!executionId) { toast.error('No execution ID'); return; }
    if (generatedDesign.length === 0) { toast.error('No documents to push'); return; }
    setViewState('pushing');
    try {
      const response = await jiraWorkflowApi.pushDesignToJira(executionId, generatedDesign, epicKey ?? undefined);
      if (response.success) {
        setCreatedJiraIssues(response.createdIssues);
        updatePhaseResults({ design: { phase: 'design', status: 'completed', jiraIssues: response.createdIssues } });
        setCurrentPhase('development');
        setViewState('complete');
        toast.success(response.message);
      } else {
        toast.error('Failed to push design to Jira');
        setViewState('review');
      }
    } catch (error: any) {
      toast.error(error.message || 'Failed to push design to Jira');
      setViewState('review');
    }
  };

  const openInJira = (issueKey: string) => window.open(`https://${JIRA_DOMAIN}/browse/${issueKey}`, '_blank');

  // ══════════════════════════════════════════════════════
  // RENDER
  // ══════════════════════════════════════════════════════

  // No Epic selected
  if (!epicKey) {
    return (
      <div className="space-y-6">
        <div className="flex items-center gap-3 mb-8">
          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-[#10b981] to-[#34d399] flex items-center justify-center text-2xl shadow-lg shadow-[#10b981]/20">🏗️</div>
          <div>
            <h2 className="text-2xl font-bold text-white">High-Level Design (HLD)</h2>
            <p className="text-white/50 text-sm">Multi-agent AI workflow for architecture design</p>
          </div>
        </div>
        <div className="bg-white/5 border border-white/10 rounded-xl p-8 text-center">
          <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-[#30363d] flex items-center justify-center"><span className="text-3xl">🎯</span></div>
          <h3 className="text-lg font-semibold text-white mb-2">No Epic Selected</h3>
          <p className="text-white/50">Please go to the Requirements tab and fetch a Jira Epic first.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* ── Page Header ── */}
      <div className="flex items-center justify-between mb-8">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-[#10b981] to-[#34d399] flex items-center justify-center text-2xl shadow-lg shadow-[#10b981]/20">🏗️</div>
          <div>
            <h2 className="text-2xl font-bold text-white">High-Level Design (HLD)</h2>
            <p className="text-white/50 text-sm">Multi-agent AI workflow: Lead Architect → Software Architect → Review Board</p>
          </div>
        </div>
        <button onClick={() => openInJira(epicKey)} className="flex items-center gap-2 px-4 py-2 text-blue-400 hover:text-[#0052CC] hover:bg-[#0052CC]/10 rounded-lg transition-all">
          View Epic in Jira
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" /></svg>
        </button>
      </div>

      {/* ── User Stories Summary ── */}
      <div className="bg-white/5 border border-white/10 rounded-xl overflow-hidden">
        <div className="px-6 py-4 border-b border-white/10">
          <h3 className="text-lg font-semibold text-white flex items-center gap-2">
            <span className="text-lg">📝</span>
            User Stories from Previous Phase ({userStories.length})
          </h3>
          <p className="text-xs text-white/30 mt-1">Design documents will be based on these stories</p>
        </div>
        <div className="p-4">
          {userStories.length === 0 ? (
            <div className="text-center py-6">
              <p className="text-white/50">No user stories found.</p>
              <p className="text-sm text-white/30 mt-1">Complete the Requirements phase first.</p>
              <button onClick={() => setActiveTab('requirements')} className="mt-4 px-4 py-2 bg-[#7B61FF]/20 text-[#a78bfa] rounded-lg hover:bg-[#7B61FF]/30 transition-all">
                Go to Requirements →
              </button>
            </div>
          ) : (
            <div className="flex flex-wrap gap-2">
              {userStories.map((story) => (
                <button key={story.key} onClick={() => openInJira(story.key)} className="flex items-center gap-2 px-3 py-2 bg-black/30 border border-white/10 rounded-lg hover:border-[#7B61FF] transition-all">
                  <div className="w-6 h-6 rounded bg-[#7B61FF]/20 flex items-center justify-center"><span className="text-[#7B61FF] font-bold text-xs">S</span></div>
                  <span className="text-white font-mono text-sm">{story.key}</span>
                  <svg className="w-3 h-3 text-white/30" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" /></svg>
                </button>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* ── Initial State ── */}
      {viewState === 'initial' && userStories.length > 0 && (
        <div className="bg-white/5 border border-white/10 rounded-xl overflow-hidden">
          <div className="px-6 py-4 border-b border-white/10">
            <h3 className="text-lg font-semibold text-white flex items-center gap-2">
              <span className="text-lg">🤖</span> AI Multi-Agent HLD Design Engine
            </h3>
          </div>
          <div className="p-6">
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
              <div className="bg-[#161b22] border border-[#30363d] rounded-xl p-4 text-center">
                <div className="text-2xl mb-2">🏗️</div>
                <h4 className="text-white font-medium text-sm">Lead Architect</h4>
                <p className="text-white/40 text-xs mt-1">Gathers requirements from SRS</p>
              </div>
              <div className="bg-[#161b22] border border-[#30363d] rounded-xl p-4 text-center">
                <div className="text-2xl mb-2">📐</div>
                <h4 className="text-white font-medium text-sm">Software Architect</h4>
                <p className="text-white/40 text-xs mt-1">Generates HLD with Mermaid diagrams</p>
              </div>
              <div className="bg-[#161b22] border border-[#30363d] rounded-xl p-4 text-center">
                <div className="text-2xl mb-2">🔍</div>
                <h4 className="text-white font-medium text-sm">Review Board</h4>
                <p className="text-white/40 text-xs mt-1">Reviews &amp; iterates for quality</p>
              </div>
              <div className="bg-[#161b22] border border-[#30363d] rounded-xl p-4 text-center">
                <div className="text-2xl mb-2">📊</div>
                <h4 className="text-white font-medium text-sm">Live Diagrams</h4>
                <p className="text-white/40 text-xs mt-1">System, data, deployment diagrams</p>
              </div>
            </div>
            <p className="text-white/50 mb-4 text-sm">
              Multi-agent LangGraph workflow: Lead Architect extracts requirements, Software Architect creates the HLD,
              and Design Authority Review Board iterates until satisfied. Includes <strong className="text-white">Mermaid diagrams</strong> for all architecture views.
            </p>
            <button onClick={handleGenerateDesign} className="w-full flex items-center justify-center gap-2 px-6 py-3 bg-gradient-to-r from-[#10b981] to-[#34d399] hover:from-[#059669] hover:to-[#10b981] text-white font-semibold rounded-xl shadow-lg shadow-[#10b981]/20 transition-all">
              🏗️ Generate High-Level Design (HLD)
            </button>
          </div>
        </div>
      )}

      {/* ── Generating State ── */}
      {viewState === 'generating' && (
        <div className="bg-white/5 border border-white/10 rounded-xl p-8 text-center">
          <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-[#10b981]/20 flex items-center justify-center animate-pulse">
            <svg className="animate-spin w-8 h-8 text-[#10b981]" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
            </svg>
          </div>
          <h3 className="text-lg font-semibold text-white mb-2">Generating High-Level Design...</h3>
          <p className="text-white/50 text-sm">Multi-agent workflow: Lead Architect → Software Architect → Design Authority Review Board</p>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            {['Gathering Requirements', 'Generating HLD', 'Mermaid Diagrams', 'Architecture Review', 'Iteration Loop'].map((step) => (
              <span key={step} className="px-3 py-1 bg-[#7B61FF]/10 text-[#a78bfa] text-xs rounded-full animate-pulse">{step}</span>
            ))}
          </div>
        </div>
      )}

      {/* ══════════════════════════════════════════════════
          REVIEW STATE — The main advanced preview
          ══════════════════════════════════════════════════ */}
      {viewState === 'review' && (
        <div className="space-y-4">
          {/* Main content area */}
          <div className="bg-white/5 border border-white/10 rounded-xl overflow-hidden">
            <div className="px-6 py-3 border-b border-white/10">
              <p className="text-white/50 text-sm">
                ⚠️ This HLD is <strong className="text-yellow-400">NOT in Jira yet</strong>. Review the architecture, then click &quot;Push to Jira&quot;.
              </p>
            </div>

            {/* HLD Content */}
            <div className="p-6">
                <div className="space-y-4">
                  {hldResult?.hldDocument ? (
                    <>
                      {/* HLD Metadata Badges */}
                      <div className="flex flex-wrap gap-2 mb-4">
                        <span className={`px-3 py-1 text-xs rounded-full ${
                          hldResult.status === 'completed' ? 'bg-green-500/20 text-green-400' :
                          hldResult.status === 'completed_max_iterations' ? 'bg-yellow-500/20 text-yellow-400' :
                          'bg-blue-500/20 text-blue-400'
                        }`}>
                          Status: {hldResult.status.replace(/_/g, ' ')}
                        </span>
                        <span className="px-3 py-1 text-xs rounded-full bg-[#7B61FF]/20 text-[#a78bfa]">
                          Iterations: {hldResult.iteration}
                        </span>
                        <span className="px-3 py-1 text-xs rounded-full bg-[#10b981]/20 text-[#10b981]">
                          {hldWordCount} words · {sectionCount} sections
                        </span>
                      </div>

                      {/* Gathered Requirements (collapsible) */}
                      {hldResult.gatheredRequirements && (
                        <details className="bg-[#161b22] border border-[#30363d] rounded-xl overflow-hidden">
                          <summary className="px-5 py-3 cursor-pointer text-white/60 text-sm hover:text-white/80 transition-colors">
                            📋 Gathered Requirements (from Lead Architect agent)
                          </summary>
                          <div className="px-5 py-4 border-t border-[#30363d] max-h-[300px] overflow-y-auto">
                            <div className="text-[13px] leading-relaxed prose prose-sm prose-invert max-w-none">
                              <MarkdownRenderer content={formatRequirementsAsMarkdown(hldResult.gatheredRequirements)} />
                            </div>
                          </div>
                        </details>
                      )}

                      {/* HLD Document Content */}
                      <div className="bg-black/30 border border-white/10 rounded-xl p-6 max-h-[800px] overflow-y-auto prose-invert">
                        <MarkdownRenderer content={hldResult.hldDocument} />
                      </div>

                      {/* Review Feedback (collapsible) */}
                      {hldResult.reviewFeedback && (
                        <details className="bg-[#161b22] border border-[#30363d] rounded-xl overflow-hidden">
                          <summary className="px-5 py-3 cursor-pointer text-white/60 text-sm hover:text-white/80 transition-colors">
                            🔍 Design Authority Review Board Feedback
                          </summary>
                          <div className="px-5 py-4 border-t border-[#30363d] max-h-[400px] overflow-y-auto">
                            <MarkdownRenderer content={hldResult.reviewFeedback} />
                          </div>
                        </details>
                      )}
                    </>
                  ) : (
                    /* Fallback: show legacy docs when HLD wasn't generated */
                    <div className="space-y-4">
                      <div className="bg-amber-500/10 border border-amber-500/30 rounded-lg p-4 text-sm text-amber-400">
                        HLD workflow did not produce output. Showing legacy design documents below.
                      </div>
                      {generatedDesign.map((doc) => (
                        <div key={doc.id} className="bg-black/30 border border-white/10 rounded-xl overflow-hidden">
                          <div className="px-5 py-3 border-b border-white/10 flex items-center justify-between">
                            <h4 className="text-white font-semibold text-sm">{doc.title}</h4>
                            <span className="px-2 py-0.5 text-xs rounded-full bg-white/10 text-white/40">{doc.type}</span>
                          </div>
                          <div className="p-5 max-h-[500px] overflow-y-auto">
                            <MarkdownRenderer content={doc.content} />
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
            </div>
          </div>

          {/* Push to Jira button */}
          <button onClick={handlePushToJira} className="w-full flex items-center justify-center gap-2 px-6 py-4 bg-gradient-to-r from-violet-600 to-purple-500 hover:from-[#0047b3] hover:to-[#1a75e6] text-white font-semibold rounded-xl shadow-lg shadow-violet-500/20 transition-all">
            🚀 Push Design Documents to Jira
          </button>
        </div>
      )}

      {/* ── Pushing State ── */}
      {viewState === 'pushing' && (
        <div className="bg-white/5 border border-white/10 rounded-xl p-8 text-center">
          <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-[#0052CC]/20 flex items-center justify-center animate-pulse">
            <svg className="animate-spin w-8 h-8 text-[#0052CC]" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
            </svg>
          </div>
          <h3 className="text-lg font-semibold text-white mb-2">Creating in Jira...</h3>
          <p className="text-white/50">Pushing design documents to Jira</p>
        </div>
      )}

      {/* ── Complete State ── */}
      {viewState === 'complete' && (
        <div className="space-y-4">
          <div className="bg-white/5 border border-white/10 rounded-xl overflow-hidden">
            <div className="px-6 py-4 border-b border-white/10 flex items-center justify-between">
              <h3 className="text-lg font-semibold text-white flex items-center gap-2"><span>✅</span> Design Documents Created</h3>
              <span className="px-3 py-1 bg-green-500/20 text-green-400 text-sm rounded-full">Phase Complete</span>
            </div>
            <div className="p-6 space-y-3">
              {createdJiraIssues.map((issueKey) => (
                <div key={issueKey} className="flex items-center justify-between bg-black/30 border border-white/10 rounded-xl p-4">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-lg bg-[#10b981]/20 flex items-center justify-center"><span className="text-[#10b981] font-bold text-sm">D</span></div>
                    <div>
                      <p className="text-white font-medium">{issueKey}</p>
                      <p className="text-xs text-white/30">Design Document</p>
                    </div>
                  </div>
                  <button onClick={() => openInJira(issueKey)} className="flex items-center gap-1 px-3 py-1.5 text-sm text-blue-400 hover:bg-[#0052CC]/10 rounded-lg">
                    View in Jira
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" /></svg>
                  </button>
                </div>
              ))}
              <div className="mt-4 p-4 bg-[#0052CC]/10 border border-[#0052CC]/30 rounded-xl">
                <p className="text-blue-400 text-sm">✅ Design documents created. Proceed to Dev tab for code generation.</p>
              </div>
            </div>
          </div>
          <button onClick={() => setActiveTab('code')} className="w-full flex items-center justify-center gap-2 px-6 py-4 bg-gradient-to-r from-[#10b981] to-[#34d399] hover:from-[#059669] hover:to-[#10b981] text-white font-semibold rounded-xl shadow-lg shadow-[#10b981]/20 transition-all">
            Continue to Development Phase →
          </button>
        </div>
      )}
    </div>
  );
};

export default DesignDocuments;
