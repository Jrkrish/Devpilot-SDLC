/**
 * MarkdownRenderer Component
 * GitHub-style markdown rendering with syntax highlighting
 */

'use client';

import React from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism';
import { MermaidDiagram } from '@/components/shared/MermaidDiagram';

interface MarkdownRendererProps {
  content: string;
  className?: string;
}

export const MarkdownRenderer: React.FC<MarkdownRendererProps> = ({ 
  content, 
  className = '' 
}) => {
  return (
    <div className={`markdown-body ${className}`}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          code({ node, className, children, ...props }: any) {
            const match = /language-(\w+)/.exec(className || '');
            const language = match ? match[1] : '';
            const inline = !match;

            // Render mermaid code blocks as actual diagrams
            if (!inline && language === 'mermaid') {
              const chart = String(children).replace(/\n$/, '');
              return <MermaidDiagram chart={chart} />;
            }
            
            return !inline && language ? (
              <SyntaxHighlighter
                style={vscDarkPlus as any}
                language={language}
                PreTag="div"
                className="rounded-lg !bg-[#0e1117] !my-4"
                customStyle={{
                  padding: '1.5rem',
                  borderRadius: '0.75rem',
                  border: '1px solid var(--border-color)',
                  fontSize: '0.875rem',
                  lineHeight: '1.7',
                }}
                {...props}
              >
                {String(children).replace(/\n$/, '')}
              </SyntaxHighlighter>
            ) : (
              <code className={className} {...props}>
                {children}
              </code>
            );
          },
          // Custom table rendering
          table({ children }) {
            return (
              <div className="overflow-x-auto my-6 border border-[#30363d] rounded-lg">
                <table className="min-w-full border-collapse">
                  {children}
                </table>
              </div>
            );
          },
          thead({ children }) {
            return <thead className="bg-[#161b22]">{children}</thead>;
          },
          tbody({ children }) {
            return <tbody className="divide-y divide-[#30363d]">{children}</tbody>;
          },
          tr({ children }) {
            return <tr className="hover:bg-[#1c2128] transition-colors">{children}</tr>;
          },
          th({ children }) {
            return (
              <th className="px-4 py-3 text-left text-xs font-semibold text-white uppercase tracking-wider border-b border-[#30363d]">
                {children}
              </th>
            );
          },
          td({ children }) {
            return (
              <td className="px-4 py-3 text-sm text-[#c9d1d9]">
                {children}
              </td>
            );
          },
          // Custom link rendering
          a({ href, children }) {
            return (
              <a 
                href={href} 
                target="_blank" 
                rel="noopener noreferrer"
                className="text-[#FF4B4B] hover:text-[#FF6B6B] underline transition-colors"
              >
                {children}
              </a>
            );
          },
          // Custom heading rendering with anchors
          h1({ children }) {
            return (
              <h1 className="text-3xl font-bold text-white mt-8 mb-4 pb-3 border-b border-[#30363d] flex items-center gap-3">
                <span className="text-[#FF4B4B]">#</span>
                {children}
              </h1>
            );
          },
          h2({ children }) {
            return (
              <h2 className="text-2xl font-bold text-white mt-6 mb-3 pb-2 border-b border-[#30363d] flex items-center gap-3">
                <span className="text-[#7B61FF]">##</span>
                {children}
              </h2>
            );
          },
          h3({ children }) {
            return (
              <h3 className="text-xl font-semibold text-white mt-5 mb-3 flex items-center gap-2">
                <span className="text-[#FF4B4B]">###</span>
                {children}
              </h3>
            );
          },
          h4({ children }) {
            return (
              <h4 className="text-lg font-semibold text-[#c9d1d9] mt-4 mb-2">
                {children}
              </h4>
            );
          },
          // Custom blockquote
          blockquote({ children }) {
            return (
              <blockquote className="border-l-4 border-[#FF4B4B] pl-4 py-2 my-4 bg-[#1c2128] rounded-r-lg italic text-[#8b949e]">
                {children}
              </blockquote>
            );
          },
          // Custom list items
          ul({ children }) {
            return <ul className="list-disc list-inside space-y-2 my-4 text-[#c9d1d9]">{children}</ul>;
          },
          ol({ children }) {
            return <ol className="list-decimal list-inside space-y-2 my-4 text-[#c9d1d9]">{children}</ol>;
          },
          li({ children }) {
            return <li className="ml-4">{children}</li>;
          },
          // Custom paragraph
          p({ children }) {
            return <p className="my-4 text-[#c9d1d9] leading-7">{children}</p>;
          },
          // Custom strong/bold
          strong({ children }) {
            return <strong className="font-semibold text-white">{children}</strong>;
          },
          // Custom emphasis/italic
          em({ children }) {
            return <em className="italic text-[#a78bfa]">{children}</em>;
          },
          // Custom horizontal rule
          hr() {
            return <hr className="my-8 border-t border-[#30363d]" />;
          },
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
};

// Additional CSS for markdown-body
export const markdownStyles = `
.markdown-body {
  color: var(--text-secondary);
  font-size: 1rem;
  line-height: 1.75;
}

.markdown-body code:not(pre code) {
  background: var(--bg-input);
  color: var(--brand-primary);
  padding: 0.2em 0.4em;
  border-radius: 0.25rem;
  font-size: 0.875em;
  font-family: var(--font-mono);
  border: 1px solid var(--border-color);
}

.markdown-body pre {
  margin: 1.5em 0;
  overflow-x: auto;
}

.markdown-body table {
  width: 100%;
  border-collapse: collapse;
  margin: 1.5em 0;
}

.markdown-body th,
.markdown-body td {
  border: 1px solid var(--border-color);
  padding: 0.75em 1em;
  text-align: left;
}

.markdown-body th {
  background: var(--bg-tertiary);
  color: var(--text-primary);
  font-weight: 600;
}

.markdown-body tr:hover {
  background: var(--bg-hover);
}

.markdown-body img {
  max-width: 100%;
  height: auto;
  border-radius: 0.5rem;
  margin: 1.5em 0;
  border: 1px solid var(--border-color);
}

.markdown-body details {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: 0.5rem;
  padding: 1rem;
  margin: 1rem 0;
}

.markdown-body summary {
  cursor: pointer;
  font-weight: 600;
  color: var(--text-primary);
  user-select: none;
}

.markdown-body summary:hover {
  color: var(--brand-primary);
}
`;
