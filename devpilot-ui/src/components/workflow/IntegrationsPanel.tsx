"use client";

import React, { useState } from 'react';
import { StatusBadge } from '../shared/StatusBadge';
import { Card, CardBody } from '../shared/Card';
import { Button } from '../shared/Button';
import { Input } from '../shared/Input';

interface IntegrationConfig {
  enabled: boolean;
  status: 'connected' | 'disconnected' | 'error' | 'testing';
  config: Record<string, any>;
}

interface IntegrationField {
  name: string;
  label: string;
  type: 'text' | 'password';
  placeholder: string;
}

interface IntegrationOption {
  name: string;
  label: string;
  default: boolean;
}

interface Integration {
  type: string;
  name: string;
  description: string;
  icon: string;
  color: string;
  fields: IntegrationField[];
  options?: IntegrationOption[];
  events?: string[];
}

const INTEGRATIONS: Integration[] = [
  {
    type: 'slack',
    name: 'Slack',
    description: 'Send notifications and approval requests to Slack channels',
    icon: '💬',
    color: '#4A154B',
    fields: [
      { name: 'bot_token', label: 'Bot Token', type: 'password', placeholder: 'xoxb-...' },
      { name: 'channel', label: 'Default Channel', type: 'text', placeholder: '#devpilot' },
    ],
    options: [
      { name: 'notify_stages', label: 'Send stage notifications', default: true },
      { name: 'request_approvals', label: 'Request approvals via Slack', default: false },
    ],
  },
  {
    type: 'jira',
    name: 'Jira',
    description: 'Create epics and stories from generated artifacts',
    icon: '📋',
    color: '#0052CC',
    fields: [
      { name: 'base_url', label: 'Jira URL', type: 'text', placeholder: 'https://your-domain.atlassian.net' },
      { name: 'email', label: 'Email', type: 'text', placeholder: 'your@email.com' },
      { name: 'api_token', label: 'API Token', type: 'password', placeholder: '' },
      { name: 'project_key', label: 'Project Key', type: 'text', placeholder: 'PROJ' },
    ],
    options: [
      { name: 'auto_create_epic', label: 'Auto-create epic for projects', default: true },
      { name: 'create_stories', label: 'Create stories from user stories', default: true },
    ],
  },
  {
    type: 'github',
    name: 'GitHub',
    description: 'Commit code, create branches, and open pull requests',
    icon: '🐙',
    color: '#24292E',
    fields: [
      { name: 'token', label: 'Personal Access Token', type: 'password', placeholder: 'ghp_...' },
      { name: 'owner', label: 'Repository Owner', type: 'text', placeholder: 'username' },
      { name: 'repository', label: 'Repository Name', type: 'text', placeholder: 'my-repo' },
      { name: 'default_branch', label: 'Default Branch', type: 'text', placeholder: 'main' },
    ],
    options: [
      { name: 'auto_create_pr', label: 'Auto-create PR on code generation', default: true },
      { name: 'auto_commit', label: 'Auto-commit changes', default: false },
    ],
  },
  {
    type: 'webhook',
    name: 'Webhooks',
    description: 'Send events to custom endpoints for other integrations',
    icon: '🔔',
    color: '#F59E0B',
    fields: [
      { name: 'url', label: 'Webhook URL', type: 'text', placeholder: 'https://your-endpoint.com/webhook' },
      { name: 'secret', label: 'Secret (for HMAC)', type: 'password', placeholder: 'optional' },
    ],
    events: [
      'project_created',
      'user_stories_generated',
      'design_completed',
      'code_generated',
      'tests_generated',
      'stage_completed',
      'approval_required',
    ],
  },
];

