/**
 * TestingWorkflow Component
 * Displays the Regression Test Case (RTC) workflow output
 * 
 * Features:
 * - Gathered Information display (testing requirements table)
 * - Test Cases list with expandable details
 * - Coverage Summary visualization
 * - Review Timeline with comments
 * - Final Status card
 * - Revision tracking
 * - Export/copy functionality
 */

'use client';

import React, { useState } from 'react';
import { MarkdownRenderer } from '@/components/shared/MarkdownRenderer';

// Types for Testing workflow output
interface TestingClarifications {
  requirements?: string;
  additional_features?: string;
  business_domain?: string;
  architecture_style?: string;
  known_issues?: string;
  test_scope?: string;
  test_environment?: string;
}

interface RTCTestStep {
  step_number: number;
  action: string;
  expected_result: string;
}

interface RTCTestCase {
  id: string;
  title: string;
  description: string;
  priority: 'Critical' | 'High' | 'Medium' | 'Low';
  type: 'Functional' | 'Integration' | 'Boundary' | 'Negative' | 'Performance' | 'Security' | 'Usability';
  preconditions: string[];
  test_steps: RTCTestStep[];
  test_data: string[];
  expected_results: string[];
  automation_notes?: string;
  remarks?: string;
}

interface RTCCoverageSummary {
  requirements_covered: number;
  requirements_total: number;
  edge_cases_covered: number;
  negative_scenarios: number;
  integration_points: number;
  coverage_percentage: number;
}

interface RTCReviewComment {
  test_case_id: string;
  severity: 'CRITICAL' | 'MAJOR' | 'MINOR';
  category: string;
  issue: string;
  recommendation: string;
}

interface RTCReviewOutput {
  status: 'SATISFIED' | 'ENHANCE';
  coverage_score: number;
  coverage_summary?: RTCCoverageSummary;
  review_comments: RTCReviewComment[];
  overall_feedback?: string;
}

interface TestingSection {
  id: string;
  title: string;
  type: 'gathered_info_table' | 'test_cases_list' | 'coverage_summary' | 'review_timeline' | 'status_card';
  data: any;
}

interface TestingWorkflowOutput {
  type: string;
  status: 'approved' | 'pending_review';
  revision_count: number;
  test_cases_count: number;
  coverage_score?: number;
  sections: TestingSection[];
}

