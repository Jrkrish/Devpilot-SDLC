/**
 * CodeGeneration Component — v2 (Multi-Agent Workflow + HITL Review)
 *
 * Tab 4: Generate code from design documents using multi-agent LangGraph workflow
 *
 * LangGraph pipeline: Dev Consultant → Senior Developer → Code Reviewer → Debug loop
 *
 * Features:
 * - Multi-agent code document view (MarkdownRenderer with inline Mermaid)
 * - Gathered requirements & review feedback (collapsible)
 * - Stats bar: Status, Iterations, Files, Sections
 * - Legacy file tabs for per-file code view
 * - HTML projects: live iframe preview
 * - Non-HTML projects: "▶ Run Code" → sandbox execution console
 * - Inline editing with save/cancel
 * - Push to Jira flow
 */

'use client';

import React, { useState, useEffect, useRef, useCallback, useMemo } from 'react';
import { useWorkflowStore } from '@/lib/store/workflowStore';
import { useUIStore } from '@/lib/store/uiStore';
import { jiraWorkflowApi, codeExecutionApi } from '@/lib/api/jiraWorkflow';
import type { RunCodePreviewResponse, CodingWorkflowResult } from '@/lib/api/jiraWorkflow';
import { MarkdownRenderer } from '@/components/shared/MarkdownRenderer';
import toast from 'react-hot-toast';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

// ════════════════════════════════════════════════════════
// TYPES
// ════════════════════════════════════════════════════════

interface CodeFile {
  id: string;
  filename: string;
  language: string;
  description: string;
  code: string;
}

interface JiraIssue {
  key: string;
  summary: string;
}

type ViewState = 'initial' | 'generating' | 'review' | 'pushing' | 'complete' | 'loading';
type ActivePanel = 'document' | 'code' | 'preview' | 'output';

// ════════════════════════════════════════════════════════
// STAT CARD
// ════════════════════════════════════════════════════════

const StatCard: React.FC<{ label: string; value: number | string; icon: string }> = ({ label, value, icon }) => (
  <div className="bg-[#161b22] border border-[#30363d] rounded-xl p-4 flex items-center gap-3 min-w-[140px]">
    <div className="w-10 h-10 rounded-lg bg-[#7B61FF]/15 flex items-center justify-center text-lg shrink-0">{icon}</div>
    <div>
      <p className="text-xl font-bold text-white leading-none">{value}</p>
      <p className="text-[11px] text-white/40 mt-0.5">{label}</p>
    </div>
  </div>
);

// ════════════════════════════════════════════════════════
// LANGUAGE CONFIG
// ════════════════════════════════════════════════════════

const LANG_COLORS: Record<string, string> = {
  html: 'bg-orange-500/20 text-orange-400',
  css: 'bg-blue-500/20 text-blue-400',
  javascript: 'bg-yellow-500/20 text-yellow-400',
  js: 'bg-yellow-500/20 text-yellow-400',
  python: 'bg-green-500/20 text-green-400',
  typescript: 'bg-blue-600/20 text-blue-300',
  java: 'bg-red-500/20 text-red-400',
  go: 'bg-cyan-500/20 text-cyan-400',
  rust: 'bg-orange-600/20 text-orange-300',
  c: 'bg-gray-500/20 text-gray-300',
  cpp: 'bg-pink-500/20 text-pink-400',
  shell: 'bg-green-600/20 text-green-300',
  json: 'bg-gray-500/20 text-gray-400',
  text: 'bg-gray-500/20 text-gray-400',
  xml: 'bg-purple-500/20 text-purple-400',
};

const LANG_ICONS: Record<string, string> = {
  html: '🌐', css: '🎨', javascript: '⚡', js: '⚡',
  python: '🐍', typescript: '💎', java: '☕', go: '🔵',
  rust: '🦀', c: '⚙️', cpp: '⚙️', shell: '🖥️',
  json: '📋', text: '📄', xml: '📑',
};