const IntegrationsPanel: React.FC = () => {
  const [integrations, setIntegrations] = useState<Record<string, IntegrationConfig>>({
    slack: { enabled: false, status: 'disconnected', config: {} },
    jira: { enabled: false, status: 'disconnected', config: {} },
    github: { enabled: true, status: 'connected', config: { owner: 'demo', repository: 'project' } },
    webhook: { enabled: false, status: 'disconnected', config: {} },
  });

  const [expandedIntegration, setExpandedIntegration] = useState<string | null>('github');

  const toggleIntegration = (type: string) => {
    setIntegrations(prev => ({
      ...prev,
      [type]: {
        ...prev[type],
        enabled: !prev[type].enabled,
        status: prev[type].enabled ? 'disconnected' : prev[type].status,
      },
    }));
  };

  const testConnection = async (type: string) => {
    setIntegrations(prev => ({
      ...prev,
      [type]: { ...prev[type], status: 'testing' },
    }));

    // Simulate API call
    setTimeout(() => {
      const success = Math.random() > 0.3;
      setIntegrations(prev => ({
        ...prev,
        [type]: {
          ...prev[type],
          status: success ? 'connected' : 'error',
        },
      }));
    }, 1500);
  };

  const saveConfiguration = (type: string, config: Record<string, any>) => {
    setIntegrations(prev => ({
      ...prev,
      [type]: { ...prev[type], config },
    }));
  };

  const getStatusVariant = (status: IntegrationConfig['status']) => {
    switch (status) {
      case 'connected': return 'completed';
      case 'testing': return 'running';
      case 'error': return 'failed';
      default: return 'pending';
    }
  };

  const connectedCount = Object.values(integrations).filter(i => i.status === 'connected').length;

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div>
        <h2 className="text-3xl font-bold text-gray-900 mb-2">Integrations</h2>
        <p className="text-gray-600">Connect DevPilot with your favorite tools and services</p>
      </div>

      {/* Status Overview */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {INTEGRATIONS.map((integration) => {
          const intState = integrations[integration.type];
          const statusIcon = {
            connected: '🟢',
            disconnected: '🔴',
            error: '🟡',
            testing: '🔵',
          }[intState.status];

          return (
            <div
              key={integration.type}
              className="border-2 rounded-xl hover:scale-105 transition-all cursor-pointer"
              style={{ borderColor: `${integration.color}30` }}
            >
              <Card>
                <CardBody className="text-center">
                  <div className="text-3xl mb-2">{integration.icon}</div>
                  <div className="font-semibold text-gray-900 mb-1">{integration.name}</div>
                  <div className="text-xs text-gray-500 flex items-center justify-center gap-1">
                    <span>{statusIcon}</span>
                    <span>{intState.status}</span>
                  </div>
                </CardBody>
              </Card>
            </div>
          );
        })}
      </div>

      {/* Integration Configuration Cards */}
      <div className="space-y-4">
        {INTEGRATIONS.map((integration) => {
          const intState = integrations[integration.type];
          const isExpanded = expandedIntegration === integration.type;

          return (
            <Card key={integration.type} className="overflow-hidden">
              <CardBody>
                {/* Integration Header */}
                <div
                  className="flex items-center justify-between cursor-pointer mb-4"
                  onClick={() => setExpandedIntegration(isExpanded ? null : integration.type)}
                >
                  <div className="flex items-center gap-3">
                    <span className="text-3xl">{integration.icon}</span>
                    <div>
                      <h3 className="font-semibold text-gray-900 text-lg">{integration.name}</h3>
                      <p className="text-sm text-gray-500">{integration.description}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <StatusBadge variant={getStatusVariant(intState.status)}>
                      {intState.status}
                    </StatusBadge>
                    <span className="text-gray-400">
                      {isExpanded ? '▼' : '▶'}
                    </span>
                  </div>
                </div>

                {/* Expanded Configuration */}
                {isExpanded && (
                  <div className="space-y-4 animate-fade-in">
                    <div className="border-t border-gray-200 pt-4">
                      {/* Enable Toggle */}
                      <div className="flex items-center justify-between mb-4">
                        <label className="text-sm font-medium text-gray-700">Enable Integration</label>
                        <button
                          onClick={() => toggleIntegration(integration.type)}
                          className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                            intState.enabled ? 'bg-blue-600' : 'bg-gray-300'
                          }`}
                        >
                          <span
                            className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                              intState.enabled ? 'translate-x-6' : 'translate-x-1'
                            }`}
                          />
                        </button>
                      </div>

                      {intState.enabled && (
                        <>
                          {/* Configuration Fields */}
                          <div className="space-y-3 mb-4">
                            {integration.fields.map((field) => (
                              <div key={field.name}>
                                <label className="block text-sm font-medium text-gray-700 mb-1">
                                  {field.label}
                                </label>
                                <Input
                                  type={field.type}
                                  placeholder={field.placeholder}
                                  value={intState.config[field.name] || ''}
                                  onChange={(e) => {
                                    const newConfig = {
                                      ...intState.config,
                                      [field.name]: e.target.value,
                                    };
                                    saveConfiguration(integration.type, newConfig);
                                  }}
                                />
                              </div>
                            ))}
                          </div>

                          {/* Options */}
                          {integration.options && integration.options.length > 0 && (
                            <div className="mb-4">
                              <h4 className="text-sm font-medium text-gray-700 mb-2">Options</h4>
                              <div className="space-y-2">
                                {integration.options.map((option) => (
                                  <label key={option.name} className="flex items-center gap-2">
                                    <input
                                      type="checkbox"
                                      className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                                      defaultChecked={option.default}
                                    />
                                    <span className="text-sm text-gray-700">{option.label}</span>
                                  </label>
                                ))}
                              </div>
                            </div>
                          )}

                          {/* Events for Webhooks */}
                          {integration.events && (
                            <div className="mb-4">
                              <h4 className="text-sm font-medium text-gray-700 mb-2">Events to Send</h4>
                              <div className="grid grid-cols-2 gap-2">
                                {integration.events.map((event) => (
                                  <label key={event} className="flex items-center gap-2">
                                    <input
                                      type="checkbox"
                                      className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                                      defaultChecked
                                    />
                                    <span className="text-xs text-gray-700">{event}</span>
                                  </label>
                                ))}
                              </div>
                            </div>
                          )}

                          {/* Action Buttons */}
                          <div className="flex gap-3">
                            <Button
                              variant="primary"
                              onClick={() => testConnection(integration.type)}
                              disabled={intState.status === 'testing'}
                            >
                              {intState.status === 'testing' ? '🧪 Testing...' : '🧪 Test Connection'}
                            </Button>
                            <Button variant="secondary">
                              💾 Save Configuration
                            </Button>
                            <Button variant="ghost">
                              📜 View Events
                            </Button>
                          </div>
                        </>
                      )}
                    </div>
                  </div>
                )}
              </CardBody>
            </Card>
          );
        })}
      </div>

      {/* Help Section */}
      <Card>
        <CardBody>
          <h3 className="text-lg font-semibold text-gray-900 mb-4">ℹ️ Integration Setup Help</h3>
          <div className="space-y-4 text-sm text-gray-700">
            <div>
              <h4 className="font-semibold text-gray-900 mb-2">💬 Slack</h4>
              <ol className="list-decimal list-inside space-y-1 text-gray-600">
                <li>Create a Slack App at <a href="https://api.slack.com/apps" className="text-blue-600 hover:underline" target="_blank" rel="noopener noreferrer">api.slack.com/apps</a></li>
                <li>Add the <code className="bg-gray-100 px-1 rounded">chat:write</code> and <code className="bg-gray-100 px-1 rounded">chat:write.public</code> OAuth scopes</li>
                <li>Install the app to your workspace</li>
                <li>Copy the Bot Token (starts with <code className="bg-gray-100 px-1 rounded">xoxb-</code>)</li>
              </ol>
            </div>
            <div>
              <h4 className="font-semibold text-gray-900 mb-2">📋 Jira</h4>
              <ol className="list-decimal list-inside space-y-1 text-gray-600">
                <li>Go to Atlassian API Tokens page</li>
                <li>Create an API token</li>
                <li>Use your email and the token for authentication</li>
                <li>Find your project key in your Jira project settings</li>
              </ol>
            </div>
            <div>
              <h4 className="font-semibold text-gray-900 mb-2">🐙 GitHub</h4>
              <ol className="list-decimal list-inside space-y-1 text-gray-600">
                <li>Go to Settings → Developer Settings → Personal Access Tokens</li>
                <li>Generate a new token with <code className="bg-gray-100 px-1 rounded">repo</code> scope</li>
                <li>Enter the token along with your repository details</li>
              </ol>
            </div>
            <div>
              <h4 className="font-semibold text-gray-900 mb-2">🔔 Webhooks</h4>
              <ul className="list-disc list-inside space-y-1 text-gray-600">
                <li>Webhooks send JSON payloads with event data to your endpoint</li>
                <li>Use the secret for HMAC-SHA256 signature verification</li>
                <li>Events include <code className="bg-gray-100 px-1 rounded">X-DevPilot-Signature</code> and <code className="bg-gray-100 px-1 rounded">X-DevPilot-Event</code> headers</li>
              </ul>
            </div>
          </div>
        </CardBody>
      </Card>
    </div>
  );
};

export default IntegrationsPanel;
