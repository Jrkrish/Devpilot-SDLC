/**
 * HLDWorkflow Component
 * Displays the High Level Design generation workflow output
 * 
 * Features:
 * - Gathered Requirements display (key-value table)
 * - HLD Document display (markdown)
 * - Review History timeline
 * - Final Status card
 * - Revision tracking
 */

'use client';

import React, { useState } from 'react';
import { MarkdownRenderer } from '@/components/shared/MarkdownRenderer';

// Types for HLD workflow output
interface GatheredRequirements {
  sector: string;
  drivers: string;
  functionalities: string;
  non_functional_requirements: string;
  channels: string;
  application_type: string;
  cloud: string;
  architecture_style: string;
  technology_choice: string;
  architecture_decisions?: string;
  others?: string;
}

interface ReviewComment {
  category: string;
  severity: 'CRITICAL' | 'MAJOR' | 'MINOR';
  comment: string;
  recommendation?: string;
}

interface ReviewOutput {
  status: 'SATISFIED' | 'ENHANCE';
  alignment_score: number;
  review_comments: ReviewComment[];
  summary: string;
  ready_for_next_phase: boolean;
}

interface HLDSection {
  id: string;
  title: string;
  type: 'key_value' | 'markdown' | 'review_timeline' | 'status_card';
  data: any;
}

interface HLDWorkflowOutput {
  type: string;
  status: 'complete' | 'pending_review';
  revision_count: number;
  sections: HLDSection[];
}

interface HLDWorkflowProps {
  output: HLDWorkflowOutput;
  onApprove?: () => void;
  onRequestRevision?: () => void;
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
    'Deployment': 'bg-orange-500/20 text-orange-400'
  };
  
  return (
    <span className={`px-2 py-0.5 text-xs font-medium rounded ${colors[category] || 'bg-gray-500/20 text-gray-400'}`}>
      {category}
    </span>
  );
};

// Requirements table component
const RequirementsTable: React.FC<{ data: Record<string, string> }> = ({ data }) => {
  return (
    <div className="overflow-x-auto">
      <table className="w-full">
        <tbody className="divide-y divide-white/10">
          {Object.entries(data).map(([key, value]) => (
            <tr key={key} className="hover:bg-white/5">
              <td className="py-3 px-4 text-white/50 font-medium whitespace-nowrap w-1/3">
                {key.replace(/_/g, ' ')}
              </td>
              <td className="py-3 px-4 text-white">
                {value || <span className="text-white/30 italic">Not specified</span>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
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
                <p className="text-white/70 text-sm mt-3 mb-4">{review.summary}</p>
                
                {review.comments && review.comments.length > 0 && (
                  <div className="space-y-2">
                    <h5 className="text-white/50 text-xs uppercase tracking-wide">Review Comments</h5>
                    {review.comments.map((comment: ReviewComment, cIndex: number) => (
                      <div key={cIndex} className="bg-white/5 rounded-lg p-3">
                        <div className="flex items-center gap-2 mb-2">
                          <CategoryBadge category={comment.category} />
                          <SeverityBadge severity={comment.severity} />
                        </div>
                        <p className="text-white/80 text-sm">{comment.comment}</p>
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
const StatusCard: React.FC<{ data: any; onApprove?: () => void; onRequestRevision?: () => void }> = ({ 
  data, 
  onApprove, 
  onRequestRevision 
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
              {isApproved ? 'Design Approved' : 'Pending Review'}
            </h4>
            <p className="text-white/50 mt-1">{data.summary}</p>
          </div>
        </div>
        
        <div className="text-right">
          <div className="text-3xl font-bold text-white">{data.score}%</div>
          <div className="text-white/50 text-sm">Alignment Score</div>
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
      
      {/* Action buttons */}
      {!isApproved && (onApprove || onRequestRevision) && (
        <div className="mt-6 flex gap-3">
          {onApprove && (
            <button
              onClick={onApprove}
              className="flex-1 px-4 py-2 bg-green-500/20 hover:bg-green-500/30 text-green-400 rounded-lg font-medium transition-colors"
            >
              Approve Design
            </button>
          )}
          {onRequestRevision && (
            <button
              onClick={onRequestRevision}
              className="flex-1 px-4 py-2 bg-yellow-500/20 hover:bg-yellow-500/30 text-yellow-400 rounded-lg font-medium transition-colors"
            >
              Request Revision
            </button>
          )}
        </div>
      )}
    </div>
  );
};

// Main HLD Workflow component
export const HLDWorkflow: React.FC<HLDWorkflowProps> = ({ 
  output, 
  onApprove, 
  onRequestRevision 
}) => {
  const [activeSection, setActiveSection] = useState<string>(output.sections[0]?.id || '');
  
  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-emerald-500 to-teal-500 flex items-center justify-center text-2xl shadow-lg">
            🏗️
          </div>
          <div>
            <h2 className="text-xl font-bold text-white">High Level Design</h2>
            <div className="flex items-center gap-2 mt-1">
              <span className={`px-2 py-0.5 text-xs rounded ${
                output.status === 'complete' 
                  ? 'bg-green-500/20 text-green-400' 
                  : 'bg-yellow-500/20 text-yellow-400'
              }`}>
                {output.status === 'complete' ? 'Complete' : 'In Progress'}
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
              {section.type === 'key_value' && (
                <RequirementsTable data={section.data} />
              )}
              
              {section.type === 'markdown' && (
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
                />
              )}
            </div>
          </div>
        </div>
      ))}
    </div>
  );
};

export default HLDWorkflow;
