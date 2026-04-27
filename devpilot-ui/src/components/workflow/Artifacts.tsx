"use client";

import React, { useState } from 'react';
import { Card, CardBody } from '../shared/Card';
import { Button } from '../shared/Button';
import { CodeBlock } from '../shared/CodeBlock';
import { Input } from '../shared/Input';
import { MarkdownRenderer } from '../shared/MarkdownRenderer';

interface Artifact {
  id: string;
  name: string;
  type: 'markdown' | 'code' | 'json' | 'pdf' | 'document';
  size: string;
  date: string;
  category: string;
  content?: string;
  language?: string;
}

const mockArtifacts: Artifact[] = [
  {
    id: '1',
    name: 'Project_Requirements.md',
    type: 'markdown',
    size: '24 KB',
    date: '2024-01-02',
    category: 'Requirements',
    content: '# Project Requirements\n\n## Overview\nThis document outlines the requirements for the DevPilot project...\n\n## Features\n- AI-powered code generation\n- Multi-agent workflow\n- Real-time collaboration',
  },
  {
    id: '2',
    name: 'User_Stories.md',
    type: 'markdown',
    size: '18 KB',
    date: '2024-01-02',
    category: 'User Stories',
    content: '# User Stories\n\n## Epic 1: User Management\n\n### US-001: User Registration\nAs a new user, I want to register an account...',
  },
  {
    id: '3',
    name: 'app.py',
    type: 'code',
    size: '8 KB',
    date: '2024-01-02',
    category: 'Code',
    language: 'python',
    content: 'from fastapi import FastAPI\n\napp = FastAPI()\n\n@app.get("/")\ndef read_root():\n    return {"message": "Hello World"}',
  },
  {
    id: '4',
    name: 'Test_Cases.md',
    type: 'markdown',
    size: '12 KB',
    date: '2024-01-01',
    category: 'Testing',
    content: '# Test Cases\n\n## Unit Tests\n\n### TC-001: Login Functionality\n**Steps:**\n1. Navigate to login page\n2. Enter credentials\n3. Click login button',
  },
  {
    id: '5',
    name: 'config.json',
    type: 'json',
    size: '2 KB',
    date: '2024-01-01',
    category: 'Configuration',
    language: 'json',
    content: '{\n  "apiUrl": "https://api.devpilot.app",\n  "environment": "production",\n  "features": {\n    "agents": true,\n    "deployment": true\n  }\n}',
  },
  {
    id: '6',
    name: 'Design_Documents.md',
    type: 'markdown',
    size: '32 KB',
    date: '2023-12-30',
    category: 'Design',
    content: '# System Design\n\n## Architecture\n\n### High-Level Overview\nThe system follows a microservices architecture...',
  },
];

