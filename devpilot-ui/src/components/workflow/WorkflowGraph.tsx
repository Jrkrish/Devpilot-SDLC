"use client";

import React, { useState } from 'react';
import { Card, CardBody } from '../shared/Card';
import { StatusBadge } from '../shared/StatusBadge';

type NodeStatus = 'completed' | 'active' | 'pending' | 'error';

interface WorkflowNode {
  id: string;
  label: string;
  icon: string;
  status: NodeStatus;
  agent: string;
  description: string;
}

const workflowNodes: WorkflowNode[] = [
  {
    id: '1',
    label: 'Requirements',
    icon: '📋',
    status: 'completed',
    agent: 'BA Agent',
    description: 'Gather and analyze project requirements',
  },
  {
    id: '2',
    label: 'User Stories',
    icon: '📖',
    status: 'completed',
    agent: 'BA Agent',
    description: 'Generate user stories from requirements',
  },
  {
    id: '3',
    label: 'Design',
    icon: '🏗️',
    status: 'active',
    agent: 'Architect',
    description: 'Create system architecture and design',
  },
  {
    id: '4',
    label: 'Code',
    icon: '💻',
    status: 'pending',
    agent: 'Developer',
    description: 'Generate code from design documents',
  },
  {
    id: '5',
    label: 'Security',
    icon: '🔒',
    status: 'pending',
    agent: 'Security',
    description: 'Analyze security vulnerabilities',
  },
  {
    id: '6',
    label: 'Tests',
    icon: '🧪',
    status: 'pending',
    agent: 'QA Agent',
    description: 'Create comprehensive test cases',
  },
  {
    id: '7',
    label: 'QA',
    icon: '✅',
    status: 'pending',
    agent: 'QA Agent',
    description: 'Execute tests and verify quality',
  },
  {
    id: '8',
    label: 'Deploy',
    icon: '🚀',
    status: 'pending',
    agent: 'DevOps',
    description: 'Deploy to production environment',
  },
];

