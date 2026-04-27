/**
 * MermaidDiagram Component
 * 
 * Renders Mermaid.js diagrams inline using dynamic script loading.
 * Supports dark theme, copy-to-clipboard, zoom (fullscreen modal),
 * and graceful fallback to code block display.
 */

'use client';

import React, { useEffect, useRef, useState, useCallback } from 'react';

interface MermaidDiagramProps {
  chart: string;
  title?: string;
  className?: string;
}

// Global mermaid load state
let mermaidLoadPromise: Promise<any> | null = null;
let mermaidLoaded = false;

function loadMermaid(): Promise<any> {
  if (mermaidLoaded && (window as any).mermaid) {
    return Promise.resolve((window as any).mermaid);
  }
  if (mermaidLoadPromise) return mermaidLoadPromise;

  mermaidLoadPromise = new Promise((resolve, reject) => {
    if ((window as any).mermaid) {
      mermaidLoaded = true;
      resolve((window as any).mermaid);
      return;
    }
    const script = document.createElement('script');
    script.src = 'https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js';
    script.onload = () => {
      const m = (window as any).mermaid;
      m.initialize({
        startOnLoad: false,
        theme: 'dark',
        themeVariables: {
          darkMode: true,
          background: '#0d1117',
          primaryColor: '#7B61FF',
          primaryTextColor: '#e6edf3',
          primaryBorderColor: '#30363d',
          lineColor: '#8b949e',
          secondaryColor: '#161b22',
          tertiaryColor: '#1c2128',
          fontFamily: 'Inter, system-ui, sans-serif',
        },
        flowchart: { curve: 'basis', padding: 15 },
        sequence: { mirrorActors: false },
        er: { useMaxWidth: true },
      });
      mermaidLoaded = true;
      resolve(m);
    };
    script.onerror = () => reject(new Error('Failed to load Mermaid.js'));
    document.head.appendChild(script);
  });
  return mermaidLoadPromise;
}

export const MermaidDiagram: React.FC<MermaidDiagramProps> = ({ chart, title, className = '' }) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const [svgContent, setSvgContent] = useState<string>('');
  const [error, setError] = useState<string>('');
  const [loading, setLoading] = useState(true);
  const [showFullscreen, setShowFullscreen] = useState(false);
  const [copied, setCopied] = useState(false);
  const idRef = useRef(`mermaid-${Math.random().toString(36).slice(2, 10)}`);

  useEffect(() => {
    if (!chart || !chart.trim()) {
      setLoading(false);
      setError('No diagram content');
      return;
    }

    let cancelled = false;

    (async () => {
      try {
        setLoading(true);
        setError('');
        const mermaid = await loadMermaid();
        if (cancelled) return;
        
        const { svg } = await mermaid.render(idRef.current, chart.trim());
        if (cancelled) return;
        setSvgContent(svg);
      } catch (err: any) {
        if (!cancelled) setError(err?.message || 'Diagram render failed');
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();

    return () => { cancelled = true; };
  }, [chart]);

  const handleCopy = useCallback(() => {
    navigator.clipboard.writeText(chart).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    });
  }, [chart]);

  // Loading state
  if (loading) {
    return (
      <div className={`bg-[#0d1117] border border-[#30363d] rounded-xl p-8 flex items-center justify-center ${className}`}>
        <div className="flex flex-col items-center gap-3">
          <div className="w-8 h-8 border-2 border-[#7B61FF] border-t-transparent rounded-full animate-spin" />
          <span className="text-white/50 text-sm">Rendering diagram...</span>
        </div>
      </div>
    );
  }

  // Error fallback — show code
  if (error || !svgContent) {
    return (
      <div className={`bg-[#0d1117] border border-[#30363d] rounded-xl overflow-hidden ${className}`}>
        {title && (
          <div className="px-4 py-2 border-b border-[#30363d] flex items-center justify-between">
            <span className="text-white/70 text-sm font-medium">{title}</span>
            <button onClick={handleCopy} className="text-xs text-white/40 hover:text-white/70 transition-colors">
              {copied ? '✓ Copied' : '📋 Copy'}
            </button>
          </div>
        )}
        {error && (
          <div className="px-4 py-2 bg-yellow-500/10 border-b border-yellow-500/20 text-yellow-400 text-xs">
            ⚠ Render failed: {error}
          </div>
        )}
        <pre className="p-4 text-sm text-white/60 font-mono overflow-x-auto whitespace-pre-wrap max-h-64 overflow-y-auto">
          {chart}
        </pre>
      </div>
    );
  }

  return (
    <>
      <div className={`bg-[#0d1117] border border-[#30363d] rounded-xl overflow-hidden group ${className}`}>
        {/* Toolbar */}
        <div className="px-4 py-2 border-b border-[#30363d] flex items-center justify-between bg-[#161b22]">
          <span className="text-white/70 text-sm font-medium">{title || 'Diagram'}</span>
          <div className="flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
            <button
              onClick={handleCopy}
              className="px-2 py-1 text-xs text-white/50 hover:text-white hover:bg-white/10 rounded transition-all"
              title="Copy Mermaid source"
            >
              {copied ? '✓ Copied' : '📋 Copy'}
            </button>
            <button
              onClick={() => setShowFullscreen(true)}
              className="px-2 py-1 text-xs text-white/50 hover:text-white hover:bg-white/10 rounded transition-all"
              title="Fullscreen"
            >
              🔍 Expand
            </button>
          </div>
        </div>
        
        {/* SVG render */}
        <div
          ref={containerRef}
          className="p-4 flex items-center justify-center overflow-x-auto"
          dangerouslySetInnerHTML={{ __html: svgContent }}
        />
      </div>

      {/* Fullscreen modal */}
      {showFullscreen && (
        <div
          className="fixed inset-0 z-50 bg-black/90 flex items-center justify-center p-8"
          onClick={() => setShowFullscreen(false)}
        >
          <div
            className="max-w-[90vw] max-h-[90vh] bg-[#0d1117] border border-[#30363d] rounded-2xl overflow-auto p-6"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between mb-4">
              <span className="text-white font-semibold">{title || 'Diagram'}</span>
              <button
                onClick={() => setShowFullscreen(false)}
                className="px-3 py-1 text-white/60 hover:text-white bg-white/5 hover:bg-white/10 rounded-lg transition-all"
              >
                ✕ Close
              </button>
            </div>
            <div
              className="flex items-center justify-center"
              dangerouslySetInnerHTML={{ __html: svgContent }}
            />
          </div>
        </div>
      )}
    </>
  );
};

export default MermaidDiagram;