const Artifacts: React.FC = () => {
  const [artifacts] = useState<Artifact[]>(mockArtifacts);
  const [selectedArtifact, setSelectedArtifact] = useState<Artifact | null>(mockArtifacts[0]);
  const [searchQuery, setSearchQuery] = useState('');
  const [filterCategory, setFilterCategory] = useState<string>('all');

  const categories = ['all', ...Array.from(new Set(artifacts.map(a => a.category)))];

  const filteredArtifacts = artifacts.filter(artifact => {
    const matchesSearch = artifact.name.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesCategory = filterCategory === 'all' || artifact.category === filterCategory;
    return matchesSearch && matchesCategory;
  });

  const getFileIcon = (type: Artifact['type']) => {
    switch (type) {
      case 'markdown': return '📝';
      case 'code': return '💻';
      case 'json': return '📋';
      case 'pdf': return '📄';
      case 'document': return '📃';
      default: return '📁';
    }
  };

  const getFileColor = (type: Artifact['type']) => {
    switch (type) {
      case 'markdown': return 'bg-blue-50 border-blue-200';
      case 'code': return 'bg-green-50 border-green-200';
      case 'json': return 'bg-yellow-50 border-yellow-200';
      case 'pdf': return 'bg-red-50 border-red-200';
      default: return 'bg-gray-50 border-gray-200';
    }
  };

  const handleDownload = (artifact: Artifact) => {
    const blob = new Blob([artifact.content || ''], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = artifact.name;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div>
        <h2 className="text-3xl font-bold text-gray-900 mb-2">Artifacts</h2>
        <p className="text-gray-600">Browse and manage generated project artifacts</p>
      </div>

      {/* Search and Filter */}
      <Card>
        <CardBody>
          <div className="flex flex-col md:flex-row gap-4">
            <div className="flex-1">
              <Input
                type="text"
                placeholder="🔍 Search artifacts..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
            </div>
            <div className="w-full md:w-48">
              <select
                value={filterCategory}
                onChange={(e) => setFilterCategory(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
              >
                {categories.map(cat => (
                  <option key={cat} value={cat}>
                    {cat === 'all' ? 'All Categories' : cat}
                  </option>
                ))}
              </select>
            </div>
          </div>
        </CardBody>
      </Card>

      {/* Main Content */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Artifact List */}
        <div className="lg:col-span-1">
          <Card>
            <CardBody>
              <h3 className="text-lg font-semibold text-gray-900 mb-4">
                Files ({filteredArtifacts.length})
              </h3>
              <div className="space-y-2 max-h-[600px] overflow-y-auto">
                {filteredArtifacts.map((artifact) => (
                  <div
                    key={artifact.id}
                    onClick={() => setSelectedArtifact(artifact)}
                    className={`
                      p-3 rounded-lg border-2 cursor-pointer transition-all
                      ${getFileColor(artifact.type)}
                      ${selectedArtifact?.id === artifact.id ? 'ring-2 ring-blue-500' : ''}
                      hover:shadow-md
                    `}
                  >
                    <div className="flex items-start gap-3">
                      <span className="text-2xl">{getFileIcon(artifact.type)}</span>
                      <div className="flex-1 min-w-0">
                        <h4 className="font-semibold text-sm text-gray-900 truncate">
                          {artifact.name}
                        </h4>
                        <div className="flex items-center gap-2 mt-1 text-xs text-gray-500">
                          <span>{artifact.size}</span>
                          <span>•</span>
                          <span>{artifact.date}</span>
                        </div>
                        <span className="inline-block mt-1 px-2 py-0.5 bg-white rounded text-xs font-medium text-gray-700">
                          {artifact.category}
                        </span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </CardBody>
          </Card>
        </div>

        {/* Artifact Preview */}
        <div className="lg:col-span-2">
          {selectedArtifact ? (
            <Card>
              <CardBody>
                {/* Header */}
                <div className="flex items-start justify-between mb-4">
                  <div className="flex items-center gap-3">
                    <span className="text-3xl">{getFileIcon(selectedArtifact.type)}</span>
                    <div>
                      <h3 className="text-lg font-semibold text-gray-900">
                        {selectedArtifact.name}
                      </h3>
                      <div className="flex items-center gap-3 text-sm text-gray-500 mt-1">
                        <span>📊 {selectedArtifact.size}</span>
                        <span>📅 {selectedArtifact.date}</span>
                        <span className="px-2 py-0.5 bg-blue-50 text-blue-700 rounded text-xs font-medium">
                          {selectedArtifact.category}
                        </span>
                      </div>
                    </div>
                  </div>
                  <div className="flex gap-2">
                    <Button
                      variant="secondary"
                      onClick={() => handleDownload(selectedArtifact)}
                    >
                      📥 Download
                    </Button>
                    <Button variant="ghost">
                      📋 Copy
                    </Button>
                  </div>
                </div>

                <div className="border-t border-gray-200 pt-4">
                  {/* Content Preview */}
                  {selectedArtifact.content && (
                    <div className="max-h-[500px] overflow-y-auto">
                      {(selectedArtifact.type === 'code' || selectedArtifact.type === 'json') ? (
                        <CodeBlock
                          code={selectedArtifact.content}
                          language={selectedArtifact.language || 'text'}
                          showLineNumbers
                        />
                      ) : selectedArtifact.type === 'markdown' ? (
                        <MarkdownRenderer content={selectedArtifact.content} />
                      ) : (
                        <div className="prose prose-invert max-w-none">
                          <pre className="whitespace-pre-wrap text-sm text-[#c9d1d9] font-sans bg-[#0e1117] p-4 rounded-lg border border-[#30363d]">
                            {selectedArtifact.content}
                          </pre>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              </CardBody>
            </Card>
          ) : (
            <Card>
              <CardBody>
                <div className="text-center py-12">
                  <div className="text-6xl mb-4 opacity-50">📁</div>
                  <h3 className="text-lg font-semibold text-gray-900 mb-2">No Artifact Selected</h3>
                  <p className="text-gray-500 text-sm">Select a file from the list to preview</p>
                </div>
              </CardBody>
            </Card>
          )}
        </div>
      </div>

      {/* Statistics */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card>
          <CardBody>
            <div className="text-center">
              <div className="text-3xl font-bold text-blue-600 mb-1">{artifacts.length}</div>
              <div className="text-sm text-gray-600">Total Artifacts</div>
            </div>
          </CardBody>
        </Card>
        <Card>
          <CardBody>
            <div className="text-center">
              <div className="text-3xl font-bold text-green-600 mb-1">
                {artifacts.filter(a => a.type === 'code').length}
              </div>
              <div className="text-sm text-gray-600">Code Files</div>
            </div>
          </CardBody>
        </Card>
        <Card>
          <CardBody>
            <div className="text-center">
              <div className="text-3xl font-bold text-purple-600 mb-1">
                {artifacts.filter(a => a.type === 'markdown').length}
              </div>
              <div className="text-sm text-gray-600">Documents</div>
            </div>
          </CardBody>
        </Card>
        <Card>
          <CardBody>
            <div className="text-center">
              <div className="text-3xl font-bold text-yellow-600 mb-1">94 KB</div>
              <div className="text-sm text-gray-600">Total Size</div>
            </div>
          </CardBody>
        </Card>
      </div>
    </div>
  );
};

export default Artifacts;
