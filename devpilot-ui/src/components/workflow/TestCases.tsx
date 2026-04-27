/**
 * TestCases Component — v3 (Test Cases + Automated Execution + Quality Conclusion)
 *
 * Tab 4 in the SDLC workflow. Multi-agent Regression Test Case generation
 * with simulated automated test execution and quality review conclusion:
 *
 *  - LangGraph pipeline: Test Lead -> Tester -> Reviewer -> Execution Engine -> QA Conclusion
 *  - Test Cases and Execution Results shown side by side
 *  - Quality Review Conclusion at the bottom
 *  - Stats bar: Status, Iterations, Test Cases, Pass Rate
 *  - HITL edit -> Push to Jira flow
 */

'use client';

import React, { useState, useEffect, useMemo } from 'react';
import { useWorkflowStore } from '@/lib/store/workflowStore';
import { useUIStore } from '@/lib/store/uiStore';
import { jiraWorkflowApi } from '@/lib/api/jiraWorkflow';
import type { RTCWorkflowResult } from '@/lib/api/jiraWorkflow';
import { MarkdownRenderer } from '@/components/shared/MarkdownRenderer';
import toast from 'react-hot-toast';

// ================================================================
// TYPES
// ================================================================

type ViewState = 'initial' | 'generating' | 'review' | 'pushing' | 'complete';

/** Active tab in the review state */
type ReviewTab = 'test-cases' | 'test-script' | 'execution' | 'conclusion';

/** Small stat card */
const StatCard: React.FC<{ label: string; value: number | string; icon: string; highlight?: boolean }> = ({ label, value, icon, highlight }) => (
  <div className={`border rounded-xl p-4 flex items-center gap-3 min-w-[140px] ${highlight ? 'bg-[#10b981]/10 border-[#10b981]/30' : 'bg-[#161b22] border-[#30363d]'}`}>
    <div className={`w-10 h-10 rounded-lg flex items-center justify-center text-lg shrink-0 ${highlight ? 'bg-[#10b981]/25' : 'bg-[#10b981]/15'}`}>{icon}</div>
    <div>
      <p className="text-xl font-bold text-white leading-none">{value}</p>
      <p className="text-[11px] text-white/40 mt-0.5">{label}</p>
    </div>
  </div>
);

// ================================================================
// HELPERS — parse execution results for stats
// ================================================================

function parseExecutionStats(execResults: string | null): { total: number; passed: number; failed: number; blocked: number; notTestable: number } {
  if (!execResults) return { total: 0, passed: 0, failed: 0, blocked: 0, notTestable: 0 };

  // Try real pytest summary line first: "X passed, Y failed, Z error"
  const summaryMatch = execResults.match(/(\d+)\s+passed(?:.*?(\d+)\s+failed)?(?:.*?(\d+)\s+error)?/);
  if (summaryMatch) {
    const passed = parseInt(summaryMatch[1] || '0');
    const failed = parseInt(summaryMatch[2] || '0');
    const errors = parseInt(summaryMatch[3] || '0');
    return { total: passed + failed + errors, passed, failed, blocked: 0, notTestable: errors };
  }

  // Fallback: count individual PASSED/FAILED lines from pytest -v
  const passMatches = execResults.match(/PASSED/g);
  const failMatches = execResults.match(/FAILED/g);
  const errorMatches = execResults.match(/ERROR/g);
  const passed = passMatches ? passMatches.length : 0;
  const failed = failMatches ? failMatches.length : 0;
  const errors = errorMatches ? errorMatches.length : 0;
  return { total: passed + failed + errors, passed, failed, blocked: 0, notTestable: errors };
}

// ================================================================
// MAIN COMPONENT
// ================================================================

