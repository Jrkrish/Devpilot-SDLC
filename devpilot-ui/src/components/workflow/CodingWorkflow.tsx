/**
 * CodingWorkflow Component
 * Displays the Code Generation workflow output
 * 
 * Features:
 * - Gathered Clarifications display (key-value table)
 * - File Tree display with code preview
 * - Review Timeline with comments
 * - Final Status card
 * - Revision tracking
 * - Code download/copy functionality
 */

'use client';

import React, { useState } from 'react';
import { MarkdownRenderer } from '@/components/shared/MarkdownRenderer';

// Types for Coding workflow output
interface MicroserviceSpec {
  name: string;
  responsibility: string;
  apis?: string[];
  dependencies?: string[];
}

interface CodingClarifications {
  tech_stack: string;
  microservice_list: MicroserviceSpec[];
  integration_patterns?: string;
  api_specifications?: string;
  database_design?: string;
  authentication?: string;
  deployment_target?: string;
}

interface CodeReviewComment {
  file: string;
  severity: 'CRITICAL' | 'MAJOR' | 'MINOR';
  category: string;
  line?: number;
  issue: string;
  recommendation: string;
}

interface CodeReviewOutput {
  status: 'SATISFIED' | 'ENHANCE';
  overall_score: number;
  review_comments: CodeReviewComment[];
  summary?: string;
  positive_aspects?: string[];
  ready_for_deployment: boolean;
}

interface GeneratedFile {
  path: string;
  content: string;
  language: string;
  description?: string;
}

interface CodingSection {
  id: string;
  title: string;
  type: 'clarifications_table' | 'file_tree' | 'code_preview' | 'review_timeline' | 'status_card';
  data: any;
}

interface CodingWorkflowOutput {
  type: string;
  status: 'approved' | 'pending_review';
  revision_count: number;
  files_generated: number;
  sections: CodingSection[];
}

interface CodingWorkflowProps {
  output: CodingWorkflowOutput;
  onApprove?: () => void;
  onRequestRevision?: () => void;
  onDownloadCode?: () => void;
}

// Severity badge component
const SeverityBadge: React.FC<{ severity: string }> = ({ severity }) => {
  const colors = {
    CRITICAL: 'bg-red-500/20 text-red-400 border-red-500/30',
    MAJOR: 'bg-orange-500/20 text-orange-400 border-orange-500/30',
    MINOR: 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30'
  };
  
  return (
    <span className={`px-2 py-0.5 text-xs font-semibold rounded border ${colors[severity as keyof typeof colors] || colors.MINOR}`}>
      {severity}
    </span>
  );
};

// Category badge component
const CategoryBadge: React.FC<{ category: string }> = ({ category }) => {
  const colors: Record<string, string> = {
    'Architecture': 'bg-purple-500/20 text-purple-400',
    'Security': 'bg-red-500/20 text-red-400',
    'Performance': 'bg-blue-500/20 text-blue-400',
    'API': 'bg-green-500/20 text-green-400',
    'Data': 'bg-cyan-500/20 text-cyan-400',
    'Testing': 'bg-yellow-500/20 text-yellow-400',
    'Syntax': 'bg-pink-500/20 text-pink-400',
    'Best Practices': 'bg-indigo-500/20 text-indigo-400'
  };
  
  return (
    <span className={`px-2 py-0.5 text-xs font-medium rounded ${colors[category] || 'bg-gray-500/20 text-gray-400'}`}>
      {category}
    </span>
  );
};

// Language icon component
const LanguageIcon: React.FC<{ language: string }> = ({ language }) => {
  const icons: Record<string, string> = {
    python: '🐍',
    javascript: '🟨',
    typescript: '🔷',
    java: '☕',
    json: '📋',
    yaml: '📄',
    dockerfile: '🐳',
    markdown: '📝',
    sql: '🗃️',
    shell: '💻',
    bash: '💻',
    css: '🎨',
    html: '🌐'
  };
  
  return <span>{icons[language.toLowerCase()] || '📄'}</span>;
};

