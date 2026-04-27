"use client";

import React, { useState, useCallback } from 'react';
import Editor from '@monaco-editor/react';
import { Card, CardBody } from '../shared/Card';
import { Button } from '../shared/Button';
import { StatusBadge } from '../shared/StatusBadge';
import { codeExecutionApi, type ExecutionResult } from '@/lib/api/jiraWorkflow';
import { useWorkflowStore } from '@/lib/store/workflowStore';
import toast from 'react-hot-toast';

type Language = 'python' | 'javascript' | 'typescript' | 'java' | 'go' | 'c' | 'cpp' | 'shell' | 'html' | 'rust';

interface CodeTab {
  id: string;
  filename: string;
  language: Language;
  code: string;
}

const DEFAULT_TEMPLATES: Record<Language, { filename: string; code: string }> = {
  python: {
    filename: 'main.py',
    code: `"""DevPilot Sandbox - Python"""

def fibonacci(n):
    a, b = 0, 1
    result = []
    while a < n:
        result.append(a)
        a, b = b, a + b
    return result

print("Fibonacci numbers below 100:")
print(fibonacci(100))
print(f"\\nSum: {sum(fibonacci(100))}")`,
  },
  javascript: {
    filename: 'main.js',
    code: `// DevPilot Sandbox - JavaScript

function quickSort(arr) {
  if (arr.length <= 1) return arr;
  const pivot = arr[0];
  const left = arr.slice(1).filter(x => x <= pivot);
  const right = arr.slice(1).filter(x => x > pivot);
  return [...quickSort(left), pivot, ...quickSort(right)];
}

const data = [38, 27, 43, 3, 9, 82, 10];
console.log("Input:", data);
console.log("Sorted:", quickSort(data));`,
  },
  typescript: {
    filename: 'main.ts',
    code: `// DevPilot Sandbox - TypeScript

interface Result {
  input: number[];
  sorted: number[];
  max: number;
  min: number;
}

function analyze(numbers: number[]): Result {
  const sorted = [...numbers].sort((a, b) => a - b);
  return {
    input: numbers,
    sorted,
    max: Math.max(...numbers),
    min: Math.min(...numbers),
  };
}

const result = analyze([42, 17, 93, 5, 71, 28]);
console.log(JSON.stringify(result, null, 2));`,
  },
  java: {
    filename: 'Main.java',
    code: `public class Main {
    public static void main(String[] args) {
        System.out.println("Hello from DevPilot Sandbox!");
        int[] nums = {1, 2, 3, 4, 5};
        int sum = 0;
        for (int n : nums) sum += n;
        System.out.println("Sum of 1..5 = " + sum);
    }
}`,
  },
  go: {
    filename: 'main.go',
    code: `package main

import "fmt"

func main() {
    fmt.Println("Hello from DevPilot Sandbox!")
    nums := []int{1, 2, 3, 4, 5}
    sum := 0
    for _, n := range nums {
        sum += n
    }
    fmt.Printf("Sum of 1..5 = %d\\n", sum)
}`,
  },
  c: {
    filename: 'main.c',
    code: `#include <stdio.h>

int factorial(int n) {
    if (n <= 1) return 1;
    return n * factorial(n - 1);
}

int main() {
    printf("DevPilot Sandbox - C\\n");
    for (int i = 1; i <= 10; i++) {
        printf("%d! = %d\\n", i, factorial(i));
    }
    return 0;
}`,
  },
  cpp: {
    filename: 'main.cpp',
    code: `#include <iostream>
#include <vector>
#include <algorithm>

int main() {
    std::cout << "DevPilot Sandbox - C++" << std::endl;
    std::vector<int> v = {5, 3, 8, 1, 9, 2};
    std::sort(v.begin(), v.end());
    for (int x : v) std::cout << x << " ";
    std::cout << std::endl;
    return 0;
}`,
  },
  shell: {
    filename: 'script.sh',
    code: `#!/bin/bash
echo "DevPilot Sandbox - Shell"
echo "Date: $(date)"
echo "User: $(whoami)"
for i in 1 2 3 4 5; do
    echo "Count: $i"
done`,
  },
  html: {
    filename: 'index.html',
    code: `<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>DevPilot Sandbox</title>
    <style>
        body { font-family: system-ui; display: flex; justify-content: center; align-items: center; min-height: 100vh; background: linear-gradient(135deg, #667eea, #764ba2); margin: 0; }
        .card { background: white; padding: 2rem; border-radius: 1rem; box-shadow: 0 20px 60px rgba(0,0,0,.3); text-align: center; }
        h1 { color: #667eea; }
    </style>
</head>
<body>
    <div class="card">
        <h1>🚀 DevPilot</h1>
        <p>Live Sandbox Preview</p>
    </div>
</body>
</html>`,
  },
  rust: {
    filename: 'main.rs',
    code: `fn main() {
    println!("DevPilot Sandbox - Rust");
    let numbers: Vec<i32> = (1..=10).collect();
    let sum: i32 = numbers.iter().sum();
    println!("Sum of 1..10 = {}", sum);
}`,
  },
};

