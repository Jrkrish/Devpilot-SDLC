/**
 * Observability Dashboard Component
 * Shows deployment metrics, event timeline, pending approvals, and emergency controls
 */

'use client';

import React, { useState, useEffect, useCallback } from 'react';
import toast from 'react-hot-toast';

// Types
interface DeploymentStats {
  total_deployments: number;
  succeeded: number;
  failed: number;
  rolled_back: number;
  success_rate: number;
  avg_deployment_time_ms: number;
}

interface DeploymentEvent {
  event_type: string;
  severity: string;
  message: string;
  timestamp: string;
  deployment_id?: string;
  epic_key?: string;
  agent_id?: string;
  data: Record<string, unknown>;
  duration_ms?: number;
}

interface PendingApproval {
  request_id: string;
  deployment_id: string;
  epic_key: string;
  reason: string;
  description: string;
  requested_by: string;
  requested_at: string;
  expires_at: string;
  status: string;
  context: Record<string, unknown>;
}

interface EmergencyStop {
  stop_id: string;
  deployment_id: string;
  triggered_by: string;
  triggered_at: string;
  reason: string;
}

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const ObservabilityDashboard: React.FC = () => {
  const [stats, setStats] = useState<DeploymentStats | null>(null);
  const [events, setEvents] = useState<DeploymentEvent[]>([]);
  const [pendingApprovals, setPendingApprovals] = useState<PendingApproval[]>([]);
  const [emergencyStops, setEmergencyStops] = useState<EmergencyStop[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'overview' | 'events' | 'approvals'>('overview');
  const [selectedSeverity, setSelectedSeverity] = useState<string>('all');

  // Fetch all data
  const fetchData = useCallback(async () => {
    try {
      const [statsRes, eventsRes, approvalsRes, stopsRes] = await Promise.all([
        fetch(`${API_BASE}/api/deploy/stats`),
        fetch(`${API_BASE}/api/deploy/events?limit=50`),
        fetch(`${API_BASE}/api/deploy/approvals/pending`),
        fetch(`${API_BASE}/api/deploy/emergency-stops`),
      ]);

      if (statsRes.ok) setStats(await statsRes.json());
      if (eventsRes.ok) setEvents(await eventsRes.json());
      if (approvalsRes.ok) setPendingApprovals(await approvalsRes.json());
      if (stopsRes.ok) setEmergencyStops(await stopsRes.json());
    } catch (error) {
      console.error('Failed to fetch observability data:', error);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
    // Refresh every 10 seconds
    const interval = setInterval(fetchData, 10000);
    return () => clearInterval(interval);
  }, [fetchData]);

  // Handle approval actions
  const handleApprove = async (requestId: string) => {
    try {
      const response = await fetch(`${API_BASE}/api/deploy/approvals/${requestId}/approve`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reviewer: 'admin', notes: 'Approved from dashboard' }),
      });
      
      if (response.ok) {
        toast.success('Deployment approved');
        fetchData();
      } else {
        toast.error('Failed to approve');
      }
    } catch {
      toast.error('Error approving deployment');
    }
  };

  const handleDeny = async (requestId: string) => {
    const reason = prompt('Enter denial reason:');
    if (!reason) return;

    try {
      const response = await fetch(`${API_BASE}/api/deploy/approvals/${requestId}/deny`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reviewer: 'admin', notes: reason }),
      });
      
      if (response.ok) {
        toast.success('Deployment denied');
        fetchData();
      } else {
        toast.error('Failed to deny');
      }
    } catch {
      toast.error('Error denying deployment');
    }
  };

  // Handle emergency stop
  const handleEmergencyStop = async () => {
    const reason = prompt('Enter reason for emergency stop:');
    if (!reason) return;

    try {
      const response = await fetch(`${API_BASE}/api/deploy/emergency-stop/global`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          triggered_by: 'admin',
          reason,
          global_stop: true,
        }),
      });
      
      if (response.ok) {
        toast.success('Emergency stop triggered');
        fetchData();
      } else {
        toast.error('Failed to trigger emergency stop');
      }
    } catch {
      toast.error('Error triggering emergency stop');
    }
  };

  // Severity color mapping
  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'critical': return 'text-red-500 bg-red-500/10 border-red-500/30';
      case 'error': return 'text-orange-500 bg-orange-500/10 border-orange-500/30';
      case 'warning': return 'text-yellow-500 bg-yellow-500/10 border-yellow-500/30';
      case 'info': return 'text-blue-500 bg-blue-500/10 border-blue-500/30';
      default: return 'text-gray-500 bg-gray-500/10 border-gray-500/30';
    }
  };

  // Event type icon
  const getEventIcon = (eventType: string) => {
    if (eventType.includes('success')) return '✅';
    if (eventType.includes('fail')) return '❌';
    if (eventType.includes('started')) return '🚀';
    if (eventType.includes('approval')) return '📋';
    if (eventType.includes('rollback')) return '⏪';
    if (eventType.includes('emergency')) return '🚨';
    if (eventType.includes('health')) return '💓';
    return '📌';
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-2 border-violet-500 border-t-transparent" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white flex items-center gap-3">
            <span className="text-3xl">📊</span>
            Observability Dashboard
          </h2>
          <p className="text-white/50 mt-1">Monitor deployments, approvals, and system health</p>
        </div>
        
        {/* Emergency Stop Button */}
        <button
          onClick={handleEmergencyStop}
          className="px-4 py-2 bg-red-500/20 text-red-400 border border-red-500/30 rounded-lg hover:bg-red-500/30 transition-all flex items-center gap-2"
        >
          🚨 Emergency Stop
        </button>
      </div>

      {/* Active Emergency Stops */}
      {emergencyStops.length > 0 && (
        <div className="bg-red-500/10 border border-red-500/30 rounded-xl p-4">
          <h3 className="text-red-400 font-semibold mb-2 flex items-center gap-2">
            🚨 Active Emergency Stops
          </h3>
          {emergencyStops.map((stop) => (
            <div key={stop.stop_id} className="bg-red-500/10 rounded-lg p-3 mt-2">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-white font-medium">{stop.reason}</p>
                  <p className="text-white/50 text-sm">
                    Triggered by {stop.triggered_by} at {new Date(stop.triggered_at).toLocaleString()}
                  </p>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Tabs */}
      <div className="flex gap-2 border-b border-white/10 pb-2">
        {(['overview', 'events', 'approvals'] as const).map((tab) => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            className={`px-4 py-2 rounded-lg transition-all ${
              activeTab === tab
                ? 'bg-violet-500/20 text-violet-400'
                : 'text-white/50 hover:text-white hover:bg-white/5'
            }`}
          >
            {tab.charAt(0).toUpperCase() + tab.slice(1)}
            {tab === 'approvals' && pendingApprovals.length > 0 && (
              <span className="ml-2 px-2 py-0.5 bg-orange-500 text-white text-xs rounded-full">
                {pendingApprovals.length}
              </span>
            )}
          </button>
        ))}
      </div>

      {/* Overview Tab */}
      {activeTab === 'overview' && stats && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="bg-white/5 border border-white/10 rounded-xl p-4">
            <p className="text-white/50 text-sm">Total Deployments</p>
            <p className="text-3xl font-bold text-white">{stats.total_deployments}</p>
          </div>
          <div className="bg-emerald-500/10 border border-emerald-500/30 rounded-xl p-4">
            <p className="text-emerald-400 text-sm">Succeeded</p>
            <p className="text-3xl font-bold text-emerald-400">{stats.succeeded}</p>
          </div>
          <div className="bg-red-500/10 border border-red-500/30 rounded-xl p-4">
            <p className="text-red-400 text-sm">Failed</p>
            <p className="text-3xl font-bold text-red-400">{stats.failed}</p>
          </div>
          <div className="bg-yellow-500/10 border border-yellow-500/30 rounded-xl p-4">
            <p className="text-yellow-400 text-sm">Success Rate</p>
            <p className="text-3xl font-bold text-yellow-400">
              {(stats.success_rate * 100).toFixed(1)}%
            </p>
          </div>
          <div className="bg-violet-500/10 border border-violet-500/30 rounded-xl p-4 col-span-2">
            <p className="text-violet-400 text-sm">Average Deploy Time</p>
            <p className="text-3xl font-bold text-violet-400">
              {stats.avg_deployment_time_ms > 0 
                ? `${(stats.avg_deployment_time_ms / 1000).toFixed(1)}s` 
                : 'N/A'}
            </p>
          </div>
          <div className="bg-orange-500/10 border border-orange-500/30 rounded-xl p-4 col-span-2">
            <p className="text-orange-400 text-sm">Rolled Back</p>
            <p className="text-3xl font-bold text-orange-400">{stats.rolled_back}</p>
          </div>
        </div>
      )}

      {/* Events Tab */}
      {activeTab === 'events' && (
        <div className="space-y-4">
          {/* Severity Filter */}
          <div className="flex gap-2">
            {['all', 'critical', 'error', 'warning', 'info'].map((sev) => (
              <button
                key={sev}
                onClick={() => setSelectedSeverity(sev)}
                className={`px-3 py-1 rounded-lg text-sm transition-all ${
                  selectedSeverity === sev
                    ? 'bg-violet-500/20 text-violet-400'
                    : 'text-white/50 hover:text-white bg-white/5'
                }`}
              >
                {sev.charAt(0).toUpperCase() + sev.slice(1)}
              </button>
            ))}
          </div>

          {/* Event List */}
          <div className="space-y-2 max-h-96 overflow-y-auto">
            {events
              .filter((e) => selectedSeverity === 'all' || e.severity === selectedSeverity)
              .map((event, index) => (
                <div
                  key={index}
                  className={`p-4 rounded-lg border ${getSeverityColor(event.severity)}`}
                >
                  <div className="flex items-start justify-between">
                    <div className="flex items-center gap-3">
                      <span className="text-xl">{getEventIcon(event.event_type)}</span>
                      <div>
                        <p className="text-white font-medium">{event.message}</p>
                        <p className="text-white/50 text-sm">{event.event_type}</p>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="text-white/50 text-sm">
                        {new Date(event.timestamp).toLocaleString()}
                      </p>
                      {event.duration_ms && (
                        <p className="text-white/30 text-xs">
                          {(event.duration_ms / 1000).toFixed(1)}s
                        </p>
                      )}
                    </div>
                  </div>
                  {event.epic_key && (
                    <p className="text-white/40 text-xs mt-2">Epic: {event.epic_key}</p>
                  )}
                </div>
              ))}
            {events.length === 0 && (
              <p className="text-white/50 text-center py-8">No events recorded yet</p>
            )}
          </div>
        </div>
      )}

      {/* Approvals Tab */}
      {activeTab === 'approvals' && (
        <div className="space-y-4">
          {pendingApprovals.length === 0 ? (
            <div className="text-center py-12 bg-white/5 rounded-xl">
              <p className="text-4xl mb-4">✅</p>
              <p className="text-white/50">No pending approvals</p>
            </div>
          ) : (
            pendingApprovals.map((approval) => (
              <div
                key={approval.request_id}
                className="bg-orange-500/10 border border-orange-500/30 rounded-xl p-6"
              >
                <div className="flex items-start justify-between mb-4">
                  <div>
                    <h4 className="text-white font-semibold flex items-center gap-2">
                      <span>📋</span>
                      {approval.description}
                    </h4>
                    <p className="text-white/50 text-sm mt-1">
                      Epic: {approval.epic_key} • Reason: {approval.reason}
                    </p>
                    <p className="text-white/30 text-xs mt-1">
                      Requested by {approval.requested_by} at{' '}
                      {new Date(approval.requested_at).toLocaleString()}
                    </p>
                  </div>
                  <div className="text-right">
                    <p className="text-orange-400 text-sm">
                      Expires: {new Date(approval.expires_at).toLocaleString()}
                    </p>
                  </div>
                </div>

                {/* Context */}
                {approval.context && Object.keys(approval.context).length > 0 && (
                  <div className="bg-black/20 rounded-lg p-3 mb-4">
                    <pre className="text-xs text-white/60 overflow-x-auto">
                      {JSON.stringify(approval.context, null, 2)}
                    </pre>
                  </div>
                )}

                {/* Actions */}
                <div className="flex gap-3">
                  <button
                    onClick={() => handleApprove(approval.request_id)}
                    className="px-4 py-2 bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 rounded-lg hover:bg-emerald-500/30 transition-all flex items-center gap-2"
                  >
                    ✅ Approve
                  </button>
                  <button
                    onClick={() => handleDeny(approval.request_id)}
                    className="px-4 py-2 bg-red-500/20 text-red-400 border border-red-500/30 rounded-lg hover:bg-red-500/30 transition-all flex items-center gap-2"
                  >
                    ❌ Deny
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
};

export default ObservabilityDashboard;