// Clarifications table component
const ClarificationsTable: React.FC<{ data: CodingClarifications }> = ({ data }) => {
  const [showMicroservices, setShowMicroservices] = useState(false);
  
  const simpleFields = [
    { key: 'tech_stack', label: 'Technology Stack' },
    { key: 'integration_patterns', label: 'Integration Patterns' },
    { key: 'api_specifications', label: 'API Specifications' },
    { key: 'database_design', label: 'Database Design' },
    { key: 'authentication', label: 'Authentication' },
    { key: 'deployment_target', label: 'Deployment Target' }
  ];
  
  return (
    <div className="space-y-4">
      {/* Simple fields table */}
      <div className="overflow-x-auto">
        <table className="w-full">
          <tbody className="divide-y divide-white/10">
            {simpleFields.map(({ key, label }) => (
              <tr key={key} className="hover:bg-white/5">
                <td className="py-3 px-4 text-white/50 font-medium whitespace-nowrap w-1/3">
                  {label}
                </td>
                <td className="py-3 px-4 text-white">
                  {(data as any)[key] || <span className="text-white/30 italic">Not specified</span>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      
      {/* Microservices list */}
      {data.microservice_list && data.microservice_list.length > 0 && (
        <div className="border-t border-white/10 pt-4">
          <button
            onClick={() => setShowMicroservices(!showMicroservices)}
            className="flex items-center justify-between w-full px-4 py-2 hover:bg-white/5 rounded-lg transition-colors"
          >
            <span className="text-white font-medium">
              Microservices ({data.microservice_list.length})
            </span>
            <svg 
              className={`w-5 h-5 text-white/50 transition-transform ${showMicroservices ? 'rotate-180' : ''}`}
              fill="none" 
              stroke="currentColor" 
              viewBox="0 0 24 24"
            >
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
            </svg>
          </button>
          
          {showMicroservices && (
            <div className="mt-3 grid gap-3 md:grid-cols-2">
              {data.microservice_list.map((ms, index) => (
                <div key={index} className="bg-black/30 border border-white/10 rounded-lg p-4">
                  <h5 className="text-white font-medium flex items-center gap-2">
                    <span className="w-6 h-6 bg-blue-500/20 text-blue-400 rounded flex items-center justify-center text-xs">
                      {index + 1}
                    </span>
                    {ms.name}
                  </h5>
                  <p className="text-white/60 text-sm mt-2">{ms.responsibility}</p>
                  {ms.apis && ms.apis.length > 0 && (
                    <div className="mt-2 flex flex-wrap gap-1">
                      {ms.apis.map((api, aIndex) => (
                        <span key={aIndex} className="px-2 py-0.5 text-xs bg-green-500/20 text-green-400 rounded">
                          {api}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

// File tree component
const FileTree: React.FC<{ files: GeneratedFile[]; onSelectFile: (file: GeneratedFile) => void; selectedPath: string }> = ({ 
  files, 
  onSelectFile,
  selectedPath 
}) => {
  // Build tree structure from flat list
  const buildTree = (files: GeneratedFile[]) => {
    const tree: Record<string, any> = {};
    
    files.forEach(file => {
      const parts = file.path.split('/');
      let current = tree;
      
      parts.forEach((part, index) => {
        if (!current[part]) {
          current[part] = index === parts.length - 1 
            ? { _file: file }
            : {};
        }
        current = current[part];
      });
    });
    
    return tree;
  };
  
  const renderTree = (node: any, path: string = '', depth: number = 0) => {
    return Object.entries(node).map(([key, value]: [string, any]) => {
      if (key === '_file') return null;
      
      const currentPath = path ? `${path}/${key}` : key;
      const isFile = value._file;
      const isSelected = isFile && value._file.path === selectedPath;
      
      return (
        <div key={currentPath} style={{ marginLeft: depth * 16 }}>
          {isFile ? (
            <button
              onClick={() => onSelectFile(value._file)}
              className={`flex items-center gap-2 w-full px-3 py-1.5 text-left rounded hover:bg-white/10 transition-colors ${
                isSelected ? 'bg-white/10 text-white' : 'text-white/70'
              }`}
            >
              <LanguageIcon language={value._file.language} />
              <span className="text-sm truncate">{key}</span>
            </button>
          ) : (
            <>
              <div className="flex items-center gap-2 px-3 py-1.5 text-white/50">
                <span>📁</span>
                <span className="text-sm font-medium">{key}</span>
              </div>
              {renderTree(value, currentPath, depth + 1)}
            </>
          )}
        </div>
      );
    });
  };
  
  const tree = buildTree(files);
  
  return (
    <div className="space-y-1">
      {renderTree(tree)}
    </div>
  );
};

// Code preview component
const CodePreview: React.FC<{ file: GeneratedFile | null }> = ({ file }) => {
  const [copied, setCopied] = useState(false);
  
  const copyCode = () => {
    if (file) {
      navigator.clipboard.writeText(file.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };
  
  if (!file) {
    return (
      <div className="h-64 flex items-center justify-center text-white/30">
        Select a file to preview
      </div>
    );
  }
  
  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <LanguageIcon language={file.language} />
          <span className="text-white font-medium">{file.path}</span>
          <span className="px-2 py-0.5 text-xs bg-white/10 text-white/50 rounded">
            {file.language}
          </span>
        </div>
        <button
          onClick={copyCode}
          className="px-3 py-1.5 text-sm bg-white/10 hover:bg-white/20 text-white rounded-lg transition-colors flex items-center gap-2"
        >
          {copied ? '✓ Copied' : '📋 Copy'}
        </button>
      </div>
      
      {file.description && (
        <p className="text-white/50 text-sm">{file.description}</p>
      )}
      
      <div className="bg-black/50 rounded-lg overflow-hidden max-h-96 overflow-y-auto">
        <pre className="p-4 text-sm text-white/90 font-mono whitespace-pre-wrap">
          {file.content}
        </pre>
      </div>
    </div>
  );
};

// Review timeline component  
const ReviewTimeline: React.FC<{ reviews: any[] }> = ({ reviews }) => {
  const [expandedReview, setExpandedReview] = useState<number | null>(null);
  
  return (
    <div className="space-y-4">
      {reviews.map((review, index) => (
        <div 
          key={index}
          className="relative pl-8 before:absolute before:left-3 before:top-0 before:bottom-0 before:w-0.5 before:bg-white/10"
        >
          {/* Timeline dot */}
          <div className={`absolute left-0 top-2 w-6 h-6 rounded-full flex items-center justify-center ${
            review.status === 'SATISFIED' 
              ? 'bg-green-500/20 border-2 border-green-500' 
              : 'bg-yellow-500/20 border-2 border-yellow-500'
          }`}>
            <span className="text-xs">{index + 1}</span>
          </div>
          
          {/* Review card */}
          <div className="bg-black/30 border border-white/10 rounded-lg overflow-hidden">
            <button
              onClick={() => setExpandedReview(expandedReview === index ? null : index)}
              className="w-full px-4 py-3 flex items-center justify-between hover:bg-white/5 transition-colors"
            >
              <div className="flex items-center gap-3">
                <span className="text-white font-medium">Iteration {review.iteration}</span>
                <span className={`px-2 py-0.5 text-xs rounded ${
                  review.status === 'SATISFIED' 
                    ? 'bg-green-500/20 text-green-400' 
                    : 'bg-yellow-500/20 text-yellow-400'
                }`}>
                  {review.status}
                </span>
              </div>
              <div className="flex items-center gap-3">
                <div className="flex items-center gap-1">
                  <span className="text-white/50 text-sm">Score:</span>
                  <span className={`font-bold ${
                    review.score >= 80 ? 'text-green-400' : 
                    review.score >= 60 ? 'text-yellow-400' : 'text-red-400'
                  }`}>{review.score}%</span>
                </div>
                <svg 
                  className={`w-5 h-5 text-white/50 transition-transform ${expandedReview === index ? 'rotate-180' : ''}`}
                  fill="none" 
                  stroke="currentColor" 
                  viewBox="0 0 24 24"
                >
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                </svg>
              </div>
            </button>
            
            {/* Expanded content */}
            {expandedReview === index && (
              <div className="px-4 pb-4 border-t border-white/10">
                {review.summary && (
                  <p className="text-white/70 text-sm mt-3 mb-4">{review.summary}</p>
                )}
                
                {review.positive_aspects && review.positive_aspects.length > 0 && (
                  <div className="mb-4">
                    <h5 className="text-white/50 text-xs uppercase tracking-wide mb-2">Positive Aspects</h5>
                    <ul className="space-y-1">
                      {review.positive_aspects.map((aspect: string, aIndex: number) => (
                        <li key={aIndex} className="text-green-400/80 text-sm flex items-start gap-2">
                          <span>✓</span>
                          <span>{aspect}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
                
                {review.comments && review.comments.length > 0 && (
                  <div className="space-y-2">
                    <h5 className="text-white/50 text-xs uppercase tracking-wide">Review Comments</h5>
                    {review.comments.map((comment: CodeReviewComment, cIndex: number) => (
                      <div key={cIndex} className="bg-white/5 rounded-lg p-3">
                        <div className="flex items-center gap-2 mb-2 flex-wrap">
                          <span className="text-white/60 text-xs font-mono bg-black/30 px-2 py-0.5 rounded">
                            {comment.file}
                            {comment.line && `:${comment.line}`}
                          </span>
                          <CategoryBadge category={comment.category} />
                          <SeverityBadge severity={comment.severity} />
                        </div>
                        <p className="text-white/80 text-sm">{comment.issue}</p>
                        {comment.recommendation && (
                          <p className="text-green-400/80 text-sm mt-2">
                            💡 {comment.recommendation}
                          </p>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      ))}
    </div>
  );
};

// Status card component
const StatusCard: React.FC<{ 
  data: any; 
  onApprove?: () => void; 
  onRequestRevision?: () => void;
  onDownloadCode?: () => void;
}> = ({ 
  data, 
  onApprove, 
  onRequestRevision,
  onDownloadCode
}) => {
  const isApproved = data.status === 'SATISFIED' && data.ready;
  
  return (
    <div className={`rounded-xl border-2 p-6 ${
      isApproved 
        ? 'bg-green-500/10 border-green-500/30' 
        : 'bg-yellow-500/10 border-yellow-500/30'
    }`}>
      <div className="flex items-start justify-between">
        <div className="flex items-center gap-4">
          <div className={`w-16 h-16 rounded-xl flex items-center justify-center text-3xl ${
            isApproved ? 'bg-green-500/20' : 'bg-yellow-500/20'
          }`}>
            {isApproved ? '✅' : '⏳'}
          </div>
          <div>
            <h4 className="text-xl font-bold text-white">
              {isApproved ? 'Code Approved' : 'Pending Review'}
            </h4>
            <p className="text-white/50 mt-1">{data.summary}</p>
            <div className="flex items-center gap-4 mt-2">
              <span className="text-white/70 text-sm flex items-center gap-1">
                📁 <strong>{data.files_count}</strong> files
              </span>
              <span className="text-white/70 text-sm flex items-center gap-1">
                📝 <strong>{data.lines_count}</strong> lines
              </span>
              <span className="text-white/70 text-sm flex items-center gap-1">
                🔄 <strong>{data.revisions}</strong> revisions
              </span>
            </div>
          </div>
        </div>
        
        <div className="text-right">
          <div className="text-3xl font-bold text-white">{data.score}%</div>
          <div className="text-white/50 text-sm">Quality Score</div>
        </div>
      </div>
      
      {data.critical_issues && (
        <div className="mt-4 p-3 bg-red-500/10 border border-red-500/30 rounded-lg">
          <p className="text-red-400 text-sm flex items-center gap-2">
            <span>⚠️</span>
            Critical issues remain - revision recommended
          </p>
        </div>
      )}
      
      {/* Code directory info */}
      {data.code_directory && (
        <div className="mt-4 p-3 bg-white/5 border border-white/10 rounded-lg">
          <p className="text-white/70 text-sm flex items-center gap-2">
            <span>📂</span>
            Code saved to: <code className="text-cyan-400">{data.code_directory}</code>
          </p>
        </div>
      )}
      
      {/* Action buttons */}
      <div className="mt-6 flex gap-3 flex-wrap">
        {onDownloadCode && (
          <button
            onClick={onDownloadCode}
            className="flex-1 px-4 py-2 bg-blue-500/20 hover:bg-blue-500/30 text-blue-400 rounded-lg font-medium transition-colors flex items-center justify-center gap-2"
          >
            <span>📥</span> Download Code
          </button>
        )}
        {!isApproved && onApprove && (
          <button
            onClick={onApprove}
            className="flex-1 px-4 py-2 bg-green-500/20 hover:bg-green-500/30 text-green-400 rounded-lg font-medium transition-colors"
          >
            Approve Code
          </button>
        )}
        {!isApproved && onRequestRevision && (
          <button
            onClick={onRequestRevision}
            className="flex-1 px-4 py-2 bg-yellow-500/20 hover:bg-yellow-500/30 text-yellow-400 rounded-lg font-medium transition-colors"
          >
            Request Revision
          </button>
        )}
      </div>
    </div>
  );
};

// Main Coding Workflow component
export const CodingWorkflow: React.FC<CodingWorkflowProps> = ({ 
  output, 
  onApprove, 
  onRequestRevision,
  onDownloadCode
}) => {
  const [activeSection, setActiveSection] = useState<string>(output.sections[0]?.id || '');
  const [selectedFile, setSelectedFile] = useState<GeneratedFile | null>(null);
  
  // Find files from the file_tree section
  const filesSection = output.sections.find(s => s.type === 'file_tree');
  const files: GeneratedFile[] = filesSection?.data?.files || [];
  
  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-blue-500 to-purple-500 flex items-center justify-center text-2xl shadow-lg">
            💻
          </div>
          <div>
            <h2 className="text-xl font-bold text-white">Code Generation</h2>
            <div className="flex items-center gap-2 mt-1">
              <span className={`px-2 py-0.5 text-xs rounded ${
                output.status === 'approved' 
                  ? 'bg-green-500/20 text-green-400' 
                  : 'bg-yellow-500/20 text-yellow-400'
              }`}>
                {output.status === 'approved' ? 'Approved' : 'Pending Review'}
              </span>
              <span className="text-white/30">•</span>
              <span className="text-white/50 text-sm">
                {output.files_generated} files generated
              </span>
              <span className="text-white/30">•</span>
              <span className="text-white/50 text-sm">
                {output.revision_count} revision{output.revision_count !== 1 ? 's' : ''}
              </span>
            </div>
          </div>
        </div>
      </div>
      
      {/* Section tabs */}
      <div className="flex gap-2 overflow-x-auto pb-2">
        {output.sections.map((section) => (
          <button
            key={section.id}
            onClick={() => setActiveSection(section.id)}
            className={`px-4 py-2 rounded-lg whitespace-nowrap transition-colors ${
              activeSection === section.id
                ? 'bg-white/10 text-white border border-white/20'
                : 'text-white/50 hover:text-white hover:bg-white/5'
            }`}
          >
            {section.title}
          </button>
        ))}
      </div>
      
      {/* Active section content */}
      {output.sections.map((section) => (
        <div
          key={section.id}
          className={activeSection === section.id ? '' : 'hidden'}
        >
          <div className="bg-white/5 border border-white/10 rounded-xl overflow-hidden">
            <div className="px-6 py-4 border-b border-white/10">
              <h3 className="text-lg font-semibold text-white">{section.title}</h3>
            </div>
            <div className="p-6">
              {section.type === 'clarifications_table' && (
                <ClarificationsTable data={section.data} />
              )}
              
              {section.type === 'file_tree' && (
                <div className="grid md:grid-cols-3 gap-4">
                  <div className="bg-black/30 rounded-lg p-4 max-h-96 overflow-y-auto">
                    <h4 className="text-white/50 text-xs uppercase tracking-wide mb-3">Files</h4>
                    <FileTree 
                      files={files}
                      onSelectFile={setSelectedFile}
                      selectedPath={selectedFile?.path || ''}
                    />
                  </div>
                  <div className="md:col-span-2 bg-black/30 rounded-lg p-4">
                    <CodePreview file={selectedFile} />
                  </div>
                </div>
              )}
              
              {section.type === 'code_preview' && (
                <MarkdownRenderer content={section.data} />
              )}
              
              {section.type === 'review_timeline' && (
                <ReviewTimeline reviews={section.data} />
              )}
              
              {section.type === 'status_card' && (
                <StatusCard 
                  data={section.data} 
                  onApprove={onApprove}
                  onRequestRevision={onRequestRevision}
                  onDownloadCode={onDownloadCode}
                />
              )}
            </div>
          </div>
        </div>
      ))}
    </div>
  );
};

export default CodingWorkflow;