interface TestingWorkflowProps {
  output: TestingWorkflowOutput;
  onApprove?: () => void;
  onRequestRevision?: () => void;
  onExportTestCases?: () => void;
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

// Priority badge component
const PriorityBadge: React.FC<{ priority: string }> = ({ priority }) => {
  const colors: Record<string, string> = {
    'Critical': 'bg-red-500/20 text-red-400 border-red-500/30',
    'High': 'bg-orange-500/20 text-orange-400 border-orange-500/30',
    'Medium': 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30',
    'Low': 'bg-green-500/20 text-green-400 border-green-500/30'
  };
  
  return (
    <span className={`px-2 py-0.5 text-xs font-semibold rounded border ${colors[priority] || 'bg-gray-500/20 text-gray-400 border-gray-500/30'}`}>
      {priority}
    </span>
  );
};

// Test type badge component
const TestTypeBadge: React.FC<{ type: string }> = ({ type }) => {
  const colors: Record<string, string> = {
    'Functional': 'bg-blue-500/20 text-blue-400',
    'Integration': 'bg-purple-500/20 text-purple-400',
    'Boundary': 'bg-cyan-500/20 text-cyan-400',
    'Negative': 'bg-red-500/20 text-red-400',
    'Performance': 'bg-orange-500/20 text-orange-400',
    'Security': 'bg-pink-500/20 text-pink-400',
    'Usability': 'bg-green-500/20 text-green-400'
  };
  
  return (
    <span className={`px-2 py-0.5 text-xs font-medium rounded ${colors[type] || 'bg-gray-500/20 text-gray-400'}`}>
      {type}
    </span>
  );
};

// Category badge component
const CategoryBadge: React.FC<{ category: string }> = ({ category }) => {
  const colors: Record<string, string> = {
    'Coverage': 'bg-blue-500/20 text-blue-400',
    'Structure': 'bg-purple-500/20 text-purple-400',
    'Clarity': 'bg-cyan-500/20 text-cyan-400',
    'Data': 'bg-green-500/20 text-green-400',
    'Completeness': 'bg-yellow-500/20 text-yellow-400',
    'Edge Cases': 'bg-orange-500/20 text-orange-400',
    'Automation': 'bg-pink-500/20 text-pink-400'
  };
  
  return (
    <span className={`px-2 py-0.5 text-xs font-medium rounded ${colors[category] || 'bg-gray-500/20 text-gray-400'}`}>
      {category}
    </span>
  );
};

// Gathered info table component
const GatheredInfoTable: React.FC<{ data: TestingClarifications }> = ({ data }) => {
  const fields = [
    { key: 'requirements', label: 'Requirements', icon: '📋' },
    { key: 'additional_features', label: 'Additional Features', icon: '✨' },
    { key: 'business_domain', label: 'Business Domain', icon: '🏢' },
    { key: 'architecture_style', label: 'Architecture Style', icon: '🏗️' },
    { key: 'known_issues', label: 'Known Issues', icon: '⚠️' },
    { key: 'test_scope', label: 'Test Scope', icon: '🎯' },
    { key: 'test_environment', label: 'Test Environment', icon: '🖥️' }
  ];
  
  return (
    <div className="overflow-x-auto">
      <table className="w-full">
        <tbody className="divide-y divide-white/10">
          {fields.map(({ key, label, icon }) => (
            <tr key={key} className="hover:bg-white/5">
              <td className="py-3 px-4 text-white/50 font-medium whitespace-nowrap w-1/4">
                <span className="flex items-center gap-2">
                  <span>{icon}</span>
                  {label}
                </span>
              </td>
              <td className="py-3 px-4 text-white">
                {(data as any)[key] || <span className="text-white/30 italic">Not specified</span>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

// Test case card component
const TestCaseCard: React.FC<{ 
  testCase: RTCTestCase; 
  isExpanded: boolean; 
  onToggle: () => void;
}> = ({ testCase, isExpanded, onToggle }) => {
  const [copied, setCopied] = useState(false);
  
  const copyTestCase = () => {
    const text = `
Test Case ID: ${testCase.id}
Title: ${testCase.title}
Priority: ${testCase.priority}
Type: ${testCase.type}
Description: ${testCase.description}

Preconditions:
${testCase.preconditions.map(p => `- ${p}`).join('\n')}

Test Steps:
${testCase.test_steps.map(s => `${s.step_number}. ${s.action}\n   Expected: ${s.expected_result}`).join('\n')}

Test Data:
${testCase.test_data.map(d => `- ${d}`).join('\n')}

Expected Results:
${testCase.expected_results.map(r => `- ${r}`).join('\n')}

${testCase.automation_notes ? `Automation Notes: ${testCase.automation_notes}` : ''}
${testCase.remarks ? `Remarks: ${testCase.remarks}` : ''}
`.trim();
    
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };
  
  return (
    <div className="bg-black/30 border border-white/10 rounded-lg overflow-hidden">
      {/* Header */}
      <button
        onClick={onToggle}
        className="w-full px-4 py-3 flex items-center justify-between hover:bg-white/5 transition-colors"
      >
        <div className="flex items-center gap-3">
          <span className="text-blue-400 font-mono text-sm">{testCase.id}</span>
          <span className="text-white font-medium truncate max-w-md">{testCase.title}</span>
        </div>
        <div className="flex items-center gap-2">
          <PriorityBadge priority={testCase.priority} />
          <TestTypeBadge type={testCase.type} />
          <svg 
            className={`w-5 h-5 text-white/50 transition-transform ${isExpanded ? 'rotate-180' : ''}`}
            fill="none" 
            stroke="currentColor" 
            viewBox="0 0 24 24"
          >
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
          </svg>
        </div>
      </button>
      
      {/* Expanded content */}
      {isExpanded && (
        <div className="px-4 pb-4 space-y-4 border-t border-white/10 pt-4">
          {/* Description */}
          <div>
            <h5 className="text-white/50 text-sm font-medium mb-1">Description</h5>
            <p className="text-white text-sm">{testCase.description}</p>
          </div>
          
          {/* Preconditions */}
          {testCase.preconditions.length > 0 && (
            <div>
              <h5 className="text-white/50 text-sm font-medium mb-2">Preconditions</h5>
              <ul className="list-disc list-inside text-white/80 text-sm space-y-1">
                {testCase.preconditions.map((cond, idx) => (
                  <li key={idx}>{cond}</li>
                ))}
              </ul>
            </div>
          )}
          
          {/* Test Steps */}
          {testCase.test_steps.length > 0 && (
            <div>
              <h5 className="text-white/50 text-sm font-medium mb-2">Test Steps</h5>
              <div className="space-y-2">
                {testCase.test_steps.map((step, idx) => (
                  <div key={idx} className="bg-black/30 rounded-lg p-3">
                    <div className="flex items-start gap-3">
                      <span className="flex-shrink-0 w-6 h-6 bg-blue-500/20 text-blue-400 rounded-full flex items-center justify-center text-xs font-medium">
                        {step.step_number}
                      </span>
                      <div className="flex-1 space-y-1">
                        <p className="text-white text-sm">{step.action}</p>
                        <p className="text-green-400 text-xs flex items-center gap-1">
                          <span>→</span> {step.expected_result}
                        </p>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
          
          {/* Test Data */}
          {testCase.test_data.length > 0 && (
            <div>
              <h5 className="text-white/50 text-sm font-medium mb-2">Test Data</h5>
              <div className="flex flex-wrap gap-2">
                {testCase.test_data.map((data, idx) => (
                  <span key={idx} className="px-2 py-1 bg-cyan-500/20 text-cyan-400 text-xs rounded">
                    {data}
                  </span>
                ))}
              </div>
            </div>
          )}
          
          {/* Expected Results */}
          {testCase.expected_results.length > 0 && (
            <div>
              <h5 className="text-white/50 text-sm font-medium mb-2">Expected Results</h5>
              <ul className="list-disc list-inside text-green-400 text-sm space-y-1">
                {testCase.expected_results.map((result, idx) => (
                  <li key={idx}>{result}</li>
                ))}
              </ul>
            </div>
          )}
          
          {/* Automation Notes */}
          {testCase.automation_notes && (
            <div>
              <h5 className="text-white/50 text-sm font-medium mb-1">Automation Notes</h5>
              <p className="text-purple-400 text-sm italic">{testCase.automation_notes}</p>
            </div>
          )}
          
          {/* Remarks */}
          {testCase.remarks && (
            <div>
              <h5 className="text-white/50 text-sm font-medium mb-1">Remarks</h5>
              <p className="text-white/70 text-sm">{testCase.remarks}</p>
            </div>
          )}
          
          {/* Copy button */}
          <div className="flex justify-end">
            <button
              onClick={(e) => { e.stopPropagation(); copyTestCase(); }}
              className="px-3 py-1.5 text-sm bg-white/10 hover:bg-white/20 text-white rounded-lg transition-colors flex items-center gap-2"
            >
              {copied ? '✓ Copied' : '📋 Copy Test Case'}
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

// Test cases list component
const TestCasesList: React.FC<{ testCases: RTCTestCase[] }> = ({ testCases }) => {
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [filter, setFilter] = useState<{ priority: string | null; type: string | null }>({ priority: null, type: null });
  
  // Get unique priorities and types using reduce
  const priorities = testCases.reduce<string[]>((acc, tc) => {
    if (!acc.includes(tc.priority)) acc.push(tc.priority);
    return acc;
  }, []);
  const types = testCases.reduce<string[]>((acc, tc) => {
    if (!acc.includes(tc.type)) acc.push(tc.type);
    return acc;
  }, []);
  
  // Filter test cases
  const filteredCases = testCases.filter(tc => {
    if (filter.priority && tc.priority !== filter.priority) return false;
    if (filter.type && tc.type !== filter.type) return false;
    return true;
  });
  
  return (
    <div className="space-y-4">
      {/* Filter controls */}
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-white/50 text-sm">Filter by:</span>
        
        {/* Priority filter */}
        <select
          value={filter.priority || ''}
          onChange={(e) => setFilter({ ...filter, priority: e.target.value || null })}
          className="bg-black/50 border border-white/20 text-white text-sm rounded-lg px-3 py-1.5"
        >
          <option value="">All Priorities</option>
          {priorities.map(p => (
            <option key={p} value={p}>{p}</option>
          ))}
        </select>
        
        {/* Type filter */}
        <select
          value={filter.type || ''}
          onChange={(e) => setFilter({ ...filter, type: e.target.value || null })}
          className="bg-black/50 border border-white/20 text-white text-sm rounded-lg px-3 py-1.5"
        >
          <option value="">All Types</option>
          {types.map(t => (
            <option key={t} value={t}>{t}</option>
          ))}
        </select>
        
        <span className="text-white/30 text-sm ml-auto">
          Showing {filteredCases.length} of {testCases.length} test cases
        </span>
      </div>
      
      {/* Test cases */}
      <div className="space-y-2">
        {filteredCases.map((testCase) => (
          <TestCaseCard
            key={testCase.id}
            testCase={testCase}
            isExpanded={expandedId === testCase.id}
            onToggle={() => setExpandedId(expandedId === testCase.id ? null : testCase.id)}
          />
        ))}
      </div>
    </div>
  );
};

// Coverage summary component
const CoverageSummary: React.FC<{ data: RTCCoverageSummary }> = ({ data }) => {
  const coverageColor = data.coverage_percentage >= 80 
    ? 'text-green-400' 
    : data.coverage_percentage >= 60 
    ? 'text-yellow-400' 
    : 'text-red-400';
  
  return (
    <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
      {/* Coverage percentage */}
      <div className="col-span-2 md:col-span-3 bg-black/30 border border-white/10 rounded-lg p-4 text-center">
        <div className={`text-4xl font-bold ${coverageColor}`}>
          {data.coverage_percentage}%
        </div>
        <div className="text-white/50 text-sm mt-1">Overall Coverage</div>
        <div className="text-white/30 text-xs mt-1">
          {data.requirements_covered} of {data.requirements_total} requirements covered
        </div>
      </div>
      
      {/* Metrics */}
      <div className="bg-black/30 border border-white/10 rounded-lg p-4 text-center">
        <div className="text-2xl font-bold text-blue-400">{data.edge_cases_covered}</div>
        <div className="text-white/50 text-xs mt-1">Edge Cases</div>
      </div>
      
      <div className="bg-black/30 border border-white/10 rounded-lg p-4 text-center">
        <div className="text-2xl font-bold text-orange-400">{data.negative_scenarios}</div>
        <div className="text-white/50 text-xs mt-1">Negative Scenarios</div>
      </div>
      
      <div className="bg-black/30 border border-white/10 rounded-lg p-4 text-center">
        <div className="text-2xl font-bold text-purple-400">{data.integration_points}</div>
        <div className="text-white/50 text-xs mt-1">Integration Points</div>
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
                  <span className="text-white/50 text-sm">Coverage:</span>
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
              <div className="px-4 pb-4 space-y-4 border-t border-white/10 pt-4">
                {/* Overall feedback */}
                {review.feedback && (
                  <div>
                    <h5 className="text-white/50 text-sm font-medium mb-2">Overall Feedback</h5>
                    <p className="text-white text-sm">{review.feedback}</p>
                  </div>
                )}
                
                {/* Review comments */}
                {review.comments && review.comments.length > 0 && (
                  <div>
                    <h5 className="text-white/50 text-sm font-medium mb-2">
                      Review Comments ({review.comments.length})
                    </h5>
                    <div className="space-y-2">
                      {review.comments.map((comment: RTCReviewComment, cIndex: number) => (
                        <div 
                          key={cIndex}
                          className="bg-black/30 rounded-lg p-3 border-l-2 border-l-orange-500"
                        >
                          <div className="flex items-center gap-2 mb-2">
                            <SeverityBadge severity={comment.severity} />
                            <CategoryBadge category={comment.category} />
                            <span className="text-white/30 text-xs ml-auto">{comment.test_case_id}</span>
                          </div>
                          <p className="text-white text-sm">{comment.issue}</p>
                          <p className="text-green-400 text-xs mt-2">
                            💡 {comment.recommendation}
                          </p>
                        </div>
                      ))}
                    </div>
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
  status: 'approved' | 'pending_review';
  revisionCount: number;
  testCasesCount: number;
  coverageScore?: number;
  onApprove?: () => void;
  onRequestRevision?: () => void;
  onExport?: () => void;
}> = ({ status, revisionCount, testCasesCount, coverageScore, onApprove, onRequestRevision, onExport }) => {
  const isApproved = status === 'approved';
  
  return (
    <div className={`rounded-lg p-6 border ${
      isApproved 
        ? 'bg-green-500/10 border-green-500/30' 
        : 'bg-yellow-500/10 border-yellow-500/30'
    }`}>
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-3">
            <span className={`w-10 h-10 rounded-full flex items-center justify-center ${
              isApproved ? 'bg-green-500/20 text-green-400' : 'bg-yellow-500/20 text-yellow-400'
            }`}>
              {isApproved ? '✓' : '⏳'}
            </span>
            <div>
              <h3 className="text-white font-semibold text-lg">
                {isApproved ? 'Test Cases Approved' : 'Pending Review'}
              </h3>
              <p className="text-white/50 text-sm">
                {isApproved 
                  ? 'Regression test cases have been approved and are ready for execution'
                  : 'Test cases are awaiting Senior Tester review'
                }
              </p>
            </div>
          </div>
          
          <div className="mt-4 flex items-center gap-6">
            <div>
              <span className="text-white/50 text-xs">Test Cases</span>
              <div className="text-white font-bold">{testCasesCount}</div>
            </div>
            <div>
              <span className="text-white/50 text-xs">Revisions</span>
              <div className="text-white font-bold">{revisionCount}</div>
            </div>
            {coverageScore !== undefined && (
              <div>
                <span className="text-white/50 text-xs">Coverage</span>
                <div className={`font-bold ${
                  coverageScore >= 80 ? 'text-green-400' : 
                  coverageScore >= 60 ? 'text-yellow-400' : 'text-red-400'
                }`}>
                  {coverageScore}%
                </div>
              </div>
            )}
          </div>
        </div>
        
        <div className="flex flex-col gap-2">
          {onExport && (
            <button
              onClick={onExport}
              className="px-4 py-2 bg-white/10 hover:bg-white/20 text-white rounded-lg transition-colors text-sm flex items-center gap-2"
            >
              📥 Export
            </button>
          )}
          {!isApproved && onApprove && (
            <button
              onClick={onApprove}
              className="px-4 py-2 bg-green-500 hover:bg-green-600 text-white rounded-lg transition-colors text-sm"
            >
              Approve
            </button>
          )}
          {!isApproved && onRequestRevision && (
            <button
              onClick={onRequestRevision}
              className="px-4 py-2 bg-yellow-500/20 hover:bg-yellow-500/30 text-yellow-400 rounded-lg transition-colors text-sm"
            >
              Request Revision
            </button>
          )}
        </div>
      </div>
    </div>
  );
};

// Main TestingWorkflow component
export const TestingWorkflow: React.FC<TestingWorkflowProps> = ({
  output,
  onApprove,
  onRequestRevision,
  onExportTestCases
}) => {
  const [activeTab, setActiveTab] = useState<string>('test_cases');
  
  // Extract sections by type
  const getSection = (type: string) => output.sections.find(s => s.type === type);
  
  const gatheredInfoSection = getSection('gathered_info_table');
  const testCasesSection = getSection('test_cases_list');
  const coverageSection = getSection('coverage_summary');
  const reviewSection = getSection('review_timeline');
  const statusSection = getSection('status_card');
  
  const tabs = [
    { id: 'test_cases', label: 'Test Cases', icon: '🧪', count: output.test_cases_count },
    { id: 'gathered_info', label: 'Gathered Info', icon: '📋', disabled: !gatheredInfoSection },
    { id: 'coverage', label: 'Coverage', icon: '📊', disabled: !coverageSection },
    { id: 'reviews', label: 'Reviews', icon: '📝', count: reviewSection?.data?.length || 0 }
  ];
  
  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white flex items-center gap-3">
            <span className="w-10 h-10 bg-purple-500/20 text-purple-400 rounded-lg flex items-center justify-center">
              🧪
            </span>
            Testing Workflow
          </h2>
          <p className="text-white/50 text-sm mt-1">
            Regression Test Case Generation and Review
          </p>
        </div>
        
        {/* Quick stats */}
        <div className="flex items-center gap-4">
          <div className="text-right">
            <div className="text-white font-bold">{output.test_cases_count}</div>
            <div className="text-white/50 text-xs">Test Cases</div>
          </div>
          <div className="text-right">
            <div className="text-white font-bold">{output.revision_count}</div>
            <div className="text-white/50 text-xs">Revisions</div>
          </div>
          {output.coverage_score !== undefined && (
            <div className="text-right">
              <div className={`font-bold ${
                output.coverage_score >= 80 ? 'text-green-400' : 
                output.coverage_score >= 60 ? 'text-yellow-400' : 'text-red-400'
              }`}>
                {output.coverage_score}%
              </div>
              <div className="text-white/50 text-xs">Coverage</div>
            </div>
          )}
        </div>
      </div>
      
      {/* Status card */}
      <StatusCard
        status={output.status}
        revisionCount={output.revision_count}
        testCasesCount={output.test_cases_count}
        coverageScore={output.coverage_score}
        onApprove={onApprove}
        onRequestRevision={onRequestRevision}
        onExport={onExportTestCases}
      />
      
      {/* Tabs */}
      <div className="flex items-center gap-2 border-b border-white/10 pb-2">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            onClick={() => !tab.disabled && setActiveTab(tab.id)}
            disabled={tab.disabled}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors flex items-center gap-2 ${
              activeTab === tab.id
                ? 'bg-white/10 text-white'
                : tab.disabled
                ? 'text-white/20 cursor-not-allowed'
                : 'text-white/50 hover:text-white hover:bg-white/5'
            }`}
          >
            <span>{tab.icon}</span>
            {tab.label}
            {tab.count !== undefined && tab.count > 0 && (
              <span className="px-2 py-0.5 bg-white/10 rounded-full text-xs">
                {tab.count}
              </span>
            )}
          </button>
        ))}
      </div>
      
      {/* Tab content */}
      <div className="min-h-[400px]">
        {activeTab === 'test_cases' && testCasesSection && (
          <TestCasesList testCases={testCasesSection.data} />
        )}
        
        {activeTab === 'gathered_info' && gatheredInfoSection && (
          <div className="bg-black/20 border border-white/10 rounded-lg p-4">
            <GatheredInfoTable data={gatheredInfoSection.data} />
          </div>
        )}
        
        {activeTab === 'coverage' && coverageSection && (
          <CoverageSummary data={coverageSection.data} />
        )}
        
        {activeTab === 'reviews' && reviewSection && (
          <ReviewTimeline reviews={reviewSection.data} />
        )}
      </div>
    </div>
  );
};

export default TestingWorkflow;
