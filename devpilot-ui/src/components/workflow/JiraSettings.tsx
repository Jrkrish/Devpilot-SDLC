'use client';

import React, { useState, useEffect } from 'react';
import { jiraService } from '@/lib/integrations/jira';

interface JiraConfig {
  domain: string;
  email: string;
  apiToken: string;
  projectKey: string;
}

export default function JiraSettings() {
  const [config, setConfig] = useState<JiraConfig>({
    domain: 'sdlcproject.atlassian.net',
    email: '',
    apiToken: '',
    projectKey: 'DEV',
  });
  const [isConfigured, setIsConfigured] = useState(false);
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState<{ success: boolean; message: string } | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    // Load saved configuration
    const savedConfig = localStorage.getItem('jiraConfig');
    if (savedConfig) {
      try {
        const parsed = JSON.parse(savedConfig);
        setConfig(parsed);
        setIsConfigured(true);
        // Configure the service
        jiraService.configure(parsed);
      } catch (error) {
        console.error('Failed to load Jira config:', error);
      }
    }
  }, []);

  const handleSave = async () => {
    setSaving(true);
    setTestResult(null);

    try {
      // Validate inputs
      if (!config.domain || !config.email || !config.apiToken || !config.projectKey) {
        setTestResult({
          success: false,
          message: 'All fields are required',
        });
        setSaving(false);
        return;
      }

      // Save to localStorage
      localStorage.setItem('jiraConfig', JSON.stringify(config));
      
      // Configure the service
      jiraService.configure(config);
      
      setIsConfigured(true);
      setTestResult({
        success: true,
        message: 'Configuration saved successfully!',
      });
    } catch (error) {
      setTestResult({
        success: false,
        message: `Failed to save: ${error instanceof Error ? error.message : 'Unknown error'}`,
      });
    } finally {
      setSaving(false);
    }
  };

  const handleTestConnection = async () => {
    setTesting(true);
    setTestResult(null);

    try {
      // Configure the service first
      jiraService.configure(config);
      
      console.log('Testing Jira connection with domain:', config.domain);
      
      // Test the connection
      const result = await jiraService.testConnection();
      
      setTestResult({
        success: result.success,
        message: result.success 
          ? '✅ Successfully connected to Jira!' 
          : result.message || '❌ Connection failed. Please check your credentials.',
      });
    } catch (error) {
      console.error('Test connection error:', error);
      setTestResult({
        success: false,
        message: `Connection failed: ${error instanceof Error ? error.message : 'Unknown error'}`,
      });
    } finally {
      setTesting(false);
    }
  };

  const handleClear = () => {
    localStorage.removeItem('jiraConfig');
    setConfig({
      domain: '',
      email: '',
      apiToken: '',
      projectKey: '',
    });
    setIsConfigured(false);
    setTestResult(null);
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3 mb-8">
        <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-violet-600 to-[#0065FF] flex items-center justify-center text-2xl shadow-lg shadow-violet-500/20">
          ⚙️
        </div>
        <div>
          <h2 className="text-2xl font-bold text-white">Jira Integration Settings</h2>
          <p className="text-[#8b949e] text-sm">Configure your Atlassian Jira connection</p>
        </div>
      </div>

      <div className="bg-[#1c2128] border border-[#30363d] rounded-xl p-6 space-y-6">
        {/* Status Badge */}
        <div className="flex items-center justify-between pb-4 border-b border-[#30363d]">
          <h3 className="text-lg font-semibold text-white">Connection Status</h3>
          <span className={`px-3 py-1 rounded-full text-xs font-semibold ${
            isConfigured 
              ? 'bg-green-500/10 text-green-400 border border-green-500/20' 
              : 'bg-yellow-500/10 text-yellow-400 border border-yellow-500/20'
          }`}>
            {isConfigured ? '✓ Configured' : '⚠ Not Configured'}
          </span>
        </div>

        {/* Configuration Form */}
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-[#c9d1d9] mb-2">
              Jira Domain
            </label>
            <input
              type="text"
              value={config.domain}
              onChange={(e) => setConfig({ ...config, domain: e.target.value })}
              placeholder="yourcompany.atlassian.net"
              className="w-full px-4 py-2.5 bg-[#0d1117] border border-[#30363d] rounded-lg text-white placeholder-[#6e7681] focus:outline-none focus:ring-2 focus:ring-[#0052CC] focus:border-transparent"
            />
            <p className="mt-1 text-xs text-[#8b949e]">
              Your Jira instance domain (without https://)
            </p>
          </div>

          <div>
            <label className="block text-sm font-medium text-[#c9d1d9] mb-2">
              Email Address
            </label>
            <input
              type="email"
              value={config.email}
              onChange={(e) => setConfig({ ...config, email: e.target.value })}
              placeholder="your.email@company.com"
              className="w-full px-4 py-2.5 bg-[#0d1117] border border-[#30363d] rounded-lg text-white placeholder-[#6e7681] focus:outline-none focus:ring-2 focus:ring-[#0052CC] focus:border-transparent"
            />
            <p className="mt-1 text-xs text-[#8b949e]">
              Your Jira account email address
            </p>
          </div>

          <div>
            <label className="block text-sm font-medium text-[#c9d1d9] mb-2">
              API Token
            </label>
            <input
              type="password"
              value={config.apiToken}
              onChange={(e) => setConfig({ ...config, apiToken: e.target.value })}
              placeholder="Your Jira API token"
              className="w-full px-4 py-2.5 bg-[#0d1117] border border-[#30363d] rounded-lg text-white placeholder-[#6e7681] focus:outline-none focus:ring-2 focus:ring-[#0052CC] focus:border-transparent"
            />
            <p className="mt-1 text-xs text-[#8b949e]">
              Generate an API token from{' '}
              <a 
                href="https://id.atlassian.com/manage-profile/security/api-tokens" 
                target="_blank" 
                rel="noopener noreferrer"
                className="text-[#58a6ff] hover:underline"
              >
                Atlassian Account Settings
              </a>
            </p>
          </div>

          <div>
            <label className="block text-sm font-medium text-[#c9d1d9] mb-2">
              Project Key
            </label>
            <input
              type="text"
              value={config.projectKey}
              onChange={(e) => setConfig({ ...config, projectKey: e.target.value.toUpperCase() })}
              placeholder="DEV"
              className="w-full px-4 py-2.5 bg-[#0d1117] border border-[#30363d] rounded-lg text-white placeholder-[#6e7681] focus:outline-none focus:ring-2 focus:ring-[#0052CC] focus:border-transparent"
            />
            <p className="mt-1 text-xs text-[#8b949e]">
              The Jira project key where issues will be created
            </p>
          </div>
        </div>

        {/* Test Result */}
        {testResult && (
          <div className={`p-4 rounded-lg border ${
            testResult.success
              ? 'bg-green-500/5 border-green-500/20 text-green-400'
              : 'bg-red-500/5 border-red-500/20 text-red-400'
          }`}>
            <div className="flex items-center gap-2">
              {testResult.success ? '✓' : '✗'}
              <span className="font-medium">{testResult.message}</span>
            </div>
          </div>
        )}

        {/* Action Buttons */}
        <div className="flex gap-3 pt-4 border-t border-[#30363d]">
          <button
            onClick={handleTestConnection}
            disabled={testing || !config.domain || !config.email || !config.apiToken || !config.projectKey}
            className="flex items-center gap-2 px-4 py-2.5 bg-[#30363d] hover:bg-[#3d444d] text-white font-medium rounded-lg transition-all disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {testing ? (
              <>
                <svg className="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                </svg>
                Testing...
              </>
            ) : (
              <>
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                </svg>
                Test Connection
              </>
            )}
          </button>

          <button
            onClick={handleSave}
            disabled={saving || !config.domain || !config.email || !config.apiToken || !config.projectKey}
            className="flex items-center gap-2 px-4 py-2.5 bg-[#0052CC] hover:bg-[#0065FF] text-white font-semibold rounded-lg transition-all disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {saving ? (
              <>
                <svg className="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                </svg>
                Saving...
              </>
            ) : (
              <>
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                </svg>
                Save Configuration
              </>
            )}
          </button>

          {isConfigured && (
            <button
              onClick={handleClear}
              className="flex items-center gap-2 px-4 py-2.5 bg-red-500/10 hover:bg-red-500/20 text-red-400 font-medium rounded-lg transition-all border border-red-500/20"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
              </svg>
              Clear Configuration
            </button>
          )}
        </div>
      </div>

      {/* Instructions */}
      <div className="bg-[#1c2128] border border-[#30363d] rounded-xl p-6">
        <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
          <svg className="w-5 h-5 text-[#58a6ff]" fill="currentColor" viewBox="0 0 20 20">
            <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clipRule="evenodd" />
          </svg>
          How to Get Your Jira API Token
        </h3>
        <ol className="space-y-2 text-sm text-[#8b949e]">
          <li className="flex gap-2">
            <span className="text-[#58a6ff] font-semibold">1.</span>
            <span>Visit <a href="https://id.atlassian.com/manage-profile/security/api-tokens" target="_blank" rel="noopener noreferrer" className="text-[#58a6ff] hover:underline">Atlassian Account Settings</a></span>
          </li>
          <li className="flex gap-2">
            <span className="text-[#58a6ff] font-semibold">2.</span>
            <span>Click "Create API token"</span>
          </li>
          <li className="flex gap-2">
            <span className="text-[#58a6ff] font-semibold">3.</span>
            <span>Give it a label (e.g., "DevPilot Integration")</span>
          </li>
          <li className="flex gap-2">
            <span className="text-[#58a6ff] font-semibold">4.</span>
            <span>Copy the token and paste it above</span>
          </li>
          <li className="flex gap-2">
            <span className="text-[#58a6ff] font-semibold">5.</span>
            <span>Click "Test Connection" to verify, then "Save Configuration"</span>
          </li>
        </ol>
      </div>

      {/* Security Notice */}
      <div className="bg-yellow-500/5 border border-yellow-500/20 rounded-xl p-4">
        <div className="flex gap-3">
          <svg className="w-5 h-5 text-yellow-400 flex-shrink-0 mt-0.5" fill="currentColor" viewBox="0 0 20 20">
            <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
          </svg>
          <div>
            <h4 className="text-sm font-semibold text-yellow-400 mb-1">Security Notice</h4>
            <p className="text-xs text-yellow-300/80">
              Your Jira credentials are stored locally in your browser. Never share your API token with anyone. 
              For production use, consider using environment variables or a secure backend service.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
