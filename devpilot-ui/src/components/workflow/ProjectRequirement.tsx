/**
 * ProjectRequirement Component
 * Tab 1: Jira-first workflow - Fetch requirements from Jira Epic & Generate User Stories
 * 
 * Flow:
 * 1. User enters Jira Epic key (e.g., WD-1, DEV-1)
 * 2. System fetches Epic details from Jira
 * 3. Requirements are displayed from Jira
 * 4. User starts AI SDLC workflow
 * 5. User generates user stories (HITL review)
 * 6. Stories are pushed to Jira
 * 7. Proceed to Design phase
 */

'use client';

import React, { useState, useEffect } from 'react';
import { useWorkflowStore } from '@/lib/store/workflowStore';
import { useUIStore } from '@/lib/store/uiStore';
import { jiraWorkflowApi, GeneratedStory } from '@/lib/api/jiraWorkflow';
import toast from 'react-hot-toast';

interface JiraEpicDetails {
  key: string;
  summary: string;
  description: string;
  status: string;
  project: string;
}

interface JiraStory {
  key: string;
  summary: string;
  description: string;
  status: string;
}

type StoryViewState = 'initial' | 'generating' | 'review' | 'pushing' | 'complete' | 'loading';

export const ProjectRequirement: React.FC = () => {
  const { 
    epicKey, 
    setEpicKey, 
    executionId, 
    setExecutionId,
    currentPhase,
    setCurrentPhase,
    setProjectName,
    phaseResults,
    updatePhaseResults
  } = useWorkflowStore();
  
  const { setActiveTab } = useUIStore();
  
  // Requirements state
  const [loading, setLoading] = useState(false);
  const [fetchingEpic, setFetchingEpic] = useState(false);
  const [epicDetails, setEpicDetails] = useState<JiraEpicDetails | null>(null);
  const [inputEpicKey, setInputEpicKey] = useState(epicKey || '');
  const [workflowStarted, setWorkflowStarted] = useState(false);
  
  // User Stories state (merged from UserStories component)
  const [storyViewState, setStoryViewState] = useState<StoryViewState>('initial');
  const [generatedStories, setGeneratedStories] = useState<GeneratedStory[]>([]);
  const [createdJiraStories, setCreatedJiraStories] = useState<JiraStory[]>([]);
  const [editingIndex, setEditingIndex] = useState<number | null>(null);
  const [expandedStory, setExpandedStory] = useState<string | null>(null);
  const [showStoriesSection, setShowStoriesSection] = useState(false);

  // Jira domain for links
  const JIRA_DOMAIN = 'sdlcproject.atlassian.net';

  // Check if requirements phase is already complete (stories created)
  useEffect(() => {
    const reqPhase = phaseResults['requirements'];
    if (reqPhase && reqPhase.status === 'completed') {
      if (reqPhase.jiraIssues && reqPhase.jiraIssues.length > 0) {
        // Fetch actual story details from Jira
        const fetchStoryDetails = async () => {
          setStoryViewState('loading');
          const stories: JiraStory[] = [];
          
          for (const key of reqPhase.jiraIssues) {
            try {
              const issue = await jiraWorkflowApi.getIssue(key);
              stories.push({
                key: issue.key,
                summary: issue.summary,
                description: issue.description || '',
                status: issue.status || 'To Do'
              });
            } catch (error) {
              console.error(`Failed to fetch story ${key}:`, error);
              stories.push({
                key,
                summary: `Story ${key}`,
                description: 'Failed to load details',
                status: 'Unknown'
              });
            }
          }
          
          setCreatedJiraStories(stories);
          setStoryViewState('complete');
          setShowStoriesSection(true);
          setWorkflowStarted(true);
        };
        
        fetchStoryDetails();
      } else {
        // Phase marked complete but 0 stories created (likely a previous error).
        // Try to find stories from Jira directly via the epic.
        const fetchStoriesFromEpic = async () => {
          if (!epicKey) {
            // No epic, just show initial state so user can retry
            setStoryViewState('initial');
            setShowStoriesSection(true);
            setWorkflowStarted(true);
            return;
          }
          setStoryViewState('loading');
          try {
            const epicStories = await jiraWorkflowApi.getEpicStories(epicKey);
            if (epicStories && epicStories.length > 0) {
              const stories: JiraStory[] = epicStories.map((s: any) => ({
                key: s.key,
                summary: s.summary || `Story ${s.key}`,
                description: '',
                status: s.status || 'To Do'
              }));
              setCreatedJiraStories(stories);
              // Update phaseResults with the found stories
              updatePhaseResults({
                requirements: {
                  phase: 'requirements',
                  status: 'completed',
                  jiraIssues: stories.map(s => s.key)
                }
              });
              setStoryViewState('complete');
            } else {
              // No stories found in Jira either - show retry state
              setStoryViewState('initial');
            }
          } catch (err) {
            console.error('Failed to fetch stories from epic:', err);
            setStoryViewState('initial');
          }
          setShowStoriesSection(true);
          setWorkflowStarted(true);
        };
        fetchStoriesFromEpic();
      }
    }
  }, [phaseResults]);

  // Fetch Epic details from Jira
  const handleFetchEpic = async () => {
    if (!inputEpicKey.trim()) {
      toast.error('Please enter a Jira Epic key');
      return;
    }

    setFetchingEpic(true);
    try {
      const issue = await jiraWorkflowApi.getIssue(inputEpicKey.trim().toUpperCase());
      setEpicDetails({
        key: issue.key,
        summary: issue.summary,
        description: issue.description || 'No description provided',
        status: issue.status,
        project: issue.key.split('-')[0],
      });
      setEpicKey(inputEpicKey.trim().toUpperCase());
      setProjectName(issue.summary);
      toast.success(`Fetched Epic: ${issue.key}`);
    } catch (error: any) {
      toast.error(error.message || 'Failed to fetch Epic from Jira');
      setEpicDetails(null);
    } finally {
      setFetchingEpic(false);
    }
  };

  // Start AI SDLC Workflow
  const handleStartWorkflow = async () => {
    if (!epicKey) {
      toast.error('Please fetch a Jira Epic first');
      return;
    }

    setLoading(true);
    try {
      const execution = await jiraWorkflowApi.startFromEpic(epicKey);
      setExecutionId(execution.executionId);
      setCurrentPhase(execution.currentPhase);
      setWorkflowStarted(true);
      setShowStoriesSection(true);
      toast.success('SDLC Workflow initialized! Now generate user stories below.');
    } catch (error: any) {
      toast.error(error.message || 'Failed to start workflow');
    } finally {
      setLoading(false);
    }
  };

  // Generate stories for review (HITL - does NOT push to Jira)
  const handleGenerateStories = async () => {
    let execId = executionId;
    
    // If no executionId, start workflow first
    if (!execId && epicKey) {
      try {
        setStoryViewState('generating');
        const execution = await jiraWorkflowApi.startFromEpic(epicKey);
        setExecutionId(execution.executionId);
        execId = execution.executionId;
        setCurrentPhase(execution.currentPhase);
        toast.success('Workflow started!');
      } catch (error: any) {
        toast.error(error.message || 'Failed to start workflow');
        setStoryViewState('initial');
        return;
      }
    }

    if (!execId) {
      toast.error('Please start the workflow first');
      return;
    }

    setStoryViewState('generating');
    try {
      const response = await jiraWorkflowApi.generateStoriesPreview(execId, epicKey || undefined);
      setGeneratedStories(response.stories);
      setStoryViewState('review');
      toast.success(`Generated ${response.stories.length} user stories for review`);
    } catch (error: any) {
      toast.error(error.message || 'Failed to generate stories');
      setStoryViewState('initial');
    }
  };

  // Push reviewed stories to Jira (only when user confirms)
  const handlePushToJira = async () => {
    if (!executionId) {
      toast.error('No execution ID found');
      return;
    }

    if (generatedStories.length === 0) {
      toast.error('No stories to push');
      return;
    }

    setStoryViewState('pushing');
    try {
      const response = await jiraWorkflowApi.pushStoriesToJira(executionId, generatedStories, epicKey || undefined);
      
      if (response.success) {
        setCreatedJiraStories(response.createdIssues.map((key, i) => ({
          key,
          summary: generatedStories[i]?.title || `Story ${key}`,
          description: generatedStories[i]?.description || '',
          status: 'To Do'
        })));
        
        // Update requirements phase as completed (includes user stories)
        updatePhaseResults({
          requirements: {
            phase: 'requirements',
            status: 'completed',
            jiraIssues: response.createdIssues
          }
        });
        setCurrentPhase('design');
        setStoryViewState('complete');
        toast.success(response.message);
      }
    } catch (error: any) {
      toast.error(error.message || 'Failed to push stories to Jira');
      setStoryViewState('review');
    }
  };

  // Edit a story
  const handleEditStory = (index: number, field: keyof GeneratedStory, value: string | number) => {
    const updated = [...generatedStories];
    updated[index] = { ...updated[index], [field]: value };
    setGeneratedStories(updated);
  };

  // Remove a story
  const handleRemoveStory = (index: number) => {
    setGeneratedStories(generatedStories.filter((_, i) => i !== index));
    toast.success('Story removed');
  };

  // Add a new story
  const handleAddStory = () => {
    setGeneratedStories([
      ...generatedStories,
      {
        id: `story-${Date.now()}`,
        title: 'New User Story',
        description: 'As a user, I want to...',
        acceptanceCriteria: '- Given...\n- When...\n- Then...',
        storyPoints: 3
      }
    ]);
  };

  // Open Jira in new tab
  const openInJira = (issueKey: string) => {
    window.open(`https://${JIRA_DOMAIN}/browse/${issueKey}`, '_blank');
  };

  // Navigate to Design phase
  const handleProceedToDesign = () => {
    setActiveTab('design');
  };

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex items-center gap-4 mb-8">
        <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-violet-600 to-purple-600 flex items-center justify-center text-2xl shadow-xl shadow-violet-500/25">
          📋
        </div>
        <div>
          <h2 className="text-2xl font-bold text-white">Requirements & User Stories</h2>
          <p className="text-white/50 text-sm">Fetch requirements from Jira Epic and generate user stories</p>
        </div>
      </div>

      {/* Jira Epic Input Card */}
      <div className="bg-white/5 border border-white/10 rounded-2xl overflow-hidden">
        <div className="px-6 py-4 border-b border-white/5 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-blue-500/20 flex items-center justify-center">
              <svg className="w-4 h-4 text-blue-400" viewBox="0 0 24 24" fill="currentColor">
                <path d="M11.53 2.3L11.1 2.86c-.41.52-.78 1.09-1.11 1.69-.41.75-.77 1.54-1.07 2.35-.42 1.13-.73 2.3-.95 3.49-.16.88-.27 1.78-.33 2.68-.04.58-.06 1.16-.05 1.75.01.78.05 1.56.13 2.33.1.95.26 1.89.47 2.81.18.81.41 1.6.69 2.37.24.66.52 1.31.84 1.93l.38.73c.1.18.32.25.5.16l.13-.07c.17-.09.24-.3.16-.47l-.38-.73c-.3-.59-.56-1.2-.78-1.83-.26-.73-.47-1.48-.64-2.25-.2-.88-.35-1.78-.44-2.68-.08-.74-.12-1.48-.13-2.23-.01-.56.01-1.12.05-1.67.06-.87.17-1.73.33-2.58.21-1.15.51-2.28.91-3.36.29-.78.63-1.53 1.02-2.24.32-.58.68-1.13 1.07-1.64l.4-.52c.12-.16.09-.38-.07-.5-.15-.12-.37-.09-.49.07z"/>
                <path d="M12.47 2.3l.43.56c.39.52.75 1.07 1.07 1.64.39.71.73 1.46 1.02 2.24.4 1.08.7 2.21.91 3.36.16.85.27 1.71.33 2.58.04.55.06 1.11.05 1.67-.01.75-.05 1.49-.13 2.23-.09.9-.24 1.8-.44 2.68-.17.77-.38 1.52-.64 2.25-.22.63-.48 1.24-.78 1.83l-.38.73c-.08.17-.01.38.16.47l.13.07c.18.09.4.02.5-.16l.38-.73c.32-.62.6-1.27.84-1.93.28-.77.51-1.56.69-2.37.21-.92.37-1.86.47-2.81.08-.77.12-1.55.13-2.33.01-.59-.01-1.17-.05-1.75-.06-.9-.17-1.8-.33-2.68-.22-1.19-.53-2.36-.95-3.49-.3-.81-.66-1.6-1.07-2.35-.33-.6-.7-1.17-1.11-1.69l-.43-.56c-.12-.16-.34-.19-.5-.07-.15.12-.18.34-.06.5z"/>
              </svg>
            </div>
            <h3 className="text-lg font-semibold text-white">Connect to Jira</h3>
          </div>
          {epicDetails && (
            <button
              onClick={() => openInJira(epicDetails.key)}
              className="flex items-center gap-1.5 px-3 py-1.5 text-sm text-blue-400 hover:text-blue-300 hover:bg-blue-500/10 rounded-lg transition-all"
            >
              Open in Jira
              <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
              </svg>
            </button>
          )}
        </div>
        <div className="p-6">
          <div className="mb-4">
            <label className="block text-sm font-medium text-white/70 mb-2">
              Enter Jira Epic Key
            </label>
            <div className="flex gap-3">
              <input
                type="text"
                value={inputEpicKey}
                onChange={(e) => setInputEpicKey(e.target.value.toUpperCase())}
                placeholder="e.g., WD-1, DEV-1"
                className="flex-1 px-4 py-3 bg-white/5 border border-white/10 rounded-xl text-white placeholder-white/30 focus:outline-none focus:border-violet-500/50 focus:ring-2 focus:ring-violet-500/20 transition-all text-base font-mono"
                onKeyDown={(e) => e.key === 'Enter' && handleFetchEpic()}
              />
              <button
                onClick={handleFetchEpic}
                disabled={fetchingEpic}
                className="px-6 py-3 bg-gradient-to-r from-blue-600 to-blue-500 hover:from-blue-500 hover:to-blue-400 text-white font-semibold rounded-xl transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2 shadow-lg shadow-blue-500/25"
              >
                {fetchingEpic ? (
                  <>
                    <svg className="animate-spin w-5 h-5" fill="none" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                    </svg>
                    Fetching...
                  </>
                ) : (
                  <>
                    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                    </svg>
                    Fetch Epic
                  </>
                )}
              </button>
            </div>
            <p className="mt-2 text-xs text-white/30">
              Enter the Epic key containing your project requirements
            </p>
          </div>
        </div>
      </div>

      {/* Epic Details Card */}
      {epicDetails && (
        <div className="bg-white/5 border border-white/10 rounded-2xl overflow-hidden">
          <div className="px-6 py-4 border-b border-white/5 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-blue-500 to-blue-600 flex items-center justify-center">
                <span className="text-white font-bold text-sm">E</span>
              </div>
              <div>
                <h3 className="text-lg font-semibold text-white">{epicDetails.key}</h3>
                <p className="text-xs text-white/40">Epic • {epicDetails.project}</p>
              </div>
            </div>
            <span className={`px-3 py-1.5 rounded-full text-xs font-medium ${
              epicDetails.status === 'Done' ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/20' :
              epicDetails.status === 'In Progress' ? 'bg-blue-500/20 text-blue-400 border border-blue-500/20' :
              'bg-white/10 text-white/60 border border-white/10'
            }`}>
              {epicDetails.status}
            </span>
          </div>
          <div className="p-6">
            {/* Epic Summary */}
            <div className="mb-6">
              <h4 className="text-sm font-medium text-white/40 mb-2">Summary</h4>
              <p className="text-white text-lg font-medium">{epicDetails.summary}</p>
            </div>
            
            {/* Epic Description (Requirements) */}
            <div className="mb-6">
              <h4 className="text-sm font-medium text-white/40 mb-2">Requirements</h4>
              <div className="p-4 bg-black/20 border border-white/5 rounded-xl">
                <div className="text-white/70 whitespace-pre-wrap text-sm leading-relaxed">
                  {epicDetails.description}
                </div>
              </div>
            </div>

            {/* Workflow Actions */}
            {!workflowStarted ? (
              <div className="space-y-4">
                <div className="p-4 bg-gradient-to-r from-violet-500/10 to-purple-500/10 border border-violet-500/20 rounded-xl">
                  <h4 className="text-sm font-medium text-white mb-2 flex items-center gap-2">
                    <span className="text-lg">🤖</span>
                    AI SDLC Workflow
                  </h4>
                  <p className="text-xs text-white/50 mb-4">
                    Start the AI workflow to generate user stories, design documents, 
                    code, test cases, and more. All outputs sync to Jira.
                  </p>
                  <button
                    onClick={handleStartWorkflow}
                    disabled={loading}
                    className="w-full flex items-center justify-center gap-2 px-6 py-3.5 bg-gradient-to-r from-violet-600 to-purple-600 hover:from-violet-500 hover:to-purple-500 text-white font-semibold rounded-xl shadow-xl shadow-violet-500/25 transition-all disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    {loading ? (
                      <>
                        <svg className="animate-spin w-5 h-5" fill="none" viewBox="0 0 24 24">
                          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                        </svg>
                        Starting Workflow...
                      </>
                    ) : (
                      <>
                        🚀 Start AI SDLC Workflow
                      </>
                    )}
                  </button>
                </div>
              </div>
            ) : null}
          </div>
        </div>
      )}

      {/* User Stories Section - Shows after workflow is started */}
      {showStoriesSection && epicDetails && (
        <div className="bg-white/5 border border-white/10 rounded-2xl overflow-hidden">
          <div className="px-6 py-4 border-b border-white/5 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 rounded-lg bg-[#7B61FF]/20 flex items-center justify-center">
                <span className="text-lg">📝</span>
              </div>
              <h3 className="text-lg font-semibold text-white">User Stories</h3>
            </div>
            {storyViewState === 'complete' && (
              <span className="px-3 py-1 bg-green-500/20 text-green-400 text-sm rounded-full">
                Complete
              </span>
            )}
          </div>
          
          <div className="p-6">
            {/* Initial State - Generate Stories Button */}
            {storyViewState === 'initial' && (
              <div>
                <p className="text-white/50 mb-4">
                  The AI agent will analyze the Epic requirements and generate user stories. 
                  You'll be able to <strong className="text-white">review and edit</strong> them before pushing to Jira.
                </p>
                <button
                  onClick={handleGenerateStories}
                  className="w-full flex items-center justify-center gap-2 px-6 py-3 bg-gradient-to-r from-[#7B61FF] to-[#a78bfa] hover:from-[#6952e0] hover:to-[#9775fa] text-white font-semibold rounded-xl shadow-lg shadow-[#7B61FF]/20 transition-all"
                >
                  ✨ Generate User Stories
                </button>
              </div>
            )}

            {/* Generating State */}
            {storyViewState === 'generating' && (
              <div className="text-center py-8">
                <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-[#7B61FF]/20 flex items-center justify-center animate-pulse">
                  <svg className="animate-spin w-8 h-8 text-[#7B61FF]" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                  </svg>
                </div>
                <h3 className="text-lg font-semibold text-white mb-2">Generating User Stories...</h3>
                <p className="text-white/50">AI is analyzing the Epic and creating user stories</p>
              </div>
            )}

            {/* Review State - Show generated stories for editing (HITL) */}
            {storyViewState === 'review' && (
              <div className="space-y-4">
                <div className="flex items-center justify-between mb-4">
                  <p className="text-white/50 text-sm">
                    ⚠️ These stories are <strong className="text-yellow-400">NOT in Jira yet</strong>. Review and edit below.
                  </p>
                  <button
                    onClick={handleAddStory}
                    className="flex items-center gap-1 px-3 py-1.5 text-sm text-[#7B61FF] hover:bg-[#7B61FF]/10 rounded-lg transition-all"
                  >
                    <span>+</span> Add Story
                  </button>
                </div>
                
                <div className="space-y-3 max-h-[400px] overflow-y-auto pr-2">
                  {generatedStories.map((story, index) => (
                    <div key={story.id} className="bg-black/30 border border-white/10 rounded-xl p-4">
                      <div className="flex items-start justify-between mb-3">
                        <div className="flex items-center gap-2">
                          <div className="w-8 h-8 rounded-lg bg-[#7B61FF]/20 flex items-center justify-center">
                            <span className="text-[#7B61FF] font-bold text-sm">S</span>
                          </div>
                          <span className="text-xs text-white/30">Story {index + 1}</span>
                        </div>
                        <div className="flex items-center gap-2">
                          <button
                            onClick={() => setEditingIndex(editingIndex === index ? null : index)}
                            className="text-xs px-2 py-1 text-[#7B61FF] hover:bg-[#7B61FF]/10 rounded transition-all"
                          >
                            {editingIndex === index ? 'Done' : 'Edit'}
                          </button>
                          <button
                            onClick={() => handleRemoveStory(index)}
                            className="text-xs px-2 py-1 text-red-400 hover:bg-red-400/10 rounded transition-all"
                          >
                            Remove
                          </button>
                        </div>
                      </div>
                      
                      {editingIndex === index ? (
                        <div className="space-y-3">
                          <div>
                            <label className="block text-xs text-white/30 mb-1">Title</label>
                            <input
                              type="text"
                              value={story.title}
                              onChange={(e) => handleEditStory(index, 'title', e.target.value)}
                              className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-white text-sm focus:outline-none focus:border-[#7B61FF]"
                            />
                          </div>
                          <div>
                            <label className="block text-xs text-white/30 mb-1">Description</label>
                            <textarea
                              value={story.description}
                              onChange={(e) => handleEditStory(index, 'description', e.target.value)}
                              rows={3}
                              className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-white text-sm focus:outline-none focus:border-[#7B61FF] resize-none"
                            />
                          </div>
                          <div>
                            <label className="block text-xs text-white/30 mb-1">Acceptance Criteria</label>
                            <textarea
                              value={story.acceptanceCriteria}
                              onChange={(e) => handleEditStory(index, 'acceptanceCriteria', e.target.value)}
                              rows={3}
                              className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-white text-sm focus:outline-none focus:border-[#7B61FF] resize-none"
                            />
                          </div>
                          <div>
                            <label className="block text-xs text-white/30 mb-1">Story Points</label>
                            <input
                              type="number"
                              value={story.storyPoints || ''}
                              onChange={(e) => handleEditStory(index, 'storyPoints', parseInt(e.target.value) || 0)}
                              className="w-24 px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-white text-sm focus:outline-none focus:border-[#7B61FF]"
                            />
                          </div>
                        </div>
                      ) : (
                        <div>
                          <h4 className="text-white font-medium mb-2">{story.title}</h4>
                          <p className="text-white/50 text-sm mb-2">{story.description}</p>
                          <div className="text-xs text-white/30">
                            <span className="font-medium">Acceptance Criteria:</span>
                            <pre className="mt-1 whitespace-pre-wrap text-white/50">{story.acceptanceCriteria}</pre>
                          </div>
                          {story.storyPoints && (
                            <div className="mt-2 inline-block px-2 py-0.5 bg-[#7B61FF]/20 text-[#7B61FF] text-xs rounded">
                              {story.storyPoints} points
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
                
                {/* Push to Jira Button */}
                <button
                  onClick={handlePushToJira}
                  disabled={generatedStories.length === 0}
                  className="w-full flex items-center justify-center gap-2 px-6 py-4 bg-gradient-to-r from-violet-600 to-purple-500 hover:from-[#0047b3] hover:to-[#1a75e6] text-white font-semibold rounded-xl shadow-lg shadow-violet-500/20 transition-all disabled:opacity-50"
                >
                  🚀 Push {generatedStories.length} Stories to Jira
                </button>
              </div>
            )}

            {/* Pushing State */}
            {storyViewState === 'pushing' && (
              <div className="text-center py-8">
                <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-[#0052CC]/20 flex items-center justify-center animate-pulse">
                  <svg className="animate-spin w-8 h-8 text-[#0052CC]" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                  </svg>
                </div>
                <h3 className="text-lg font-semibold text-white mb-2">Creating Stories in Jira...</h3>
                <p className="text-white/50">Pushing {generatedStories.length} stories to Jira</p>
              </div>
            )}

            {/* Loading State */}
            {storyViewState === 'loading' && (
              <div className="text-center py-8">
                <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-[#0052CC]/20 flex items-center justify-center animate-pulse">
                  <svg className="animate-spin w-8 h-8 text-[#0052CC]" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                  </svg>
                </div>
                <h3 className="text-lg font-semibold text-white mb-2">Loading Story Details...</h3>
                <p className="text-white/50">Fetching user stories from Jira</p>
              </div>
            )}

            {/* Complete State - Show created stories */}
            {storyViewState === 'complete' && (
              <div className="space-y-4">
                <div className="space-y-3 max-h-[300px] overflow-y-auto pr-2">
                  {createdJiraStories.map((story) => (
                    <div 
                      key={story.key}
                      className="bg-black/30 border border-white/10 rounded-xl overflow-hidden"
                    >
                      <div 
                        className="flex items-center justify-between p-4 cursor-pointer hover:bg-white/5 transition-colors"
                        onClick={() => setExpandedStory(expandedStory === story.key ? null : story.key)}
                      >
                        <div className="flex items-center gap-3">
                          <div className="w-10 h-10 rounded-lg bg-[#7B61FF]/20 flex items-center justify-center">
                            <span className="text-[#7B61FF] font-bold text-sm">S</span>
                          </div>
                          <div>
                            <div className="flex items-center gap-2">
                              <p className="text-white font-medium">{story.key}</p>
                              <span className="px-2 py-0.5 bg-[#30363d] text-white/50 text-xs rounded">{story.status}</span>
                            </div>
                            <p className="text-sm text-white/80">{story.summary}</p>
                          </div>
                        </div>
                        <div className="flex items-center gap-2">
                          <button
                            onClick={(e) => { e.stopPropagation(); openInJira(story.key); }}
                            className="flex items-center gap-1 px-3 py-1.5 text-sm text-blue-400 hover:bg-[#0052CC]/10 rounded-lg transition-all"
                          >
                            View
                            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                            </svg>
                          </button>
                          <svg 
                            className={`w-5 h-5 text-white/30 transition-transform ${expandedStory === story.key ? 'rotate-180' : ''}`} 
                            fill="none" 
                            stroke="currentColor" 
                            viewBox="0 0 24 24"
                          >
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                          </svg>
                        </div>
                      </div>
                      
                      {/* Expanded description */}
                      {expandedStory === story.key && story.description && (
                        <div className="px-4 pb-4 border-t border-white/10">
                          <div className="mt-3 p-4 bg-white/5 rounded-lg">
                            <h4 className="text-sm font-medium text-white/50 mb-2">Description</h4>
                            <p className="text-sm text-white/80 whitespace-pre-wrap">{story.description}</p>
                          </div>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
                
                <div className="p-4 bg-emerald-500/10 border border-emerald-500/30 rounded-xl">
                  <p className="text-emerald-400 text-sm">
                    ✅ All user stories have been created in Jira. Proceed to the Design phase.
                  </p>
                </div>
                
                {/* Proceed to Design Button */}
                <button
                  onClick={handleProceedToDesign}
                  className="w-full flex items-center justify-center gap-2 px-6 py-4 bg-gradient-to-r from-[#7B61FF] to-[#a78bfa] hover:from-[#6952e0] hover:to-[#9775fa] text-white font-semibold rounded-xl shadow-lg shadow-[#7B61FF]/20 transition-all"
                >
                  Continue to Design Phase →
                </button>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Help Card */}
      {!epicDetails && (
        <div className="bg-white/5 border border-white/10 rounded-2xl overflow-hidden">
          <div className="p-6">
            <h4 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
              <span>💡</span>
              How it works
            </h4>
            <div className="space-y-4">
              <div className="flex items-start gap-3">
                <div className="w-8 h-8 rounded-xl bg-blue-500/20 flex items-center justify-center flex-shrink-0">
                  <span className="text-blue-400 font-bold text-sm">1</span>
                </div>
                <div>
                  <p className="text-white font-medium">Create Epic in Jira</p>
                  <p className="text-sm text-white/40">Define your project requirements as an Epic with detailed description</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <div className="w-8 h-8 rounded-xl bg-blue-500/20 flex items-center justify-center flex-shrink-0">
                  <span className="text-blue-400 font-bold text-sm">2</span>
                </div>
                <div>
                  <p className="text-white font-medium">Fetch Epic & Generate Stories</p>
                  <p className="text-sm text-white/40">Load requirements and let AI generate user stories with HITL review</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <div className="w-8 h-8 rounded-xl bg-violet-500/20 flex items-center justify-center flex-shrink-0">
                  <span className="text-violet-400 font-bold text-sm">3</span>
                </div>
                <div>
                  <p className="text-white font-medium">Continue SDLC Phases</p>
                  <p className="text-sm text-white/40">Design → Code → Test → Deploy - all synced to Jira</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default ProjectRequirement;