export const CodeGeneration: React.FC = () => {
  const {
    epicKey,
    executionId,
    phaseResults,
    setCurrentPhase,
    updatePhaseResults
  } = useWorkflowStore();

  const { setActiveTab } = useUIStore();

  // Core state
  const [viewState, setViewState] = useState<ViewState>('initial');
  const [generatedCode, setGeneratedCode] = useState<CodeFile[]>([]);
  const [detectedLanguage, setDetectedLanguage] = useState<string>('');
  const [createdJiraIssues, setCreatedJiraIssues] = useState<JiraIssue[]>([]);

  // Coding workflow state (multi-agent)
  const [codingResult, setCodingResult] = useState<CodingWorkflowResult | null>(null);
  const [showRequirements, setShowRequirements] = useState(false);
  const [showReviewFeedback, setShowReviewFeedback] = useState(false);

  // Editor state
  const [activeFileIndex, setActiveFileIndex] = useState(0);
  const [isEditing, setIsEditing] = useState(false);
  const [editContent, setEditContent] = useState('');

  // Preview / output state
  const [activePanel, setActivePanel] = useState<ActivePanel>('document');
  const [previewHtml, setPreviewHtml] = useState('');
  const [isWebProject, setIsWebProject] = useState(false);
  const [isRunning, setIsRunning] = useState(false);
  const [executionOutput, setExecutionOutput] = useState<RunCodePreviewResponse | null>(null);

  const iframeRef = useRef<HTMLIFrameElement>(null);
  const JIRA_DOMAIN = 'sdlcproject.atlassian.net';

  // ─── Derived stats from coding workflow document ───
  const codeWordCount = useMemo(() => {
    if (!codingResult?.codeDocument) return 0;
    return codingResult.codeDocument.split(/\s+/).filter(Boolean).length;
  }, [codingResult?.codeDocument]);

  const codeSectionCount = useMemo(() => {
    if (!codingResult?.codeDocument) return 0;
    const headings = codingResult.codeDocument.match(/^#{1,3}\s+/gm);
    return headings ? headings.length : 0;
  }, [codingResult?.codeDocument]);

  const codeBlockCount = useMemo(() => {
    if (!codingResult?.codeDocument) return 0;
    const matches = codingResult.codeDocument.match(/```\w+/g);
    return matches ? matches.length : 0;
  }, [codingResult?.codeDocument]);

  const diagramCount = useMemo(() => {
    if (!codingResult?.codeDocument) return 0;
    const matches = codingResult.codeDocument.match(/```mermaid/g);
    return matches ? matches.length : 0;
  }, [codingResult?.codeDocument]);

  // ─── Derived: determine if project is web-based ───
  const checkIsWeb = useCallback((files: CodeFile[]) => {
    return files.some(f => f.language === 'html' || f.filename.endsWith('.html'));
  }, []);

  // ─── Strip ES module import/export so code works in inline <script> ───
  const stripModuleSyntax = useCallback((code: string): string => {
    let c = code;
    // Remove import lines
    c = c.replace(/^\s*import\s+.*?[;\n]/gm, '');
    // `export default function/class` → keep without `export default`
    c = c.replace(/^(\s*)export\s+default\s+(function|class)\b/gm, '$1$2');
    // `export default <expr>` → `var _default = <expr>`
    c = c.replace(/^(\s*)export\s+default\s+/gm, '$1var _default = ');
    // `export { ... }` → removed
    c = c.replace(/^\s*export\s*\{[^}]*\}\s*;?/gm, '');
    // `export function/class/const/let/var` → remove `export` keyword
    c = c.replace(/^(\s*)export\s+(function|class|const|let|var|async)\b/gm, '$1$2');
    return c;
  }, []);

  // ─── Build HTML preview for web projects ───
  const buildPreviewHtml = useCallback(() => {
    const htmlFile = generatedCode.find(f => f.language === 'html' || f.filename.endsWith('.html'));
    if (!htmlFile) return '';
    let html = htmlFile.code;

    // Remove existing <link rel="stylesheet" href="..."> and <script src="..."> tags
    // so we can inline all assets cleanly without duplication
    html = html.replace(/<link\s+[^>]*rel=["']stylesheet["'][^>]*\/?>/gi, '');
    html = html.replace(/<script\s+[^>]*src=["'][^"'>]+["'][^>]*>\s*<\/script>/gi, '');

    const cssFiles = generatedCode.filter(f => f.language === 'css' || f.filename.endsWith('.css'));
    const cssBlock = cssFiles.map(css => css.code.trim() ? `<style>\n${css.code}</style>` : '').join('\n');

    const jsFiles = generatedCode.filter(f =>
      f.language === 'javascript' || f.language === 'js' || f.filename.endsWith('.js')
    );
    // Strip import/export so modules work as inline scripts
    // Wrap each file in DOMContentLoaded to prevent null element errors
    const jsBlock = jsFiles.map(js => {
      if (!js.code.trim()) return '';
      const code = /(?:^|\n)\s*(?:import\s+[\w{*]|import\s+['"]|export\s+(?:default\s+)?(?:function|class|const|let|var|async|{))/.test(js.code)
        ? stripModuleSyntax(js.code)
        : js.code;
      // Wrap in DOMContentLoaded + try/catch so DOM elements exist before access
      return `<script>\n(function(){\nfunction __run__(){\ntry{\n${code}\n}catch(e){console.warn('[DevPilot preview]',e);}\n}\nif(document.readyState==='loading'){document.addEventListener('DOMContentLoaded',__run__);}else{__run__();}\n})();\n</script>`;
    }).join('\n');

    // --- Null-safety shim for getElementById / querySelector ---
    // AI-generated code often references IDs that don't exactly match the HTML.
    // Instead of crashing, return a stub element so .textContent= , .innerHTML=, etc. are no-ops.
    const nullSafetyShim = `<script data-devpilot-null-safety>
(function(){
  var _gEBI = document.getElementById.bind(document);
  document.getElementById = function(id) {
    var el = _gEBI(id);
    if (!el) { console.warn('[DevPilot] getElementById("'+id+'") returned null — creating stub'); el = document.createElement('div'); el.id = id; el.style.display='none'; document.body.appendChild(el); }
    return el;
  };
  var _qS = document.querySelector.bind(document);
  document.querySelector = function(sel) {
    var el = _qS(sel);
    if (!el) { console.warn('[DevPilot] querySelector("'+sel+'") returned null — creating stub'); el = document.createElement('div'); el.style.display='none'; document.body.appendChild(el); }
    return el;
  };
})();
</script>`;

    // --- DOMContentLoaded / onload replay patch ---
    // Inlined scripts may register listeners after these events already fired
    const replayPatch = `<script data-devpilot-event-replay>
(function(){
  var _origDocAdd = document.addEventListener.bind(document);
  document.addEventListener = function(type, fn, opts) {
    if (type === 'DOMContentLoaded' && document.readyState !== 'loading') {
      setTimeout(fn, 0);
    }
    return _origDocAdd(type, fn, opts);
  };
  var _origWinAdd = window.addEventListener.bind(window);
  window.addEventListener = function(type, fn, opts) {
    if (type === 'load' && document.readyState === 'complete') {
      setTimeout(fn, 0);
    }
    return _origWinAdd(type, fn, opts);
  };
})();
</script>`;

    // --- Default visible body styling if none present ---
    const hasBodyBg = /body\s*\{[^}]*background/i.test(html) ||
                      cssFiles.some(f => /body\s*\{[^}]*background/i.test(f.code));
    const defaultStyle = hasBodyBg ? '' : '<style data-devpilot-default-style>body{background:#fff;color:#111;}</style>';

    // Inject replay patch + null-safety shim + default style into <head> or before <body>
    const headInjection = replayPatch + '\n' + nullSafetyShim + '\n' + defaultStyle;
    if (html.includes('<head>') || html.includes('<HEAD>')) {
      html = html.replace(/<head[^>]*>/i, `$&\n${headInjection}`);
    } else if (/<body[^>]*>/i.test(html)) {
      html = html.replace(/(<body[^>]*>)/i, `${headInjection}\n$1`);
    } else {
      html = headInjection + '\n' + html;
    }

    // Inject CSS before </head> or at the start of <body>
    if (cssBlock) {
      if (html.includes('</head>')) {
        html = html.replace('</head>', `${cssBlock}\n</head>`);
      } else if (/<body[^>]*>/i.test(html)) {
        html = html.replace(/(<body[^>]*>)/i, `$1\n${cssBlock}`);
      } else {
        html = cssBlock + '\n' + html;
      }
    }

    // Inject JS before </body> or at the end
    if (jsBlock) {
      if (html.includes('</body>')) {
        html = html.replace('</body>', `${jsBlock}\n</body>`);
      } else {
        html += '\n' + jsBlock;
      }
    }

    return html;
  }, [generatedCode, stripModuleSyntax]);

  // ─── Update preview when code changes ───
  useEffect(() => {
    const web = checkIsWeb(generatedCode);
    setIsWebProject(web);
    if (web) {
      setPreviewHtml(buildPreviewHtml());
    }
  }, [generatedCode, buildPreviewHtml, checkIsWeb]);

  // ─── Ref for iframe (used by open-in-new-window) ───
  // Rendering is handled by srcDoc + key prop on the iframe element.

  // ─── Check for completed phase ───
  useEffect(() => {
    const devPhase = phaseResults['development'];
    if (devPhase && devPhase.status === 'completed') {
      setViewState('complete');
      if (devPhase.jiraIssues?.length > 0) {
        setCreatedJiraIssues(devPhase.jiraIssues.map((key: string) => ({ key, summary: 'Code Implementation' })));
      }
    }
  }, [phaseResults]);

  const isDesignComplete = () => {
    const dp = phaseResults['design'];
    return dp && dp.status === 'completed';
  };

  // ════════════════════════════════════════════════════════
  // ACTIONS
  // ════════════════════════════════════════════════════════

  const handleGenerateCode = async () => {
    if (!executionId) { toast.error('No workflow execution found. Please start from Requirements.'); return; }
    if (!isDesignComplete()) { toast.error('Please complete the Design phase first.'); return; }
    setViewState('generating');
    setExecutionOutput(null);
    try {
      const response = await jiraWorkflowApi.generateCodePreview(executionId, epicKey ?? undefined);

      // Capture coding workflow result if available
      if (response.coding) {
        setCodingResult(response.coding);
      }

      if (response.files?.length > 0) {
        setGeneratedCode(response.files);
        setDetectedLanguage(response.detectedLanguage || '');
        setViewState('review');
        // If coding workflow produced a document, show it first; otherwise auto-detect
        if (response.coding?.codeDocument) {
          setActivePanel('document');
        } else if (response.files.some((f: CodeFile) => f.language === 'html' || f.filename.endsWith('.html'))) {
          setActivePanel('preview');
        } else {
          setActivePanel('code');
        }
        const agentNote = response.coding?.codeDocument ? ' (Multi-Agent Review)' : '';
        toast.success(`Generated ${response.files.length} ${response.detectedLanguage || ''} files${agentNote}`);
      } else {
        toast.error('No code files were generated');
        setViewState('initial');
      }
    } catch (error: any) {
      console.error('Code generation failed:', error);
      toast.error(error.message || 'Failed to generate code');
      setViewState('initial');
    }
  };

  // ─── Build a terminal-style HTML preview for console output ───
  const buildConsolePreviewHtml = useCallback((result: RunCodePreviewResponse) => {
    const isDocker = result.execution_type === 'docker' || result.run_command?.startsWith('docker run');
    const isCloud = result.execution_type === 'cloud' || result.run_command?.startsWith('piston');
    const isLocal = result.execution_type === 'local' || result.stdout?.includes('Executed locally');
    const statusColor = result.execution_status === 'success' ? '#22c55e' : '#ef4444';
    const statusIcon = result.execution_status === 'success' ? '✓' : '✗';
    const badgeText = isDocker ? '🐳 Docker' : isCloud ? '☁️ Cloud Sandbox' : isLocal ? '🖥️ Local' : '⚡ Sandbox';
    const badgeBg = isDocker ? '#0db7ed' : isCloud ? '#3b82f6' : '#8b5cf6';

    // Extract the actual program output (skip cloud/local tags)
    let programOutput = result.stdout || '';
    const separatorIdx = programOutput.indexOf('──────');
    if (separatorIdx !== -1) {
      programOutput = programOutput.substring(programOutput.indexOf('\n', separatorIdx) + 1);
    }

    const escHtml = (s: string) => s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');

    return `<!DOCTYPE html>
<html><head><style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body { background: #0d1117; color: #c9d1d9; font-family: 'Cascadia Code', 'Fira Code', 'JetBrains Mono', monospace; padding: 0; min-height: 100vh; }
  .header { background: #161b22; border-bottom: 1px solid #30363d; padding: 12px 20px; display: flex; align-items: center; gap: 12px; }
  .badge { display: inline-flex; align-items: center; gap: 6px; padding: 4px 12px; border-radius: 20px; font-size: 12px; font-weight: 600; color: white; background: ${badgeBg}; }
  .lang { padding: 4px 10px; border-radius: 8px; font-size: 12px; font-weight: 500; background: #21262d; color: #8b949e; }
  .status { margin-left: auto; display: flex; align-items: center; gap: 6px; padding: 4px 12px; border-radius: 8px; font-size: 12px; font-weight: 600; color: ${statusColor}; background: ${statusColor}15; }
  .cmd { background: #161b22; border-bottom: 1px solid #30363d; padding: 8px 20px; font-size: 12px; color: #8b949e; }
  .cmd span { color: #58a6ff; }
  .output { padding: 20px; font-size: 14px; line-height: 1.7; white-space: pre-wrap; word-break: break-word; }
  .output.success { color: #c9d1d9; }
  .output.error { color: #f85149; }
  .empty { color: #484f58; font-style: italic; padding: 40px 20px; text-align: center; }
  .version { font-size: 11px; color: #484f58; }
</style></head><body>
  <div class="header">
    <div class="badge">${badgeText}</div>
    <div class="lang">${escHtml(result.language?.toUpperCase() || 'CODE')}</div>
    ${result.run_command ? `<div class="version">${escHtml(result.run_command)}</div>` : ''}
    <div class="status">${statusIcon} ${result.execution_status === 'success' ? 'Success' : 'Failed'}</div>
  </div>
  ${result.run_command ? `<div class="cmd">$ <span>${escHtml(result.run_command)}</span></div>` : ''}
  ${programOutput.trim() ? `<div class="output success">${escHtml(programOutput)}</div>` : ''}
  ${result.stderr ? `<div class="output error">${escHtml(result.stderr)}</div>` : ''}
  ${!programOutput.trim() && !result.stderr ? `<div class="empty">Program produced no output</div>` : ''}
</body></html>`;
  }, []);

  // ─── Run code in cloud sandbox + show preview ───
  const handleRunCode = async () => {
    if (generatedCode.length === 0) return;
    setIsRunning(true);
    setActivePanel('output');
    setExecutionOutput(null);
    try {
      const result = await codeExecutionApi.runCodePreview(
        generatedCode.map(f => ({ filename: f.filename, code: f.code, language: f.language || 'python' })),
        detectedLanguage || undefined,
      );
      setExecutionOutput(result);

      if (result.preview_type === 'html' && result.preview_content) {
        // Web project: render inline HTML preview directly
        setPreviewHtml(result.preview_content);
        setIsWebProject(true);
        setActivePanel('preview');
        toast.success('Preview ready');
      } else {
        // Console output: build terminal-style preview and show it
        const terminalHtml = buildConsolePreviewHtml(result);
        setPreviewHtml(terminalHtml);
        setIsWebProject(true); // enable preview tab
        setActivePanel('preview');
        if (result.execution_status === 'success') {
          toast.success('Code executed successfully');
        } else {
          toast.error('Code execution encountered errors');
        }
      }
    } catch (error: any) {
      const failResult: RunCodePreviewResponse = {
        language: detectedLanguage || 'unknown',
        execution_status: 'failure',
        execution_type: '',
        stdout: '',
        stderr: error.message || 'Execution request failed',
        run_command: '',
        preview_type: 'text',
        preview_content: '',
      };
      setExecutionOutput(failResult);
      const terminalHtml = buildConsolePreviewHtml(failResult);
      setPreviewHtml(terminalHtml);
      setIsWebProject(true);
      setActivePanel('preview');
      toast.error(error.message || 'Failed to run code');
    } finally {
      setIsRunning(false);
    }
  };

  const handlePushToJira = async () => {
    if (!executionId || generatedCode.length === 0) return;
    setViewState('pushing');
    try {
      const response = await jiraWorkflowApi.pushCodeToJira(executionId, generatedCode, epicKey ?? undefined);
      if (response.success) {
        setCreatedJiraIssues(response.createdIssues.map((key: string) => ({ key, summary: 'Code Implementation' })));
        updatePhaseResults({ development: { phase: 'development', status: 'completed', jiraIssues: response.createdIssues } });
        setCurrentPhase('testing');
        setViewState('complete');
        toast.success(response.message);
      } else {
        toast.error('Failed to push code to Jira');
        setViewState('review');
      }
    } catch (error: any) {
      toast.error(error.message || 'Failed to push code to Jira');
      setViewState('review');
    }
  };

  const handleStartEdit = () => {
    if (generatedCode[activeFileIndex]) { setEditContent(generatedCode[activeFileIndex].code); setIsEditing(true); }
  };
  const handleSaveEdit = () => {
    const updated = [...generatedCode];
    updated[activeFileIndex] = { ...updated[activeFileIndex], code: editContent };
    setGeneratedCode(updated);
    setIsEditing(false);
    setExecutionOutput(null); // invalidate cached output
    toast.success('Changes saved');
  };
  const handleCancelEdit = () => { setIsEditing(false); setEditContent(''); };

  const openInJira = (issueKey: string) => window.open(`https://${JIRA_DOMAIN}/browse/${issueKey}`, '_blank');
  const handleProceedToTesting = () => setActiveTab('tests');

  const openPreviewInNewWindow = () => {
    const w = window.open('', '_blank');
    if (w) { w.document.open(); w.document.write(previewHtml); w.document.close(); }
  };

  // No Epic selected
  if (!epicKey) {
    return (
      <div className="space-y-6">
        <div className="flex items-center gap-3 mb-8">
          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-[#7B61FF] to-[#a78bfa] flex items-center justify-center text-2xl shadow-lg shadow-[#7B61FF]/20">
            💻
          </div>
          <div>
            <h2 className="text-2xl font-bold text-white">Code Generation</h2>
            <p className="text-white/50 text-sm">AI generates code with HITL review</p>
          </div>
        </div>
        
        <div className="bg-white/5 border border-white/10 rounded-xl p-8 text-center">
          <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-[#30363d] flex items-center justify-center">
            <span className="text-3xl">🎯</span>
          </div>
          <h3 className="text-lg font-semibold text-white mb-2">No Epic Selected</h3>
          <p className="text-white/50">
            Please go to the Requirements tab and fetch a Jira Epic first.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex items-center justify-between mb-8">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-[#7B61FF] to-[#a78bfa] flex items-center justify-center text-2xl shadow-lg shadow-[#7B61FF]/20">
            💻
          </div>
          <div>
            <h2 className="text-2xl font-bold text-white">Code Generation</h2>
            <p className="text-white/50 text-sm">AI generates code from Design: {epicKey}</p>
          </div>
        </div>
        
        <button
          onClick={() => openInJira(epicKey)}
          className="flex items-center gap-2 px-4 py-2 text-blue-400 hover:text-[#0052CC] hover:bg-[#0052CC]/10 rounded-lg transition-all"
        >
          View Epic in Jira
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
          </svg>
        </button>
      </div>

      {/* Initial State - Generate Code Button */}
      {viewState === 'initial' && (
        <div className="bg-white/5 border border-white/10 rounded-xl overflow-hidden">
          <div className="px-6 py-4 border-b border-white/10">
            <h3 className="text-lg font-semibold text-white flex items-center gap-2">
              <span className="text-lg">🤖</span>
              AI Code Generation
            </h3>
          </div>
          <div className="p-6">
            {!isDesignComplete() ? (
              <div className="text-center py-8">
                <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-yellow-500/20 flex items-center justify-center">
                  <span className="text-3xl">⚠️</span>
                </div>
                <h3 className="text-lg font-semibold text-white mb-2">Design Phase Required</h3>
                <p className="text-white/50 mb-4">
                  Please complete the Design phase before generating code.
                </p>
                <button
                  onClick={() => setActiveTab('design')}
                  className="px-6 py-2 bg-[#30363d] hover:bg-[#3d444d] text-white rounded-lg transition-colors"
                >
                  Go to Design Phase
                </button>
              </div>
            ) : (
              <>
                <p className="text-white/50 mb-4">
                  The AI agent will analyze the design documents and generate implementation code.
                  You&apos;ll be able to <strong className="text-white">review, edit, run, and preview</strong> the code before pushing to Jira.
                </p>
                
                <button
                  onClick={handleGenerateCode}
                  className="w-full flex items-center justify-center gap-2 px-6 py-4 bg-gradient-to-r from-[#7B61FF] to-[#a78bfa] hover:from-[#6952e0] hover:to-[#9775fa] text-white font-semibold rounded-xl shadow-lg shadow-[#7B61FF]/20 transition-all"
                >
                  <span className="text-xl">🚀</span>
                  Generate Code from Design
                </button>
              </>
            )}
          </div>
        </div>
      )}

      {/* Generating State */}
      {viewState === 'generating' && (
        <div className="bg-white/5 border border-white/10 rounded-xl p-8 text-center">
          <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-[#7B61FF]/20 flex items-center justify-center animate-pulse">
            <svg className="animate-spin w-8 h-8 text-[#7B61FF]" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
            </svg>
          </div>
          <h3 className="text-lg font-semibold text-white mb-2">Generating Code...</h3>
          <p className="text-white/50">Multi-agent workflow: Requirements → Code Generation → Review → Debug Loop</p>
          <div className="mt-4 flex items-center justify-center gap-3 text-xs text-white/30">
            <span className="px-2 py-1 bg-[#7B61FF]/10 rounded">🔍 Dev Consultant</span>
            <span>→</span>
            <span className="px-2 py-1 bg-[#7B61FF]/10 rounded">💻 Senior Developer</span>
            <span>→</span>
            <span className="px-2 py-1 bg-[#7B61FF]/10 rounded">📋 Code Reviewer</span>
          </div>
        </div>
      )}

      {/* Review State - Code Editor + Live Preview */}
      {viewState === 'review' && generatedCode.length > 0 && (
        <div className="space-y-4">
          {/* Code/Preview Toggle Tabs */}
          <div className="bg-white/5 border border-white/10 rounded-xl overflow-hidden">
            <div className="px-6 py-4 border-b border-white/10 flex items-center justify-between flex-wrap gap-2">
              <h3 className="text-lg font-semibold text-white flex items-center gap-2">
                <span className="text-lg">📝</span>
                Review Generated Code ({generatedCode.length} files)
              </h3>
              <div className="flex items-center gap-2 flex-wrap">
                {/* Detected language badge */}
                {detectedLanguage && (
                  <span className={`px-3 py-1 text-sm rounded-full font-medium ${LANG_COLORS[detectedLanguage] || 'bg-gray-500/20 text-gray-400'}`}>
                    {LANG_ICONS[detectedLanguage] || '📄'} {detectedLanguage.toUpperCase()}
                  </span>
                )}
                {/* Panel tabs */}
                <div className="flex bg-black/30 rounded-lg p-1">
                  {codingResult?.codeDocument && (
                    <button
                      onClick={() => setActivePanel('document')}
                      className={`px-3 py-1.5 text-sm font-medium rounded-md transition-all ${
                        activePanel === 'document' ? 'bg-[#7B61FF] text-white shadow' : 'text-white/50 hover:text-white'
                      }`}
                    >
                      📄 Document
                    </button>
                  )}
                  <button
                    onClick={() => setActivePanel('code')}
                    className={`px-3 py-1.5 text-sm font-medium rounded-md transition-all ${
                      activePanel === 'code' ? 'bg-[#7B61FF] text-white shadow' : 'text-white/50 hover:text-white'
                    }`}
                  >
                    💻 Code
                  </button>
                  {(isWebProject || executionOutput) && (
                    <button
                      onClick={() => setActivePanel('preview')}
                      className={`px-3 py-1.5 text-sm font-medium rounded-md transition-all ${
                        activePanel === 'preview' ? 'bg-[#7B61FF] text-white shadow' : 'text-white/50 hover:text-white'
                      }`}
                    >
                      👁️ Preview
                    </button>
                  )}
                  <button
                    onClick={() => setActivePanel('output')}
                    className={`px-3 py-1.5 text-sm font-medium rounded-md transition-all ${
                      activePanel === 'output' ? 'bg-[#7B61FF] text-white shadow' : 'text-white/50 hover:text-white'
                    }`}
                  >
                    📟 Output
                  </button>
                </div>
                {/* Run button — always visible for any language */}
                <button
                  onClick={handleRunCode}
                  disabled={isRunning}
                  className="flex items-center gap-1.5 px-4 py-1.5 text-sm font-semibold rounded-lg transition-all bg-green-600 hover:bg-green-500 text-white disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {isRunning ? (
                    <svg className="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" /><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" /></svg>
                  ) : (
                    <span>▶</span>
                  )}
                  {isRunning ? 'Running...' : 'Run Code'}
                </button>
                <span className="px-3 py-1 bg-yellow-500/20 text-yellow-400 text-sm rounded-full">
                  HITL Review
                </span>
              </div>
            </div>

            {/* DOCUMENT VIEW — Multi-Agent Coding Workflow Result */}
            {activePanel === 'document' && codingResult?.codeDocument && (
              <div className="p-4 space-y-4">
                {/* Stats Bar */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  <StatCard label="Words" value={codeWordCount} icon="📝" />
                  <StatCard label="Sections" value={codeSectionCount} icon="📑" />
                  <StatCard label="Code Blocks" value={codeBlockCount} icon="💻" />
                  <StatCard label="Diagrams" value={diagramCount} icon="📊" />
                </div>

                {/* Workflow metadata */}
                <div className="flex items-center gap-3 flex-wrap">
                  <span className="px-3 py-1 text-xs rounded-full bg-[#7B61FF]/20 text-[#7B61FF] font-medium">
                    Iteration {codingResult.iteration || 1}
                  </span>
                  <span className={`px-3 py-1 text-xs rounded-full font-medium ${
                    codingResult.status === 'completed' || codingResult.status === 'satisfied'
                      ? 'bg-green-500/20 text-green-400'
                      : 'bg-yellow-500/20 text-yellow-400'
                  }`}>
                    {codingResult.status === 'completed' || codingResult.status === 'satisfied' ? '✓ Review Passed' : codingResult.status}
                  </span>
                </div>

                {/* Collapsible: Gathered Requirements */}
                {codingResult.gatheredRequirements && (
                  <div className="bg-black/20 border border-white/10 rounded-xl overflow-hidden">
                    <button
                      onClick={() => setShowRequirements(!showRequirements)}
                      className="w-full flex items-center justify-between px-4 py-3 hover:bg-white/5 transition-colors"
                    >
                      <span className="text-sm font-medium text-white flex items-center gap-2">
                        <span>🔍</span> Gathered Requirements (Dev Consultant Analysis)
                      </span>
                      <span className={`text-white/40 transition-transform ${showRequirements ? 'rotate-180' : ''}`}>▼</span>
                    </button>
                    {showRequirements && (
                      <div className="px-4 pb-4 border-t border-white/5">
                        <div className="mt-3 bg-[#0d1117] rounded-lg p-4 max-h-[300px] overflow-auto">
                          <MarkdownRenderer content={codingResult.gatheredRequirements} className="prose-sm" />
                        </div>
                      </div>
                    )}
                  </div>
                )}

                {/* Collapsible: Review Feedback */}
                {codingResult.reviewFeedback && (
                  <div className="bg-black/20 border border-white/10 rounded-xl overflow-hidden">
                    <button
                      onClick={() => setShowReviewFeedback(!showReviewFeedback)}
                      className="w-full flex items-center justify-between px-4 py-3 hover:bg-white/5 transition-colors"
                    >
                      <span className="text-sm font-medium text-white flex items-center gap-2">
                        <span>📋</span> Code Review Feedback
                      </span>
                      <span className={`text-white/40 transition-transform ${showReviewFeedback ? 'rotate-180' : ''}`}>▼</span>
                    </button>
                    {showReviewFeedback && (
                      <div className="px-4 pb-4 border-t border-white/5">
                        <div className="mt-3 bg-[#0d1117] rounded-lg p-4 max-h-[300px] overflow-auto">
                          <MarkdownRenderer content={codingResult.reviewFeedback} className="prose-sm" />
                        </div>
                      </div>
                    )}
                  </div>
                )}

                {/* Main Code Document */}
                <div className="bg-[#0d1117] rounded-xl border border-white/10 p-6 max-h-[600px] overflow-auto">
                  <MarkdownRenderer content={codingResult.codeDocument} />
                </div>
              </div>
            )}

            {/* CODE VIEW */}
            {activePanel === 'code' && (
              <>
                {/* File tabs */}
                <div className="flex border-b border-white/10 overflow-x-auto">
                  {generatedCode.map((file, index) => (
                    <button
                      key={file.id}
                      onClick={() => { setActiveFileIndex(index); setIsEditing(false); }}
                      className={`group flex items-center gap-2 px-4 py-3 text-sm font-medium whitespace-nowrap transition-all border-b-2 ${
                        activeFileIndex === index
                          ? 'bg-black/30 text-white border-[#7B61FF]'
                          : 'text-white/50 hover:text-white hover:bg-white/5 border-transparent'
                      }`}
                    >
                      <span>{LANG_ICONS[file.language] || '📄'}</span>
                      <span>{file.filename}</span>
                      <span className={`text-xs px-1.5 py-0.5 rounded ${LANG_COLORS[file.language] || 'bg-gray-500/20 text-gray-400'}`}>
                        {file.language}
                      </span>
                    </button>
                  ))}
                </div>

                {/* Code display */}
                <div className="p-4">
                  <div className="mb-3 flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <span className="text-sm text-white/50">{generatedCode[activeFileIndex]?.description}</span>
                      <span className="text-xs text-white/30">
                        {generatedCode[activeFileIndex]?.code?.split('\n').length || 0} lines
                      </span>
                    </div>
                    {!isEditing && (
                      <button
                        onClick={handleStartEdit}
                        className="flex items-center gap-1 px-3 py-1.5 text-sm text-blue-400 hover:bg-blue-500/10 rounded-lg transition-colors"
                      >
                        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                        </svg>
                        Edit
                      </button>
                    )}
                  </div>

                  {isEditing ? (
                    <div className="space-y-3">
                      <div className="relative">
                        <textarea
                          value={editContent}
                          onChange={(e) => setEditContent(e.target.value)}
                          className="w-full h-[500px] bg-[#0d1117] text-[#c9d1d9] font-mono text-sm p-4 rounded-xl border border-white/10 focus:border-[#7B61FF] focus:outline-none focus:ring-1 focus:ring-[#7B61FF]/50 resize-none leading-6 whitespace-pre-wrap break-words"
                          style={{ wordBreak: 'break-word', overflowWrap: 'break-word', maxWidth: '100%', overflowX: 'hidden' }}
                          spellCheck={false}
                        />
                        <div className="absolute top-2 right-2 text-xs text-white/20">
                          Editing: {generatedCode[activeFileIndex]?.filename}
                        </div>
                      </div>
                      <div className="flex gap-2 justify-end">
                        <button
                          onClick={handleCancelEdit}
                          className="px-4 py-2 text-sm text-white/50 hover:text-white hover:bg-[#30363d] rounded-lg transition-colors"
                        >
                          Cancel
                        </button>
                        <button
                          onClick={handleSaveEdit}
                          className="px-4 py-2 text-sm bg-[#7B61FF] text-white rounded-lg hover:bg-[#6952e0] transition-colors"
                        >
                          Save Changes
                        </button>
                      </div>
                    </div>
                  ) : (
                    <div className="relative overflow-hidden">
                      <pre className="w-full h-[500px] bg-[#0d1117] text-[#c9d1d9] font-mono text-sm p-4 pl-16 rounded-xl border border-white/10 overflow-auto leading-6 whitespace-pre-wrap break-words" style={{ wordBreak: 'break-word', overflowWrap: 'break-word', maxWidth: '100%' }}>
                        <code>{generatedCode[activeFileIndex]?.code}</code>
                      </pre>
                      {/* Line numbers overlay */}
                      <div className="absolute top-0 left-0 h-[500px] overflow-hidden p-4 select-none pointer-events-none bg-[#0d1117] rounded-l-xl border-r border-white/5" style={{ width: '3.5rem' }}>
                        {generatedCode[activeFileIndex]?.code?.split('\n').map((_: string, i: number) => (
                          <div key={i} className="text-white/20 font-mono text-sm leading-6 text-right pr-2">
                            {i + 1}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </>
            )}

            {/* PREVIEW PANEL (web projects / terminal output / execution results) */}
            {activePanel === 'preview' && (isWebProject || executionOutput) && (
              <div className="p-4">
                <div className="mb-3 flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <span className="text-sm text-white/50">
                      {executionOutput?.preview_type === 'html' ? 'Live Preview' : 'Execution Preview'}
                    </span>
                    <span className={`px-2 py-0.5 text-xs rounded-full ${
                      executionOutput?.execution_status === 'success'
                        ? 'bg-green-500/20 text-green-400'
                        : executionOutput?.execution_status === 'failure'
                          ? 'bg-red-500/20 text-red-400'
                          : 'bg-blue-500/20 text-blue-400'
                    }`}>
                      {executionOutput?.run_command?.startsWith('piston') ? '☁️ Cloud' : '● Live'}
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => {
                        // Refresh preview with latest code
                        if (executionOutput?.preview_type === 'html' && executionOutput.preview_content) {
                          setPreviewHtml(executionOutput.preview_content);
                        } else {
                          setPreviewHtml(buildPreviewHtml());
                        }
                      }}
                      className="flex items-center gap-1 px-3 py-1.5 text-sm text-white/50 hover:text-white hover:bg-white/10 rounded-lg transition-colors"
                    >
                      🔄 Refresh
                    </button>
                    <button
                      onClick={openPreviewInNewWindow}
                      className="flex items-center gap-1 px-3 py-1.5 text-sm text-blue-400 hover:bg-blue-500/10 rounded-lg transition-colors"
                    >
                      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                      </svg>
                      Open in New Window
                    </button>
                  </div>
                </div>
                <div className="rounded-xl border border-white/10 overflow-hidden bg-white">
                  {previewHtml ? (
                    <iframe
                      key={`preview-${previewHtml.length}-${previewHtml.slice(0, 50)}`}
                      ref={iframeRef}
                      title="Code Preview"
                      className="w-full border-0"
                      style={{ height: '600px', background: '#ffffff' }}
                      sandbox="allow-scripts allow-same-origin allow-modals"
                      srcDoc={previewHtml}
                    />
                  ) : (
                    <div className="w-full flex items-center justify-center text-white/40 text-sm" style={{ height: '600px', background: '#0d1117' }}>
                      <div className="text-center">
                        <div className="text-3xl mb-2">📟</div>
                        <p>Click <strong className="text-green-400">▶ Run Code</strong> to generate a preview</p>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* EXECUTION OUTPUT PANEL */}
            {activePanel === 'output' && (
              <div className="p-4">
                <div className="mb-3 flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <span className="text-sm text-white/50">Execution Output</span>
                    {executionOutput && (
                      <span className={`px-2 py-0.5 text-xs rounded-full font-medium ${
                        executionOutput.execution_status === 'success' ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400'
                      }`}>
                        {executionOutput.execution_status === 'success' ? '✓ Success' : '✗ Failed'}
                      </span>
                    )}
                  </div>
                  {executionOutput?.run_command && (
                    <span className="text-xs text-white/30 font-mono">$ {executionOutput.run_command}</span>
                  )}
                </div>

                {isRunning ? (
                  <div className="h-[500px] bg-[#0d1117] rounded-xl border border-white/10 flex items-center justify-center">
                    <div className="text-center">
                      <svg className="animate-spin w-10 h-10 text-[#7B61FF] mx-auto mb-3" fill="none" viewBox="0 0 24 24">
                        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                      </svg>
                      <p className="text-white/50 text-sm">Running code in sandbox...</p>
                    </div>
                  </div>
                ) : executionOutput ? (
                  <div className="h-[500px] bg-[#0d1117] rounded-xl border border-white/10 overflow-auto font-mono text-sm">
                    {/* Web preview hint */}
                    {executionOutput.preview_type === 'html' && (
                      <div className="p-4 border-b border-white/5">
                        <div className="flex items-center gap-3 p-3 bg-green-500/10 border border-green-500/20 rounded-lg">
                          <span className="text-2xl">🌐</span>
                          <div>
                            <p className="text-green-400 font-semibold text-sm">Live Preview Available</p>
                            <p className="text-white/50 text-xs mt-0.5">Click the <strong className="text-white/70">👁️ Preview</strong> tab to see the rendered output in an iframe</p>
                          </div>
                          <button
                            onClick={() => setActivePanel('preview')}
                            className="ml-auto px-3 py-1.5 text-sm bg-green-600 hover:bg-green-500 text-white rounded-lg transition-colors whitespace-nowrap"
                          >
                            Open Preview
                          </button>
                        </div>
                      </div>
                    )}
                    {/* stdout */}
                    {executionOutput.stdout && (
                      <div className="p-4 border-b border-white/5">
                        <div className="text-green-400/60 text-xs mb-2 uppercase tracking-wider">stdout</div>
                        <pre className="text-[#c9d1d9] whitespace-pre-wrap break-words" style={{ wordBreak: 'break-word' }}>
                          {executionOutput.stdout}
                        </pre>
                      </div>
                    )}
                    {/* stderr */}
                    {executionOutput.stderr && (
                      <div className="p-4 border-b border-white/5">
                        <div className="text-red-400/60 text-xs mb-2 uppercase tracking-wider">stderr</div>
                        <pre className="text-red-400 whitespace-pre-wrap break-words" style={{ wordBreak: 'break-word' }}>
                          {executionOutput.stderr}
                        </pre>
                      </div>
                    )}
                    {/* Empty state */}
                    {!executionOutput.stdout && !executionOutput.stderr && (
                      <div className="p-4 text-white/30 text-center">(no output)</div>
                    )}
                  </div>
                ) : (
                  <div className="h-[500px] bg-[#0d1117] rounded-xl border border-white/10 flex items-center justify-center">
                    <div className="text-center">
                      <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-white/5 flex items-center justify-center text-3xl">📟</div>
                      <p className="text-white/40 text-sm mb-3">Click <strong className="text-green-400">▶ Run Code</strong> to execute the generated code</p>
                      <p className="text-white/20 text-xs">Code runs in an isolated sandbox — stdout and stderr will appear here</p>
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Push to Jira Button */}
          <button
            onClick={handlePushToJira}
            disabled={isEditing}
            className="w-full flex items-center justify-center gap-2 px-6 py-4 bg-gradient-to-r from-violet-600 to-purple-500 hover:from-[#0047b3] hover:to-[#1a75e6] text-white font-semibold rounded-xl shadow-lg shadow-violet-500/20 transition-all disabled:opacity-50 disabled:cursor-not-allowed"
          >
            🚀 Push Code to Jira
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
          <p className="text-white/50">Creating code task in Jira</p>
        </div>
      )}

      {/* Complete State - Show created issues AND code files */}
      {viewState === 'complete' && (
        <div className="space-y-4">
          <div className="bg-white/5 border border-white/10 rounded-xl overflow-hidden">
            <div className="px-6 py-4 border-b border-white/10 flex items-center justify-between">
              <h3 className="text-lg font-semibold text-white flex items-center gap-2">
                <span className="text-lg">✅</span>
                Code Created in Jira
              </h3>
              <span className="px-3 py-1 bg-green-500/20 text-green-400 text-sm rounded-full">
                Phase Complete
              </span>
            </div>
            
            <div className="p-6 space-y-3">
              {createdJiraIssues.map((issue) => (
                <div 
                  key={issue.key}
                  className="flex items-center justify-between bg-black/30 border border-white/10 rounded-xl p-4"
                >
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-lg bg-[#7B61FF]/20 flex items-center justify-center">
                      <span className="text-[#7B61FF] font-bold text-sm">C</span>
                    </div>
                    <div>
                      <p className="text-white font-medium">{issue.key}</p>
                      <p className="text-xs text-white/30">{issue.summary}</p>
                    </div>
                  </div>
                  <button
                    onClick={() => openInJira(issue.key)}
                    className="flex items-center gap-1 px-3 py-1.5 text-sm text-blue-400 hover:bg-[#0052CC]/10 rounded-lg transition-all"
                  >
                    View in Jira
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                    </svg>
                  </button>
                </div>
              ))}
              
              {/* Show generated code files in complete state too */}
              {generatedCode.length > 0 && (
                <div className="mt-4 space-y-2">
                  <h4 className="text-sm font-medium text-white/40 mb-2">Generated Files</h4>
                  {generatedCode.map((file) => (
                    <div key={file.id} className="flex items-center gap-2 px-3 py-2 bg-black/20 rounded-lg">
                      <span>{LANG_ICONS[file.language] || '📄'}</span>
                      <span className="text-sm text-white/70">{file.filename}</span>
                      <span className={`text-xs px-1.5 py-0.5 rounded ml-auto ${LANG_COLORS[file.language] || 'bg-gray-500/20 text-gray-400'}`}>
                        {file.language}
                      </span>
                    </div>
                  ))}
                </div>
              )}
              
              <div className="mt-4 p-4 bg-[#0052CC]/10 border border-[#0052CC]/30 rounded-xl">
                <p className="text-blue-400 text-sm">
                  ✅ Code has been created in Jira. Proceed to the Testing tab to generate test cases.
                </p>
              </div>
            </div>
          </div>
          
          {/* Proceed to Testing Button */}
          <button
            onClick={handleProceedToTesting}
            className="w-full flex items-center justify-center gap-2 px-6 py-4 bg-gradient-to-r from-[#7B61FF] to-[#a78bfa] hover:from-[#6952e0] hover:to-[#9775fa] text-white font-semibold rounded-xl shadow-lg shadow-[#7B61FF]/20 transition-all"
          >
            Continue to Testing Phase →
          </button>
        </div>
      )}
    </div>
  );
};

export default CodeGeneration;