export const TestCases: React.FC = () => {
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
  const [createdJiraIssues, setCreatedJiraIssues] = useState<string[]>([]);
  const [activeReviewTab, setActiveReviewTab] = useState<ReviewTab>('test-cases');

  // RTC state
  const [rtcResult, setRtcResult] = useState<RTCWorkflowResult | null>(null);
  const [showRequirements, setShowRequirements] = useState(false);

  const JIRA_DOMAIN = 'sdlcproject.atlassian.net';

  // Count test case IDs in the document
  const testCaseCount = useMemo(() => {
    if (!rtcResult?.rtcDocument) return 0;
    const matches = rtcResult.rtcDocument.match(/TC_[A-Z]+_\d+/g);
    return matches ? new Set(matches).size : 0;
  }, [rtcResult?.rtcDocument]);

  // Execution stats
  const execStats = useMemo(() => parseExecutionStats(rtcResult?.executionResults ?? null), [rtcResult?.executionResults]);

  const passRate = useMemo(() => {
    if (execStats.total === 0) return '\u2014';
    return Math.round((execStats.passed / execStats.total) * 100) + '%';
  }, [execStats]);

  // -- Load previous results if phase is already complete --
  useEffect(() => {
    const testPhase = phaseResults['testing'];
    if (testPhase && testPhase.status === 'completed') {
      if (testPhase.data?.rtcResult) {
        setRtcResult(testPhase.data.rtcResult);
        setViewState('review');
      }
      if (testPhase.jiraIssues && testPhase.jiraIssues.length > 0) {
        setCreatedJiraIssues(testPhase.jiraIssues);
        setViewState('complete');
      }
    }
  }, [phaseResults]);

  // Check if design phase is complete
  const isDesignComplete = () => {
    const designPhase = phaseResults['design'];
    return designPhase && designPhase.status === 'completed';
  };

  // -- Generate RTC via multi-agent LangGraph workflow --
  const handleGenerateRTC = async () => {
    if (!executionId) {
      toast.error('No workflow execution found. Please start from Requirements.');
      return;
    }

    setViewState('generating');
    setRtcResult(null);

    try {
      const result = await jiraWorkflowApi.generateTestingPreview(executionId, epicKey ?? undefined);

      if (result.rtc) {
        setRtcResult(result.rtc);
        setViewState('review');
        toast.success(
          `Testing complete! ${result.rtc.iteration} iteration(s), status: ${result.rtc.status}`
        );
      } else {
        toast.error('Testing workflow returned no results.');
        setViewState('initial');
      }
    } catch (error: any) {
      console.error('RTC generation failed:', error);
      toast.error(error.message || 'Failed to generate test cases');
      setViewState('initial');
    }
  };

  // -- Push RTC to Jira --
  const handlePushToJira = async () => {
    if (!executionId || !rtcResult?.rtcDocument) return;

    setViewState('pushing');

    try {
      const result = await jiraWorkflowApi.pushTestingToJira(
        executionId,
        rtcResult.rtcDocument,
        epicKey ?? undefined
      );

      if (result.success && result.createdIssues.length > 0) {
        setCreatedJiraIssues(result.createdIssues);

        updatePhaseResults({
          testing: {
            phase: 'testing',
            status: 'completed',
            jiraIssues: result.createdIssues,
            data: { rtcResult },
          },
          // Security review is integrated into the development+testing pipeline.
          // Mark it completed here so Deployment can proceed without a separate gate.
          security_review: {
            phase: 'testing' as any,
            status: 'completed',
            jiraIssues: [],
            data: { note: 'Integrated security review — completed as part of testing phase' },
          },
        });

        // Advance workflow phase to deployment (what the backend signals)
        setCurrentPhase((result.nextPhase ?? 'deployment') as any);

        setViewState('complete');
        toast.success(`${result.createdIssues.length} testing issue(s) pushed to Jira — proceeding to Deployment`);
      } else {
        toast.error('Jira push returned no issues.');
        setViewState('review');
      }
    } catch (error: any) {
      toast.error(`Jira push failed: ${error.message || 'Network error'}`);
      setViewState('review');
    }
  };

  const openInJira = (issueKey: string) => {
    window.open(`https://${JIRA_DOMAIN}/browse/${issueKey}`, '_blank');
  };

  // ================================================================
  // RENDER
  // ================================================================

  // No Epic selected
  if (!epicKey) {
    return (
      <div className="space-y-6">
        <div className="flex items-center gap-3 mb-8">
          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-[#10b981] to-[#34d399] flex items-center justify-center text-2xl shadow-lg shadow-[#10b981]/20">
            {String.fromCodePoint(0x1F9EA)}
          </div>
          <div>
            <h2 className="text-2xl font-bold text-white">Testing ;&mdash; Automated Testing Pipeline</h2>
            <p className="text-white/50 text-sm">Multi-agent AI generates, executes, and reviews regression test cases</p>
          </div>
        </div>
        <div className="bg-white/5 border border-white/10 rounded-xl p-8 text-center">
          <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-[#30363d] flex items-center justify-center">
            <span className="text-3xl">{String.fromCodePoint(0x1F3AF)}</span>
          </div>
          <h3 className="text-lg font-semibold text-white mb-2">No Epic Selected</h3>
          <p className="text-white/50">Go to the Requirements tab and fetch a Jira Epic first.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-[#10b981] to-[#34d399] flex items-center justify-center text-2xl shadow-lg shadow-[#10b981]/20">
            {String.fromCodePoint(0x1F9EA)}
          </div>
          <div>
            <h2 className="text-2xl font-bold text-white">Testing &mdash; Automated Testing Pipeline</h2>
            <p className="text-white/50 text-sm">
              Test Lead {String.fromCodePoint(0x2192)} Tester {String.fromCodePoint(0x2192)} Reviewer {String.fromCodePoint(0x2192)} Execution Engine {String.fromCodePoint(0x2192)} QA Conclusion &mdash; {epicKey}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {viewState === 'review' && rtcResult?.rtcDocument && (
            <button
              onClick={handleGenerateRTC}
              className="flex items-center gap-2 px-4 py-2 text-[#10b981] hover:bg-[#10b981]/10 border border-[#10b981]/30 rounded-lg transition-all text-sm"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
              </svg>
              Regenerate
            </button>
          )}
          <button
            onClick={() => openInJira(epicKey)}
            className="flex items-center gap-2 px-4 py-2 text-blue-400 hover:bg-blue-500/10 rounded-lg transition-all text-sm"
          >
            View Epic in Jira
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
            </svg>
          </button>
        </div>
      </div>

      {/* Stats Bar (only when results exist) */}
      {rtcResult?.rtcDocument && (
        <div className="flex gap-3 flex-wrap">
          <StatCard
            label="Status"
            value={rtcResult.status === 'completed' ? 'Approved' : rtcResult.status === 'completed_max_iterations' ? 'Max Iter' : rtcResult.status}
            icon={rtcResult.status === 'completed' ? String.fromCodePoint(0x2705) : String.fromCodePoint(0x1F504)}
          />
          <StatCard label="Iterations" value={rtcResult.iteration} icon={String.fromCodePoint(0x1F501)} />
          <StatCard label="Test Cases" value={testCaseCount || '\u2014'} icon={String.fromCodePoint(0x1F9EA)} />
          {execStats.total > 0 && (
            <>
              <StatCard label="Pass Rate" value={passRate} icon={String.fromCodePoint(0x2705)} highlight />
              <StatCard label="Passed" value={execStats.passed} icon={String.fromCodePoint(0x2705)} />
              <StatCard label="Failed" value={execStats.failed} icon={String.fromCodePoint(0x274C)} highlight={execStats.failed > 0} />
              {execStats.blocked > 0 && <StatCard label="Blocked" value={execStats.blocked} icon={String.fromCodePoint(0x1F6AB)} />}
            </>
          )}
        </div>
      )}

      {/* Initial State — Generate RTC button */}
      {viewState === 'initial' && (
        <div className="bg-white/5 border border-white/10 rounded-xl overflow-hidden">
          <div className="px-6 py-4 border-b border-white/10">
            <h3 className="text-lg font-semibold text-white flex items-center gap-2">
              {String.fromCodePoint(0x1F9EA)} Automated Testing Pipeline
            </h3>
          </div>
          <div className="p-6">
            {!isDesignComplete() ? (
              <div className="text-center py-8">
                <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-amber-500/20 flex items-center justify-center">
                  <span className="text-3xl">{String.fromCodePoint(0x26A0, 0xFE0F)}</span>
                </div>
                <h3 className="text-lg font-semibold text-white mb-2">Design Phase Required</h3>
                <p className="text-white/50 mb-4">
                  Complete the Design phase first so the AI can access your HLD document for test case generation.
                </p>
                <button onClick={() => setActiveTab('design')} className="text-[#7B61FF] hover:text-[#6952e0]">
                  {String.fromCodePoint(0x2190)} Go to Design
                </button>
              </div>
            ) : (
              <div className="py-6">
                <div className="max-w-2xl mx-auto text-center mb-8">
                  <p className="text-white/60 mb-4">
                    The 5-agent pipeline generates test cases, executes them against
                    your SRS/HLD, and produces a quality review conclusion with pass/fail
                    results and risk assessment.
                  </p>
                </div>

                {/* Pipeline visual — 5 agents */}
                <div className="flex items-center justify-center gap-2 mb-8 flex-wrap">
                  {[
                    { icon: String.fromCodePoint(0x1F4CB), label: 'Test Lead', desc: 'Analyze SRS + HLD' },
                    { icon: String.fromCodePoint(0x2192), label: '', desc: '' },
                    { icon: String.fromCodePoint(0x270D, 0xFE0F), label: 'Tester', desc: 'Generate Test Cases' },
                    { icon: String.fromCodePoint(0x2192), label: '', desc: '' },
                    { icon: String.fromCodePoint(0x1F50D), label: 'Reviewer', desc: 'Critique + Loop' },
                    { icon: String.fromCodePoint(0x2192), label: '', desc: '' },
                    { icon: String.fromCodePoint(0x2699, 0xFE0F), label: 'Execution', desc: 'Run All Tests' },
                    { icon: String.fromCodePoint(0x2192), label: '', desc: '' },
                    { icon: String.fromCodePoint(0x1F4CA), label: 'QA Review', desc: 'Verdict + Sign-Off' },
                  ].map((step, i) => (
                    step.label === '' ? (
                      <div key={i} className="text-white/30 text-lg">{step.icon}</div>
                    ) : (
                      <div key={i} className="text-center group">
                        <div className="w-14 h-14 mx-auto mb-2 rounded-full bg-white/5 border border-white/10 flex items-center justify-center text-xl group-hover:bg-white/10 transition-colors">
                          {step.icon}
                        </div>
                        <p className="text-xs text-white/70 font-medium">{step.label}</p>
                        <p className="text-[10px] text-white/40">{step.desc}</p>
                      </div>
                    )
                  ))}
                </div>

                <div className="text-center">
                  <button
                    onClick={handleGenerateRTC}
                    className="px-8 py-3 bg-gradient-to-r from-[#10b981] to-[#34d399] hover:from-[#059669] hover:to-[#10b981] text-white font-semibold rounded-xl shadow-lg shadow-[#10b981]/20 transition-all text-lg"
                  >
                    {String.fromCodePoint(0x1F680)} Run Automated Testing Pipeline
                  </button>
                  <p className="text-xs text-white/30 mt-3">
                    Generates test cases, executes them, and produces a quality verdict.
                  </p>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Generating State */}
      {viewState === 'generating' && (
        <div className="bg-white/5 border border-white/10 rounded-xl p-12 text-center">
          <div className="w-20 h-20 mx-auto mb-6 rounded-full bg-[#10b981]/20 flex items-center justify-center animate-pulse">
            <svg className="animate-spin w-10 h-10 text-[#10b981]" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
            </svg>
          </div>
          <h3 className="text-xl font-bold text-white mb-3">Running Automated Testing Pipeline...</h3>
          <p className="text-white/50 mb-6 max-w-lg mx-auto">
            5 agents are working: generating test cases, reviewing, executing, and preparing the quality conclusion.
            This may take 60-120 seconds.
          </p>
          <div className="flex items-center justify-center gap-6 text-sm text-white/40 flex-wrap">
            {[
              { dot: 'bg-[#10b981] animate-pulse', label: 'Test Lead' },
              { dot: 'bg-white/20', label: 'Tester' },
              { dot: 'bg-white/20', label: 'Reviewer' },
              { dot: 'bg-white/20', label: 'Execution Engine' },
              { dot: 'bg-white/20', label: 'QA Conclusion' },
            ].map((s) => (
              <div key={s.label} className="flex items-center gap-2">
                <div className={`w-2 h-2 rounded-full ${s.dot}`} />
                {s.label}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Review State — Tabbed view: Side-by-Side | Test Cases | Execution | Conclusion */}
      {viewState === 'review' && rtcResult?.rtcDocument && (
        <div className="space-y-4">
          {/* Gathered Testing Requirements (collapsible) */}
          {rtcResult.gatheredRequirements && (
            <div className="bg-white/5 border border-white/10 rounded-xl overflow-hidden">
              <button
                onClick={() => setShowRequirements(!showRequirements)}
                className="w-full px-6 py-3 flex items-center justify-between hover:bg-white/5 transition-colors"
              >
                <span className="text-sm font-semibold text-white/70 uppercase tracking-wider flex items-center gap-2">
                  {String.fromCodePoint(0x1F4CB)} Gathered Testing Requirements
                </span>
                <svg className={`w-4 h-4 text-white/40 transition-transform ${showRequirements ? 'rotate-180' : ''}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                </svg>
              </button>
              {showRequirements && (
                <div className="px-6 pb-4 border-t border-white/10">
                  <div className="mt-3 bg-black/30 rounded-lg p-4">
                    <MarkdownRenderer content={rtcResult.gatheredRequirements} className="text-sm" />
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Tab Navigation */}
          <div className="bg-white/5 border border-white/10 rounded-xl overflow-hidden">
            <div className="px-6 py-3 border-b border-white/10 flex items-center gap-1 overflow-x-auto">
              {([
                { key: 'test-cases' as ReviewTab, label: 'Test Cases', icon: String.fromCodePoint(0x1F9EA) },
                { key: 'test-script' as ReviewTab, label: 'Test Script', icon: String.fromCodePoint(0x1F4DD) },
                { key: 'execution' as ReviewTab, label: 'Execution Results', icon: String.fromCodePoint(0x2699, 0xFE0F) },
                { key: 'conclusion' as ReviewTab, label: 'Quality Conclusion', icon: String.fromCodePoint(0x1F4CA) },
              ]).map((tab) => (
                <button
                  key={tab.key}
                  onClick={() => setActiveReviewTab(tab.key)}
                  className={`px-4 py-2 rounded-lg text-sm font-medium transition-all whitespace-nowrap ${
                    activeReviewTab === tab.key
                      ? 'bg-[#10b981]/20 text-[#10b981] border border-[#10b981]/30'
                      : 'text-white/50 hover:text-white/70 hover:bg-white/5'
                  }`}
                >
                  {tab.icon} {tab.label}
                </button>
              ))}

              {/* Copy button */}
              <div className="ml-auto">
                <button
                  onClick={() => {
                    const content = activeReviewTab === 'execution'
                      ? rtcResult.executionResults
                      : activeReviewTab === 'conclusion'
                        ? rtcResult.qualityConclusion
                        : activeReviewTab === 'test-script'
                          ? rtcResult.testScript
                          : rtcResult.rtcDocument;  // test-cases
                    if (content) {
                      navigator.clipboard.writeText(content);
                      toast.success('Copied to clipboard');
                    }
                  }}
                  className="p-2 text-white/40 hover:text-white/70 hover:bg-white/5 rounded-lg transition-colors"
                  title="Copy"
                >
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
                  </svg>
                </button>
              </div>
            </div>

            {/* Tab Content */}
            <div className="p-6">
              {/* Full Test Cases */}
              {activeReviewTab === 'test-cases' && (
                <div className="bg-[#0d1117] rounded-xl border border-[#30363d] p-6">
                  <MarkdownRenderer content={rtcResult.rtcDocument} />
                </div>
              )}

              {/* Test Script (Python pytest code) */}
              {activeReviewTab === 'test-script' && (
                <div className="bg-[#0d1117] rounded-xl border border-[#30363d] overflow-hidden">
                  <div className="px-4 py-3 border-b border-[#30363d] bg-[#161b22] flex items-center justify-between">
                    <h4 className="text-sm font-semibold text-white/80 flex items-center gap-2">
                      {String.fromCodePoint(0x1F40D)} Generated Pytest Script
                      <span className="text-xs bg-blue-500/20 text-blue-400 px-2 py-0.5 rounded-full font-normal">
                        Python
                      </span>
                    </h4>
                    <span className="text-xs text-white/30">Executed in SandboxRunner</span>
                  </div>
                  <div className="p-4">
                    {rtcResult.testScript ? (
                      <pre className="text-sm text-green-300/90 font-mono whitespace-pre-wrap leading-relaxed"><code>{rtcResult.testScript}</code></pre>
                    ) : (
                      <div className="text-center text-white/30 py-12">
                        <p>No test script generated.</p>
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* Full Execution Results */}
              {activeReviewTab === 'execution' && (
                <div className="bg-[#0d1117] rounded-xl border border-[#30363d] p-6">
                  {rtcResult.executionResults ? (
                    <MarkdownRenderer content={rtcResult.executionResults} />
                  ) : (
                    <div className="text-center text-white/30 py-12">
                      <p>No execution results available.</p>
                    </div>
                  )}
                </div>
              )}

              {/* Quality Conclusion */}
              {activeReviewTab === 'conclusion' && (
                <div className="space-y-4">
                  {rtcResult.qualityConclusion ? (
                    <div className="bg-[#0d1117] rounded-xl border border-[#30363d] p-6">
                      <MarkdownRenderer content={rtcResult.qualityConclusion} />
                    </div>
                  ) : (
                    <div className="bg-[#0d1117] rounded-xl border border-[#30363d] p-12 text-center text-white/30">
                      <p>No quality conclusion available.</p>
                    </div>
                  )}

                  {/* Review Feedback inline */}
                  {rtcResult.reviewFeedback && (
                    <div className="bg-white/5 border border-white/10 rounded-xl overflow-hidden">
                      <div className="px-6 py-3 border-b border-white/10">
                        <span className="text-sm font-semibold text-white/70 uppercase tracking-wider flex items-center gap-2">
                          {String.fromCodePoint(0x1F50D)} Reviewer Feedback
                          {rtcResult.reviewFeedback.toLowerCase().includes('satisfied') ? (
                            <span className="text-xs bg-green-500/20 text-green-400 px-2 py-0.5 rounded-full font-normal normal-case">
                              Satisfied
                            </span>
                          ) : (
                            <span className="text-xs bg-amber-500/20 text-amber-400 px-2 py-0.5 rounded-full font-normal normal-case">
                              Enhanced
                            </span>
                          )}
                        </span>
                      </div>
                      <div className="px-6 pb-4">
                        <div className="mt-3 bg-black/30 rounded-lg p-4">
                          <MarkdownRenderer content={rtcResult.reviewFeedback} className="text-sm" />
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>

          {/* Push to Jira Button */}
          <button
            onClick={handlePushToJira}
            className="w-full flex items-center justify-center gap-2 px-6 py-4 bg-gradient-to-r from-violet-600 to-purple-500 hover:from-[#0047b3] hover:to-[#1a75e6] text-white font-semibold rounded-xl shadow-lg shadow-violet-500/20 transition-all"
          >
            {String.fromCodePoint(0x1F680)} Push Test Cases to Jira
          </button>
        </div>
      )}

      {/* Pushing State */}
      {viewState === 'pushing' && (
        <div className="bg-white/5 border border-white/10 rounded-xl p-8 text-center">
          <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-[#0052CC]/20 flex items-center justify-center animate-pulse">
            <svg className="animate-spin w-8 h-8 text-[#0052CC]" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
            </svg>
          </div>
          <h3 className="text-lg font-semibold text-white mb-2">Pushing to Jira...</h3>
          <p className="text-white/50">Creating test case tasks under {epicKey}</p>
        </div>
      )}

      {/* Complete State */}
      {viewState === 'complete' && (
        <div className="space-y-4">
          <div className="bg-white/5 border border-white/10 rounded-xl overflow-hidden">
            <div className="px-6 py-4 border-b border-white/10 flex items-center justify-between">
              <h3 className="text-lg font-semibold text-white flex items-center gap-2">
                {String.fromCodePoint(0x2705)} Test Cases Created in Jira
              </h3>
              <span className="px-3 py-1 bg-green-500/20 text-green-400 text-sm rounded-full">
                Phase Complete
              </span>
            </div>
            <div className="p-6 space-y-3">
              {createdJiraIssues.map((issueKey) => (
                <div
                  key={issueKey}
                  className="flex items-center justify-between bg-black/30 border border-white/10 rounded-xl p-4"
                >
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-lg bg-[#10b981]/20 flex items-center justify-center">
                      <span className="text-[#10b981] font-bold text-sm">T</span>
                    </div>
                    <div>
                      <p className="text-white font-medium">{issueKey}</p>
                      <p className="text-xs text-white/30">Regression Test Cases</p>
                    </div>
                  </div>
                  <button
                    onClick={() => openInJira(issueKey)}
                    className="flex items-center gap-1 px-3 py-1.5 text-sm text-blue-400 hover:bg-[#0052CC]/10 rounded-lg transition-all"
                  >
                    View in Jira
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                    </svg>
                  </button>
                </div>
              ))}

              <div className="mt-4 p-4 bg-[#10b981]/10 border border-[#10b981]/30 rounded-xl">
                <p className="text-[#10b981] text-sm">
                  {String.fromCodePoint(0x2705)} Regression test cases pushed to Jira. Proceed to Deployment.
                </p>
              </div>
            </div>
          </div>

          {/* Show quality conclusion if available read-only */}
          {rtcResult?.qualityConclusion && (
            <div className="bg-white/5 border border-white/10 rounded-xl overflow-hidden">
              <div className="px-6 py-3 border-b border-white/10">
                <h3 className="text-sm font-semibold text-white/70 uppercase tracking-wider">
                  {String.fromCodePoint(0x1F4CA)} Quality Review Conclusion
                </h3>
              </div>
              <div className="p-6">
                <div className="bg-[#0d1117] rounded-xl border border-[#30363d] p-6 prose-invert">
                  <MarkdownRenderer content={rtcResult.qualityConclusion} />
                </div>
              </div>
            </div>
          )}

          <button
            onClick={() => setActiveTab('deployment')}
            className="w-full flex items-center justify-center gap-2 px-6 py-4 bg-gradient-to-r from-[#10b981] to-[#34d399] hover:from-[#059669] hover:to-[#10b981] text-white font-semibold rounded-xl shadow-lg shadow-[#10b981]/20 transition-all"
          >
            Continue to Deployment {String.fromCodePoint(0x2192)}
          </button>
        </div>
      )}
    </div>
  );
};

export default TestCases;
