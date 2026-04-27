"use client";

import React, { useState } from 'react';
import { StatusBadge } from '../shared/StatusBadge';
import { Timeline, TimelineEvent } from '../shared/Timeline';
import { Card, CardBody } from '../shared/Card';

interface AgentMetrics {
  tasks_completed: number;
  tasks_failed: number;
  messages_sent: number;
  current_task?: string;
}

interface AgentInfo {
  name: string;
  type: string;
  icon: string;
  color: string;
  description: string;
  state: 'idle' | 'working' | 'completed' | 'error' | 'blocked';
  metrics: AgentMetrics;
}

const AGENT_CONFIGS: Record<string, Omit<AgentInfo, 'state' | 'metrics'>> = {
  business_analyst: {
    name: 'Business Analyst',
    type: 'business_analyst',
    description: 'Analyzes requirements and generates user stories',
    icon: '📋',
    color: '#2B6CB0',
  },
  architect: {
    name: 'Architect Agent',
    type: 'architect',
    description: 'Creates system design and architecture documents',
    icon: '🏗️',
    color: '#2C7A7B',
  },
  developer: {
    name: 'Developer Agent',
    type: 'developer',
    description: 'Generates code based on requirements and design',
    icon: '💻',
    color: '#276749',
  },
  qa: {
    name: 'QA Agent',
    type: 'qa',
    description: 'Creates test cases and performs quality assurance',
    icon: '🧪',
    color: '#553C9A',
  },
  devops: {
    name: 'DevOps Agent',
    type: 'devops',
    description: 'Handles deployment and CI/CD configuration',
    icon: '🚀',
    color: '#2D3748',
  },
  security: {
    name: 'Security Agent',
    type: 'security',
    description: 'Analyzes security vulnerabilities and risks',
    icon: '🔒',
    color: '#C53030',
  },
  code_review: {
    name: 'Code Review Agent',
    type: 'code_review',
    description: 'Reviews code quality and suggests improvements',
    icon: '🔍',
    color: '#744210',
  },
};

// Mock data for demo
const mockAgents: AgentInfo[] = Object.values(AGENT_CONFIGS).map((config, index) => ({
  ...config,
  state: index < 3 ? 'working' : index === 3 ? 'completed' : 'idle',
  metrics: {
    tasks_completed: Math.floor(Math.random() * 15),
    tasks_failed: Math.floor(Math.random() * 2),
    messages_sent: Math.floor(Math.random() * 30),
    current_task: index < 3 ? `Processing ${config.name.toLowerCase()} tasks...` : undefined,
  },
}));

const mockTimelineEvents: TimelineEvent[] = [
  {
    id: '1',
    title: 'Business Analyst Started',
    description: 'Analyzing project requirements and generating user stories',
    timestamp: '2 minutes ago',
    status: 'completed',
    icon: '📋',
  },
  {
    id: '2',
    title: 'Architect Agent Working',
    description: 'Creating system architecture and design documents',
    timestamp: '1 minute ago',
    status: 'active',
    icon: '🏗️',
  },
  {
    id: '3',
    title: 'Developer Agent Queued',
    description: 'Waiting for design documents to complete',
    timestamp: 'Just now',
    status: 'pending',
    icon: '💻',
  },
];