const LANGUAGE_OPTIONS: { value: Language; label: string }[] = [
  { value: 'python', label: 'Python' },
  { value: 'javascript', label: 'JavaScript' },
  { value: 'typescript', label: 'TypeScript' },
  { value: 'java', label: 'Java' },
  { value: 'go', label: 'Go' },
  { value: 'c', label: 'C' },
  { value: 'cpp', label: 'C++' },
  { value: 'rust', label: 'Rust' },
  { value: 'shell', label: 'Shell' },
  { value: 'html', label: 'HTML' },
];

const LiveSandbox: React.FC = () => {
  const { executionId } = useWorkflowStore();

  // ----- State -----
  const [language, setLanguage] = useState<Language>('python');
  const [tabs, setTabs] = useState<CodeTab[]>([
    { id: '1', filename: DEFAULT_TEMPLATES.python.filename, language: 'python', code: DEFAULT_TEMPLATES.python.code },
  ]);
  const [activeTabId, setActiveTabId] = useState('1');
  const [executionResult, setExecutionResult] = useState<ExecutionResult | null>(null);
  const [isRunning, setIsRunning] = useState(false);
  const [executionStatus, setExecutionStatus] = useState<'idle' | 'running' | 'success' | 'failure'>('idle');

  const activeTab = tabs.find(t => t.id === activeTabId) || tabs[0];

  // ----- Handlers -----
  const handleLanguageChange = useCallback((lang: Language) => {
    setLanguage(lang);
    const tmpl = DEFAULT_TEMPLATES[lang];
    const newTab: CodeTab = { id: '1', filename: tmpl.filename, language: lang, code: tmpl.code };
    setTabs([newTab]);
    setActiveTabId('1');
    setExecutionResult(null);
    setExecutionStatus('idle');
  }, []);

  const handleCodeChange = useCallback((value: string | undefined) => {
    setTabs(prev => prev.map(t => (t.id === activeTabId ? { ...t, code: value || '' } : t)));
  }, [activeTabId]);

  const handleAddFile = useCallback(() => {
    const ext_map: Record<Language, string> = {
      python: '.py', javascript: '.js', typescript: '.ts', java: '.java',
      go: '.go', c: '.c', cpp: '.cpp', shell: '.sh', html: '.html', rust: '.rs',
    };
    const id = String(tabs.length + 1);
    const newTab: CodeTab = {
      id,
      filename: `file_${id}${ext_map[language]}`,
      language,
      code: `// New file\n`,
    };
    setTabs(prev => [...prev, newTab]);
    setActiveTabId(id);
  }, [tabs, language]);

  const handleRemoveFile = useCallback((id: string) => {
    if (tabs.length <= 1) return;
    setTabs(prev => prev.filter(t => t.id !== id));
    if (activeTabId === id) setActiveTabId(tabs[0]?.id || '1');
  }, [tabs, activeTabId]);

  // ----- Execute code via backend -----
  const handleRunCode = useCallback(async () => {
    setIsRunning(true);
    setExecutionStatus('running');
    setExecutionResult(null);

    try {
      const files = tabs.map(t => ({
        filename: t.filename,
        code: t.code,
        language: t.language,
      }));

      const result = await codeExecutionApi.executeCode(
        files,
        language,
        undefined,
        'sandbox_project',
      );

      setExecutionResult(result);
      setExecutionStatus(result.execution_status === 'success' ? 'success' : 'failure');

      if (result.execution_status === 'success') {
        toast.success('Code executed successfully');
      } else {
        toast.error('Execution failed — see output');
      }
    } catch (err: any) {
      setExecutionStatus('failure');
      setExecutionResult({
        language,
        execution_type: 'script',
        files_generated: [],
        run_command: '',
        preview: { type: 'text', content: `Error: ${err.message}` },
        execution_status: 'failure',
        logs: { stdout: '', stderr: err.message },
      });
      toast.error(`Execution failed: ${err.message}`);
    } finally {
      setIsRunning(false);
    }
  }, [tabs, language]);

  // ----- Execute workflow code -----
  const handleRunWorkflowCode = useCallback(async () => {
    if (!executionId) {
      toast.error('No active workflow execution. Start a workflow first.');
      return;
    }

    setIsRunning(true);
    setExecutionStatus('running');
    try {
      const result = await codeExecutionApi.executeWorkflowCode(executionId);
      setExecutionResult(result);
      setExecutionStatus(result.execution_status === 'success' ? 'success' : 'failure');

      if (result.files_generated.length > 0) {
        toast.success(`Executed ${result.files_generated.length} workflow file(s)`);
      }
    } catch (err: any) {
      setExecutionStatus('failure');
      toast.error(err.message);
    } finally {
      setIsRunning(false);
    }
  }, [executionId]);

  const handleClearOutput = useCallback(() => {
    setExecutionResult(null);
    setExecutionStatus('idle');
  }, []);

  const getStatusVariant = () => {
    switch (executionStatus) {
      case 'running': return 'running' as const;
      case 'success': return 'completed' as const;
      case 'failure': return 'failed' as const;
      default: return 'pending' as const;
    }
  };

  // ----- Render preview content -----
  const renderPreview = () => {
    if (!executionResult) {
      return (
        <div className="text-gray-500 italic">
          Click &quot;▶ Run Code&quot; to see output here…
        </div>
      );
    }

    const { preview, logs } = executionResult;

    if (preview.type === 'html') {
      return (
        <iframe
          srcDoc={preview.content}
          title="HTML Preview"
          className="w-full h-full border-0 rounded bg-white"
          sandbox="allow-scripts"
        />
      );
    }

    if (preview.type === 'url') {
      return (
        <div className="space-y-2">
          <a href={preview.content} target="_blank" rel="noopener noreferrer" className="text-blue-400 underline">
            {preview.content}
          </a>
          <iframe src={preview.content} title="Preview" className="w-full h-[400px] border rounded bg-white" />
        </div>
      );
    }

    if (preview.type === 'image') {
      return <img src={preview.content} alt="Output" className="max-w-full rounded" />;
    }

    if (preview.type === 'json') {
      return <pre className="whitespace-pre-wrap text-yellow-300">{preview.content}</pre>;
    }

    // Default: text
    return (
      <div className="space-y-2">
        {logs.stdout && (
          <div>
            <div className="text-gray-500 text-xs mb-1">stdout:</div>
            <pre className="whitespace-pre-wrap text-green-400">{logs.stdout}</pre>
          </div>
        )}
        {logs.stderr && (
          <div>
            <div className="text-red-400 text-xs mb-1">stderr:</div>
            <pre className="whitespace-pre-wrap text-red-300">{logs.stderr}</pre>
          </div>
        )}
        {!logs.stdout && !logs.stderr && (
          <pre className="whitespace-pre-wrap text-gray-400">(no output)</pre>
        )}
      </div>
    );
  };

  // ----- UI -----
  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div>
        <h2 className="text-3xl font-bold text-gray-900 mb-2">🚀 Live Sandbox</h2>
        <p className="text-gray-600">Write, execute, and preview code in real-time — powered by the DevPilot Execution Engine</p>
      </div>

      {/* Controls */}
      <Card>
        <CardBody>
          <div className="flex flex-wrap items-center gap-4">
            {/* Language Selector */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Language</label>
              <select
                value={language}
                onChange={(e) => handleLanguageChange(e.target.value as Language)}
                className="px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
              >
                {LANGUAGE_OPTIONS.map(opt => (
                  <option key={opt.value} value={opt.value}>{opt.label}</option>
                ))}
              </select>
            </div>

            {/* Actions */}
            <div className="flex gap-2 items-end ml-auto">
              {executionId && (
                <Button variant="secondary" onClick={handleRunWorkflowCode} disabled={isRunning}>
                  🔄 Run Workflow Code
                </Button>
              )}
              <Button variant="secondary" onClick={handleAddFile} disabled={isRunning}>
                ➕ Add File
              </Button>
              <Button
                variant="primary"
                onClick={handleRunCode}
                disabled={isRunning}
              >
                {isRunning ? '⚙️ Running…' : '▶️ Run Code'}
              </Button>
              <Button variant="secondary" onClick={handleClearOutput}>
                🗑️ Clear
              </Button>
            </div>
          </div>
        </CardBody>
      </Card>

      {/* File tabs */}
      {tabs.length > 1 && (
        <div className="flex gap-1 border-b border-gray-200 pb-1">
          {tabs.map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveTabId(tab.id)}
              className={`px-3 py-1 text-sm rounded-t ${
                tab.id === activeTabId
                  ? 'bg-gray-900 text-white'
                  : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
              }`}
            >
              {tab.filename}
              {tabs.length > 1 && (
                <span
                  className="ml-2 text-xs opacity-60 hover:opacity-100 cursor-pointer"
                  onClick={(e) => { e.stopPropagation(); handleRemoveFile(tab.id); }}
                >
                  ✕
                </span>
              )}
            </button>
          ))}
        </div>
      )}

      {/* Editor + Output */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Code Editor */}
        <Card>
          <CardBody>
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-lg font-semibold text-gray-900">
                {activeTab.filename}
              </h3>
              <span className="text-xs text-gray-500 font-mono">
                {activeTab.code.split('\n').length} lines
              </span>
            </div>
            <div className="border border-gray-300 rounded-lg overflow-hidden">
              <Editor
                height="500px"
                language={language === 'cpp' ? 'cpp' : language}
                value={activeTab.code}
                onChange={handleCodeChange}
                theme="vs-dark"
                options={{
                  minimap: { enabled: false },
                  fontSize: 14,
                  lineNumbers: 'on',
                  roundedSelection: true,
                  scrollBeyondLastLine: false,
                  automaticLayout: true,
                }}
              />
            </div>
          </CardBody>
        </Card>

        {/* Output Panel */}
        <Card>
          <CardBody>
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-lg font-semibold text-gray-900">Output</h3>
              <div className="flex items-center gap-3">
                {executionResult && (
                  <span className="text-xs text-gray-500 font-mono">
                    {executionResult.run_command}
                  </span>
                )}
                <StatusBadge variant={getStatusVariant()}>
                  {executionStatus}
                </StatusBadge>
              </div>
            </div>
            <div className="bg-gray-900 text-green-400 rounded-lg p-4 font-mono text-sm h-[500px] overflow-y-auto">
              {renderPreview()}
            </div>

            {/* Execution metadata */}
            {executionResult && (
              <div className="mt-3 p-3 bg-gray-50 rounded-lg text-xs text-gray-600 space-y-1">
                <div className="flex gap-4">
                  <span><strong>Language:</strong> {executionResult.language}</span>
                  <span><strong>Type:</strong> {executionResult.execution_type}</span>
                  <span><strong>Status:</strong> {executionResult.execution_status}</span>
                  <span><strong>Preview:</strong> {executionResult.preview.type}</span>
                </div>
                <div><strong>Files:</strong> {executionResult.files_generated.join(', ')}</div>
                <div><strong>Command:</strong> <code>{executionResult.run_command}</code></div>
              </div>
            )}
          </CardBody>
        </Card>
      </div>

      {/* Features */}
      <Card>
        <CardBody>
          <h3 className="text-lg font-semibold text-gray-900 mb-4">⚡ Execution Engine Features</h3>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4 text-sm">
            <div className="flex items-start gap-3">
              <span className="text-2xl">🔒</span>
              <div>
                <div className="font-semibold text-gray-900">Sandboxed Execution</div>
                <div className="text-gray-600">Code runs in isolated temp directories</div>
              </div>
            </div>
            <div className="flex items-start gap-3">
              <span className="text-2xl">🌐</span>
              <div>
                <div className="font-semibold text-gray-900">Multi-Language</div>
                <div className="text-gray-600">Python, JS, TS, Java, Go, C, C++, Rust, Shell</div>
              </div>
            </div>
            <div className="flex items-start gap-3">
              <span className="text-2xl">📊</span>
              <div>
                <div className="font-semibold text-gray-900">Rich Previews</div>
                <div className="text-gray-600">Text, HTML, JSON, Images, URLs</div>
              </div>
            </div>
            <div className="flex items-start gap-3">
              <span className="text-2xl">🔄</span>
              <div>
                <div className="font-semibold text-gray-900">Workflow Integration</div>
                <div className="text-gray-600">Execute code from SDLC Development phase</div>
              </div>
            </div>
          </div>
        </CardBody>
      </Card>
    </div>
  );
};

export default LiveSandbox;