const WorkflowGraph: React.FC = () => {
  const [selectedNode, setSelectedNode] = useState<WorkflowNode | null>(null);

  const getStatusVariant = (status: NodeStatus) => {
    switch (status) {
      case 'completed': return 'completed';
      case 'active': return 'running';
      case 'error': return 'failed';
      default: return 'pending';
    }
  };

  const getNodeColor = (status: NodeStatus) => {
    switch (status) {
      case 'completed': return { bg: 'bg-green-50', border: 'border-green-500', text: 'text-green-700' };
      case 'active': return { bg: 'bg-blue-50', border: 'border-blue-500', text: 'text-blue-700' };
      case 'error': return { bg: 'bg-red-50', border: 'border-red-500', text: 'text-red-700' };
      default: return { bg: 'bg-gray-50', border: 'border-gray-300', text: 'text-gray-600' };
    }
  };

  const completedCount = workflowNodes.filter(n => n.status === 'completed').length;
  const activeCount = workflowNodes.filter(n => n.status === 'active').length;
  const pendingCount = workflowNodes.filter(n => n.status === 'pending').length;
  const progress = Math.round((completedCount / workflowNodes.length) * 100);

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div>
        <h2 className="text-3xl font-bold text-gray-900 mb-2">Workflow Graph</h2>
        <p className="text-gray-600">Visual representation of your SDLC workflow with real-time status</p>
      </div>

      {/* Legend */}
      <Card>
        <CardBody>
          <div className="flex items-center gap-6 flex-wrap">
            <div className="flex items-center gap-2">
              <div className="w-3 h-3 bg-green-500 rounded-full"></div>
              <span className="text-sm text-gray-700">Completed</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-3 h-3 bg-blue-500 rounded-full animate-pulse"></div>
              <span className="text-sm text-gray-700">Active</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-3 h-3 bg-gray-300 rounded-full"></div>
              <span className="text-sm text-gray-700">Pending</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-3 h-3 bg-red-500 rounded-full"></div>
              <span className="text-sm text-gray-700">Error</span>
            </div>
          </div>
        </CardBody>
      </Card>

      {/* Workflow Visualization */}
      <Card>
        <CardBody>
          <div className="space-y-6">
            {/* Row 1: Requirements → User Stories → Design */}
            <div className="flex items-center justify-center gap-4">
              {workflowNodes.slice(0, 3).map((node, index) => (
                <React.Fragment key={node.id}>
                  <WorkflowNodeCard
                    node={node}
                    getNodeColor={getNodeColor}
                    onClick={() => setSelectedNode(node)}
                    isSelected={selectedNode?.id === node.id}
                  />
                  {index < 2 && (
                    <div className="flex items-center">
                      <div
                        className={`w-12 h-0.5 ${
                          node.status === 'completed' ? 'bg-green-500' : 'bg-gray-300'
                        }`}
                      ></div>
                      <div
                        className={`w-0 h-0 border-t-4 border-b-4 border-l-8 border-transparent ${
                          node.status === 'completed' ? 'border-l-green-500' : 'border-l-gray-300'
                        }`}
                      ></div>
                    </div>
                  )}
                </React.Fragment>
              ))}
            </div>

            {/* Connectors from Design to Code and Security */}
            <div className="flex justify-center">
              <div className="relative w-[600px] h-16">
                <svg width="600" height="64" className="absolute inset-0">
                  {/* Line to Code */}
                  <path
                    d="M 300 0 L 300 32 L 150 32 L 150 64"
                    stroke="#d1d5db"
                    strokeWidth="2"
                    fill="none"
                    markerEnd="url(#arrowgray)"
                  />
                  {/* Line to Security */}
                  <path
                    d="M 300 0 L 300 32 L 450 32 L 450 64"
                    stroke="#d1d5db"
                    strokeWidth="2"
                    fill="none"
                    markerEnd="url(#arrowgray)"
                  />
                  <defs>
                    <marker
                      id="arrowgray"
                      markerWidth="10"
                      markerHeight="10"
                      refX="5"
                      refY="3"
                      orient="auto"
                      markerUnits="strokeWidth"
                    >
                      <path d="M0,0 L0,6 L6,3 z" fill="#d1d5db" />
                    </marker>
                  </defs>
                </svg>
              </div>
            </div>

            {/* Row 2: Code + Security */}
            <div className="flex items-center justify-center gap-24">
              {workflowNodes.slice(3, 5).map((node) => (
                <WorkflowNodeCard
                  key={node.id}
                  node={node}
                  getNodeColor={getNodeColor}
                  onClick={() => setSelectedNode(node)}
                  isSelected={selectedNode?.id === node.id}
                />
              ))}
            </div>

            {/* Connectors from Code and Security to Tests */}
            <div className="flex justify-center">
              <div className="relative w-[600px] h-16">
                <svg width="600" height="64" className="absolute inset-0">
                  {/* Line from Code to Tests */}
                  <path
                    d="M 150 0 L 150 32 L 100 32 L 100 64"
                    stroke="#d1d5db"
                    strokeWidth="2"
                    fill="none"
                    markerEnd="url(#arrowgray)"
                  />
                  {/* Line from Security to Tests */}
                  <path
                    d="M 450 0 L 450 32 L 100 32 L 100 64"
                    stroke="#d1d5db"
                    strokeWidth="2"
                    fill="none"
                    markerEnd="url(#arrowgray)"
                  />
                </svg>
              </div>
            </div>

            {/* Row 3: Tests → QA → Deploy */}
            <div className="flex items-center justify-center gap-4">
              {workflowNodes.slice(5, 8).map((node, index) => (
                <React.Fragment key={node.id}>
                  <WorkflowNodeCard
                    node={node}
                    getNodeColor={getNodeColor}
                    onClick={() => setSelectedNode(node)}
                    isSelected={selectedNode?.id === node.id}
                  />
                  {index < 2 && (
                    <div className="flex items-center">
                      <div className="w-12 h-0.5 bg-gray-300"></div>
                      <div className="w-0 h-0 border-t-4 border-b-4 border-l-8 border-transparent border-l-gray-300"></div>
                    </div>
                  )}
                </React.Fragment>
              ))}
            </div>
          </div>
        </CardBody>
      </Card>

      {/* Selected Node Details */}
      {selectedNode && (
        <Card>
          <CardBody>
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Stage Details</h3>
            <div className="flex items-start gap-4">
              <span className="text-4xl">{selectedNode.icon}</span>
              <div className="flex-1">
                <div className="flex items-center gap-3 mb-2">
                  <h4 className="text-xl font-semibold text-gray-900">{selectedNode.label}</h4>
                  <StatusBadge variant={getStatusVariant(selectedNode.status)}>
                    {selectedNode.status}
                  </StatusBadge>
                </div>
                <p className="text-sm text-gray-600 mb-2">{selectedNode.description}</p>
                <p className="text-sm text-gray-500">
                  <span className="font-medium">Assigned Agent:</span> {selectedNode.agent}
                </p>
              </div>
            </div>
          </CardBody>
        </Card>
      )}

      {/* Workflow Statistics */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card>
          <CardBody>
            <div className="text-center">
              <div className="text-3xl font-bold text-green-600 mb-1">{completedCount}</div>
              <div className="text-sm text-gray-600">Completed Stages</div>
            </div>
          </CardBody>
        </Card>
        <Card>
          <CardBody>
            <div className="text-center">
              <div className="text-3xl font-bold text-blue-600 mb-1">{activeCount}</div>
              <div className="text-sm text-gray-600">Active Stage</div>
            </div>
          </CardBody>
        </Card>
        <Card>
          <CardBody>
            <div className="text-center">
              <div className="text-3xl font-bold text-gray-600 mb-1">{pendingCount}</div>
              <div className="text-sm text-gray-600">Pending Stages</div>
            </div>
          </CardBody>
        </Card>
        <Card>
          <CardBody>
            <div className="text-center">
              <div className="text-3xl font-bold text-purple-600 mb-1">{progress}%</div>
              <div className="text-sm text-gray-600">Progress</div>
            </div>
          </CardBody>
        </Card>
      </div>
    </div>
  );
};

// Workflow Node Card Component
const WorkflowNodeCard: React.FC<{
  node: WorkflowNode;
  getNodeColor: (status: NodeStatus) => { bg: string; border: string; text: string };
  onClick: () => void;
  isSelected: boolean;
}> = ({ node, getNodeColor, onClick, isSelected }) => {
  const colors = getNodeColor(node.status);
  const isPulse = node.status === 'active';

  return (
    <div
      className={`
        px-4 py-3 rounded-lg border-2 shadow-md min-w-[160px] cursor-pointer
        ${colors.bg} ${colors.border} ${colors.text}
        ${isPulse ? 'animate-pulse ring-4 ring-blue-300' : ''}
        ${isSelected ? 'ring-4 ring-purple-300' : ''}
        transition-all duration-300 hover:shadow-lg hover:scale-105
      `}
      onClick={onClick}
    >
      <div className="text-center">
        <div className="text-3xl mb-1">{node.icon}</div>
        <div className="font-semibold text-sm">{node.label}</div>
        <div className="text-xs text-gray-500 mt-1">{node.agent}</div>
      </div>
    </div>
  );
};

export default WorkflowGraph;