const AgentDashboard: React.FC = () => {
  const [agents] = useState<AgentInfo[]>(mockAgents);
  const [timelineEvents] = useState<TimelineEvent[]>(mockTimelineEvents);

  const activeCount = agents.filter(a => a.state === 'working').length;
  const idleCount = agents.filter(a => a.state === 'idle').length;
  const errorCount = agents.filter(a => a.state === 'error').length;
  const completedCount = agents.filter(a => a.state === 'completed').length;

  const getStatusVariant = (state: AgentInfo['state']) => {
    switch (state) {
      case 'working': return 'running';
      case 'completed': return 'completed';
      case 'error': return 'failed';
      case 'idle': return 'pending';
      default: return 'warning';
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div>
        <h2 className="text-3xl font-bold text-gray-900 mb-2">Agent Dashboard</h2>
        <p className="text-gray-600">Real-time monitoring of AI agents in your SDLC workflow</p>
      </div>

      {/* System Overview Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
        <MetricCard
          label="Total Agents"
          value={agents.length.toString()}
          icon="🤖"
          color="#0062E6"
        />
        <MetricCard
          label="Active"
          value={activeCount.toString()}
          icon="🔵"
          color="#3182ce"
        />
        <MetricCard
          label="Completed"
          value={completedCount.toString()}
          icon="🟢"
          color="#48bb78"
        />
        <MetricCard
          label="Idle"
          value={idleCount.toString()}
          icon="⚪"
          color="#a0aec0"
        />
        <MetricCard
          label="Errors"
          value={errorCount.toString()}
          icon="🔴"
          color="#e53e3e"
        />
      </div>

      {/* Agent Cards Grid */}
      <div>
        <h3 className="text-xl font-semibold text-gray-900 mb-4">🤖 Agent Status</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {agents.map((agent) => (
            <AgentCard key={agent.type} agent={agent} getStatusVariant={getStatusVariant} />
          ))}
        </div>
      </div>

      {/* Activity Feed and Quick Metrics */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Activity Timeline */}
        <div className="lg:col-span-2">
          <Card>
            <CardBody>
              <h3 className="text-xl font-semibold text-gray-900 mb-4">📜 Activity Feed</h3>
              <Timeline events={timelineEvents} />
            </CardBody>
          </Card>
        </div>

        {/* Quick Metrics */}
        <div>
          <Card>
            <CardBody>
              <h3 className="text-xl font-semibold text-gray-900 mb-4">📈 Quick Metrics</h3>
              <div className="space-y-3">
                <QuickMetric label="Projects" value="3" icon="📁" />
                <QuickMetric label="Workflows" value="2" icon="🔄" />
                <QuickMetric label="Queue Size" value="5" icon="📋" />
                <QuickMetric label="Uptime" value="Active" icon="⏱️" />
              </div>
            </CardBody>
          </Card>
        </div>
      </div>
    </div>
  );
};

// Metric Card Component
const MetricCard: React.FC<{ label: string; value: string; icon: string; color: string }> = ({
  label,
  value,
  icon,
  color,
}) => (
  <div
    className="glass-card rounded-xl p-4 text-center border-2 transition-all duration-300 hover:scale-105 hover:shadow-lg"
    style={{ borderColor: `${color}30` }}
  >
    <div className="text-3xl mb-2">{icon}</div>
    <div className="text-2xl font-bold mb-1" style={{ color }}>
      {value}
    </div>
    <div className="text-xs text-gray-600 uppercase tracking-wide">{label}</div>
  </div>
);

// Agent Card Component
const AgentCard: React.FC<{
  agent: AgentInfo;
  getStatusVariant: (state: AgentInfo['state']) => any;
}> = ({ agent, getStatusVariant }) => {
  const totalTasks = agent.metrics.tasks_completed + agent.metrics.tasks_failed;
  const progress = totalTasks > 0 ? (agent.metrics.tasks_completed / totalTasks) * 100 : 0;

  return (
    <div style={{ borderLeftColor: agent.color }} className="border-l-4 rounded-xl">
      <Card className="transition-all duration-300 hover:scale-[1.02] hover:shadow-xl animate-slide-in">
        <CardBody>
          {/* Agent Header */}
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-3">
              <span className="text-2xl">{agent.icon}</span>
              <div>
                <h3 className="font-semibold text-gray-900">{agent.name}</h3>
                <p className="text-xs text-gray-500">{agent.description}</p>
              </div>
            </div>
            <StatusBadge variant={getStatusVariant(agent.state)} showPulse={agent.state === 'working'}>
              {agent.state}
            </StatusBadge>
          </div>

          {/* Current Task */}
          {agent.metrics.current_task && (
            <div className="mb-4 p-3 bg-gray-50 rounded-lg border border-gray-200">
              <p className="text-xs text-gray-500 mb-1">Current Task:</p>
              <p className="text-sm text-gray-700 truncate">{agent.metrics.current_task}</p>
            </div>
          )}

          {/* Metrics */}
          <div className="flex items-center justify-between mb-4 text-sm">
            <div className="flex items-center gap-1">
              <span className="text-green-600">✓</span>
              <span className="font-semibold text-gray-900">{agent.metrics.tasks_completed}</span>
              <span className="text-gray-500">completed</span>
            </div>
            <div className="flex items-center gap-1">
              <span className="text-red-600">✗</span>
              <span className="font-semibold text-gray-900">{agent.metrics.tasks_failed}</span>
              <span className="text-gray-500">failed</span>
            </div>
            <div className="flex items-center gap-1">
              <span className="text-blue-600">📨</span>
              <span className="font-semibold text-gray-900">{agent.metrics.messages_sent}</span>
            </div>
          </div>

          {/* Progress Bar */}
          <div className="flex items-center gap-3">
            <div className="flex-1 h-2 bg-gray-200 rounded-full overflow-hidden">
              <div
                className="h-full rounded-full transition-all duration-500"
                style={{
                  width: `${progress}%`,
                  background: agent.color,
                }}
              />
            </div>
            <span className="text-xs font-semibold text-gray-600 min-w-[3rem] text-right">
              {Math.round(progress)}%
            </span>
          </div>
        </CardBody>
      </Card>
    </div>
  );
};

// Quick Metric Component
const QuickMetric: React.FC<{ label: string; value: string; icon: string }> = ({
  label,
  value,
  icon,
}) => (
  <div className="flex items-center gap-3 p-3 bg-gray-50 rounded-lg border border-gray-200 hover:border-blue-300 transition-colors">
    <span className="text-xl">{icon}</span>
    <div className="flex-1">
      <div className="text-lg font-semibold text-gray-900">{value}</div>
      <div className="text-xs text-gray-500">{label}</div>
    </div>
  </div>
);

export default AgentDashboard;
