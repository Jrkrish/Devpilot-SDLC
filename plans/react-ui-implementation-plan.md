# React UI Implementation Plan for DevPilot

## Executive Summary

This document outlines the comprehensive plan to develop a React-based user interface for DevPilot that replicates the functionality and visual design of the existing Streamlit application. The React UI will provide a modern, responsive, and production-ready interface while maintaining feature parity with the Streamlit version.

---

## Table of Contents

1. [Current State Analysis](#current-state-analysis)
2. [Feature Mapping](#feature-mapping)
3. [Technical Architecture](#technical-architecture)
4. [Component Structure](#component-structure)
5. [State Management Strategy](#state-management-strategy)
6. [API Integration](#api-integration)
7. [UI/UX Design System](#uiux-design-system)
8. [Implementation Roadmap](#implementation-roadmap)
9. [Testing Strategy](#testing-strategy)
10. [Deployment Considerations](#deployment-considerations)

---

## 1. Current State Analysis

### Streamlit UI Features

The existing Streamlit application ([`streamlit_app.py`](../src/dev_pilot/ui/streamlit_ui/streamlit_app.py)) provides:

#### Core Features
- **12 Tabbed Sections**: Project Requirement, User Stories, Design Documents, Code Generation, Test Cases, QA Testing, Deployment, Artifacts, Agent Dashboard, Integrations, Workflow Graph, Live Sandbox
- **Execution Modes**: Toggle between Agent Mode and Legacy Mode
- **LLM Selection**: Support for Groq, Gemini, and OpenAI with model selection
- **Progress Tracking**: Visual workflow progress indicator with percentage completion
- **Real-time Updates**: Session state management across workflow stages
- **Review/Feedback System**: Approve or reject stages with feedback
- **Enhanced Components**: Custom CSS styling, animations, notifications

#### Existing React UI
Located in [`devpilot-ui/`](../devpilot-ui/), currently has:
- **Basic Structure**: Header, Sidebar, Dashboard components
- **6 Tabs**: Overview, Projects, Agents, Workflows, Artifacts, Integrations
- **Limited Functionality**: Static components without workflow integration
- **Dependencies**: Next.js 14, React 18, TailwindCSS, Zustand, Axios

---

## 2. Feature Mapping

### Streamlit to React Component Mapping

| Streamlit Feature | React Component | Priority |
|------------------|-----------------|----------|
| **Tab 1: Project Requirement** | [`ProjectRequirement.tsx`] | Critical |
| - Project name input | Input component | Critical |
| - Requirements textarea | Textarea component | Critical |
| - Submit button | Button component | Critical |
| **Tab 2: User Stories** | [`UserStories.tsx`] | Critical |
| - User story cards | Card component | Critical |
| - Priority badges | Badge component | Critical |
| - Review buttons | ActionButtons component | Critical |
| **Tab 3: Design Documents** | [`DesignDocuments.tsx`] | Critical |
| - Functional design display | MarkdownRenderer component | Critical |
| - Technical design display | MarkdownRenderer component | Critical |
| - Review/feedback system | FeedbackPanel component | Critical |
| **Tab 4: Code Generation** | [`CodeGeneration.tsx`] | Critical |
| - Code display with syntax highlight | CodeBlock component | Critical |
| - Security review section | SecurityPanel component | Critical |
| - Review controls | ActionButtons component | Critical |
| **Tab 5: Test Cases** | [`TestCases.tsx`] | High |
| - Test case markdown display | MarkdownRenderer component | High |
| - Approval system | FeedbackPanel component | High |
| **Tab 6: QA Testing** | [`QATesting.tsx`] | High |
| - QA results display | ResultsPanel component | High |
| - Fix issues button | ActionButtons component | High |
| **Tab 7: Deployment** | [`Deployment.tsx`] | High |
| - Deployment config display | ConfigPanel component | High |
| - Proceed to artifacts | Navigation component | High |
| **Tab 8: Artifacts** | [`Artifacts.tsx`] | High |
| - File listing | FileList component | High |
| - Download functionality | DownloadButton component | High |
| **Tab 9: Agent Dashboard** | [`AgentDashboard.tsx`] | Medium |
| - Agent status cards | AgentCard component | Medium |
| - Real-time updates | WebSocket integration | Medium |
| **Tab 10: Integrations** | [`Integrations.tsx`] | Medium |
| - Integration cards | IntegrationCard component | Medium |
| - Configure buttons | ConfigButton component | Medium |
| **Tab 11: Workflow Graph** | [`WorkflowGraph.tsx`] | Low |
| - Mermaid diagram | DiagramRenderer component | Low |
| - Interactive visualization | GraphVisualization component | Low |
| **Tab 12: Live Sandbox** | [`LiveSandbox.tsx`] | Low |
| - Code executor | CodeExecutor component | Low |
| - Output display | OutputPanel component | Low |
| **Sidebar Controls** | [`Sidebar.tsx`] (enhanced) | Critical |
| - LLM selection dropdown | Select component | Critical |
| - Model selection | Select component | Critical |
| - API key input | SecureInput component | Critical |
| - Agent mode toggle | Toggle component | Critical |
| - Reset button | Button component | High |
| - Workflow graph mini | MiniGraph component | Medium |
| **Progress Tracker** | [`ProgressTracker.tsx`] | Critical |
| - Visual stepper | Stepper component | Critical |
| - Percentage display | ProgressBar component | Critical |
| - Animated indicators | AnimatedIcon component | High |

---

## 3. Technical Architecture

### Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                        Next.js App                           │
│  ┌────────────────────────────────────────────────────────┐ │
│  │              App Router (Next.js 14)                   │ │
│  │  ┌──────────────────────────────────────────────────┐ │ │
│  │  │           Layout (layout.tsx)                     │ │ │
│  │  │  ┌────────────────────────────────────────────┐  │ │ │
│  │  │  │      Header Component                      │  │ │ │
│  │  │  └────────────────────────────────────────────┘  │ │ │
│  │  │  ┌────────────┬───────────────────────────────┐  │ │ │
│  │  │  │  Sidebar   │   Main Content Area           │  │ │ │
│  │  │  │            │  ┌─────────────────────────┐  │  │ │ │
│  │  │  │  - Config  │  │  ProgressTracker        │  │  │ │ │
│  │  │  │  - LLM     │  └─────────────────────────┘  │  │ │ │
│  │  │  │  - Toggle  │  ┌─────────────────────────┐  │  │ │ │
│  │  │  │  - Nav     │  │  Tab Navigation         │  │  │ │ │
│  │  │  │            │  │  (12 Workflow Tabs)     │  │  │ │ │
│  │  │  │            │  └─────────────────────────┘  │  │ │ │
│  │  │  │            │  ┌─────────────────────────┐  │  │ │ │
│  │  │  │            │  │  Dynamic Tab Content    │  │  │ │ │
│  │  │  │            │  │  (Component Rendered)   │  │  │ │ │
│  │  │  │            │  └─────────────────────────┘  │  │ │ │
│  │  │  └────────────┴───────────────────────────────┘  │ │ │
│  │  └──────────────────────────────────────────────────┘ │ │
│  └────────────────────────────────────────────────────────┘ │
│                                                              │
│  ┌────────────────────────────────────────────────────────┐ │
│  │               State Management Layer                   │ │
│  │  ┌──────────────┬──────────────┬───────────────────┐  │ │
│  │  │   Zustand    │   React      │   React Query     │  │ │
│  │  │   Store      │   Context    │   (API Cache)     │  │ │
│  │  └──────────────┴──────────────┴───────────────────┘  │ │
│  └────────────────────────────────────────────────────────┘ │
│                                                              │
│  ┌────────────────────────────────────────────────────────┐ │
│  │                 API Integration Layer                  │ │
│  │  ┌──────────────┬──────────────┬───────────────────┐  │ │
│  │  │   REST API   │   WebSocket  │   Error Handler   │  │ │
│  │  │   Client     │   Client     │   & Interceptors  │  │ │
│  │  └──────────────┴──────────────┴───────────────────┘  │ │
│  └────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
                            ↓↑
┌─────────────────────────────────────────────────────────────┐
│                    FastAPI Backend                           │
│  ┌────────────────────────────────────────────────────────┐ │
│  │    API v2 Endpoints (Agent-based)                      │ │
│  │    - POST /api/v2/projects                             │ │
│  │    - GET  /api/v2/projects/{task_id}/status            │ │
│  │    - POST /api/v2/projects/{task_id}/approve           │ │
│  │    - POST /api/v2/projects/{task_id}/reject            │ │
│  │    - GET  /api/v2/agents/status                        │ │
│  │    - WS   /ws/agents                                   │ │
│  │    - WS   /ws/projects/{task_id}                       │ │
│  └────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

### Technology Stack

#### Frontend Framework
- **Next.js 14**: App Router for modern routing and SSR
- **React 18**: UI component library
- **TypeScript**: Type safety and better DX

#### Styling
- **TailwindCSS**: Utility-first CSS framework
- **Custom CSS Variables**: Theme consistency with Streamlit
- **Framer Motion**: Animations and transitions

#### State Management
- **Zustand**: Lightweight global state management
- **React Query (TanStack Query)**: Server state management and caching
- **React Context**: UI-specific state (theme, modals)

#### API Communication
- **Axios**: HTTP client for REST API
- **WebSocket API**: Real-time updates
- **Socket.io Client**: Alternative for WebSocket

#### Additional Libraries
- **react-markdown**: Markdown rendering for documents
- **prism-react-renderer**: Code syntax highlighting
- **react-hot-toast**: Toast notifications
- **lucide-react**: Icon library
- **recharts**: Charts and graphs
- **mermaid**: Diagram rendering

---

## 4. Component Structure

### Directory Structure

```
devpilot-ui/
├── public/
│   └── assets/
│       └── workflow_graph.png
├── src/
│   ├── app/
│   │   ├── layout.tsx              # Root layout with providers
│   │   ├── page.tsx                # Main workflow page
│   │   ├── loading.tsx             # Global loading state
│   │   ├── error.tsx               # Global error boundary
│   │   └── globals.css             # Global styles
│   ├── components/
│   │   ├── layout/
│   │   │   ├── Header.tsx          # App header
│   │   │   ├── Sidebar.tsx         # Enhanced sidebar with config
│   │   │   └── Footer.tsx          # App footer
│   │   ├── workflow/
│   │   │   ├── ProgressTracker.tsx         # Workflow progress
│   │   │   ├── ProjectRequirement.tsx      # Tab 1
│   │   │   ├── UserStories.tsx             # Tab 2
│   │   │   ├── DesignDocuments.tsx         # Tab 3
│   │   │   ├── CodeGeneration.tsx          # Tab 4
│   │   │   ├── TestCases.tsx               # Tab 5
│   │   │   ├── QATesting.tsx               # Tab 6
│   │   │   ├── Deployment.tsx              # Tab 7
│   │   │   ├── Artifacts.tsx               # Tab 8
│   │   │   ├── AgentDashboard.tsx          # Tab 9
│   │   │   ├── Integrations.tsx            # Tab 10
│   │   │   ├── WorkflowGraph.tsx           # Tab 11
│   │   │   └── LiveSandbox.tsx             # Tab 12
│   │   ├── shared/
│   │   │   ├── Button.tsx                  # Reusable button
│   │   │   ├── Input.tsx                   # Form input
│   │   │   ├── Textarea.tsx                # Form textarea
│   │   │   ├── Select.tsx                  # Dropdown select
│   │   │   ├── Toggle.tsx                  # Switch toggle
│   │   │   ├── Card.tsx                    # Card container
│   │   │   ├── Badge.tsx                   # Status badge
│   │   │   ├── Modal.tsx                   # Modal dialog
│   │   │   ├── Tabs.tsx                    # Tab navigation
│   │   │   ├── ProgressBar.tsx             # Progress bar
│   │   │   ├── Skeleton.tsx                # Loading skeleton
│   │   │   ├── ErrorBoundary.tsx           # Error boundary
│   │   │   └── Loading.tsx                 # Loading spinner
│   │   ├── features/
│   │   │   ├── CodeBlock.tsx               # Syntax highlighted code
│   │   │   ├── MarkdownRenderer.tsx        # Markdown display
│   │   │   ├── UserStoryCard.tsx           # User story display
│   │   │   ├── FeedbackPanel.tsx           # Review feedback UI
│   │   │   ├── ActionButtons.tsx           # Approve/Reject buttons
│   │   │   ├── AgentCard.tsx               # Agent status card
│   │   │   ├── IntegrationCard.tsx         # Integration card
│   │   │   ├── FileList.tsx                # Artifact file list
│   │   │   ├── SecurityPanel.tsx           # Security recommendations
│   │   │   └── DiagramRenderer.tsx         # Mermaid diagrams
│   │   └── providers/
│   │       ├── ThemeProvider.tsx           # Theme context
│   │       ├── ToastProvider.tsx           # Toast notifications
│   │       └── QueryProvider.tsx           # React Query setup
│   ├── lib/
│   │   ├── api/
│   │   │   ├── client.ts               # Axios instance setup
│   │   │   ├── projects.ts             # Project API calls
│   │   │   ├── agents.ts               # Agent API calls
│   │   │   ├── workflow.ts             # Workflow API calls
│   │   │   └── websocket.ts            # WebSocket client
│   │   ├── hooks/
│   │   │   ├── useWorkflow.ts          # Workflow state hook
│   │   │   ├── useAgents.ts            # Agent status hook
│   │   │   ├── useWebSocket.ts         # WebSocket hook
│   │   │   ├── useToast.ts             # Toast notification hook
│   │   │   └── useLocalStorage.ts      # Local storage hook
│   │   ├── store/
│   │   │   ├── workflowStore.ts        # Zustand workflow state
│   │   │   ├── configStore.ts          # LLM config state
│   │   │   └── uiStore.ts              # UI state (modals, etc)
│   │   ├── utils/
│   │   │   ├── constants.ts            # App constants
│   │   │   ├── validators.ts           # Form validation
│   │   │   ├── formatters.ts           # Data formatters
│   │   │   └── helpers.ts              # Utility functions
│   │   └── types/
│   │       ├── workflow.ts             # Workflow types
│   │       ├── agent.ts                # Agent types
│   │       ├── api.ts                  # API response types
│   │       └── ui.ts                   # UI component types
│   └── styles/
│       ├── themes/
│       │   ├── light.css               # Light theme
│       │   └── dark.css                # Dark theme
│       └── animations.css              # Custom animations
├── .env.local                          # Environment variables
├── .env.example                        # Example env file
├── next.config.mjs                     # Next.js config
├── tailwind.config.ts                  # Tailwind config
├── tsconfig.json                       # TypeScript config
└── package.json                        # Dependencies
```

---

## 5. State Management Strategy

### Global State (Zustand)

#### Workflow Store
```typescript
interface WorkflowState {
  // Session data
  taskId: string | null;
  projectName: string;
  stage: string;
  state: Record<string, any>;
  
  // Configuration
  useAgents: boolean;
  selectedLLM: 'Groq' | 'Gemini' | 'OpenAI';
  selectedModel: string;
  apiKey: string;
  
  // Actions
  setTaskId: (id: string) => void;
  setProjectName: (name: string) => void;
  setStage: (stage: string) => void;
  updateState: (state: Record<string, any>) => void;
  resetWorkflow: () => void;
}
```

#### Config Store
```typescript
interface ConfigState {
  llm: LLMConfig;
  theme: 'light' | 'dark';
  notifications: boolean;
  
  updateLLMConfig: (config: LLMConfig) => void;
  toggleTheme: () => void;
  toggleNotifications: () => void;
}
```

#### UI Store
```typescript
interface UIState {
  activeTab: number;
  sidebarOpen: boolean;
  modals: Record<string, boolean>;
  
  setActiveTab: (index: number) => void;
  toggleSidebar: () => void;
  openModal: (id: string) => void;
  closeModal: (id: string) => void;
}
```

### Server State (React Query)

- **Project Status**: Auto-refetch every 5s during workflow execution
- **Agent Status**: Auto-refetch every 3s when agents are active
- **Artifacts**: Cache for 10 minutes
- **Workflow State**: Optimistic updates with rollback on error

### Local State (React Hooks)

- Form inputs and validation
- Component-specific UI state
- Temporary data before submission

---

## 6. API Integration

### REST API Endpoints

#### Project Management
```typescript
// Create new project
POST /api/v2/projects
Body: { project_name, requirements?, use_agents }
Response: { status, task_id, message, data }

// Get project status
GET /api/v2/projects/{task_id}/status
Response: { status, task_id, message, data: { state, session } }

// Approve stage
POST /api/v2/projects/{task_id}/approve
Body: { task_id, feedback? }
Response: { status, task_id, message, data }

// Reject stage (provide feedback)
POST /api/v2/projects/{task_id}/reject
Body: { task_id, feedback }
Response: { status, task_id, message, data }
```

#### Agent Management
```typescript
// Get all agents status
GET /api/v2/agents/status
Response: { status, using_agents, system_status }
```

### WebSocket Integration

#### General Agent Updates
```typescript
// Connect to agent updates
WS /ws/agents

// Messages:
{
  type: 'project_created' | 'stage_approved' | 'stage_rejected' | 'status',
  task_id?: string,
  stage?: string,
  data?: any
}
```

#### Project-Specific Updates
```typescript
// Connect to project updates
WS /ws/projects/{task_id}

// Messages:
{
  type: 'initial_state' | 'state_update' | 'pong',
  task_id: string,
  state?: any
}
```

### API Client Implementation

```typescript
// lib/api/client.ts
import axios from 'axios';

const apiClient = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor for auth
apiClient.interceptors.request.use((config) => {
  // Add API keys if needed
  return config;
});

// Response interceptor for error handling
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    // Handle errors globally
    return Promise.reject(error);
  }
);
```

---

## 7. UI/UX Design System

### Color Palette (Matching Streamlit)

```css
:root {
  /* Primary Colors */
  --primary-blue: #0062E6;
  --primary-blue-light: #33A9FF;
  --primary-green: #4CAF50;
  --primary-green-light: #8BC34A;
  
  /* Status Colors */
  --success: #48bb78;
  --warning: #FF9800;
  --error: #F44336;
  --info: #2196F3;
  
  /* Neutral Colors */
  --bg-primary: #f5f5f5;
  --bg-secondary: #ffffff;
  --bg-tertiary: #e8e8e8;
  --text-primary: #212121;
  --text-secondary: #616161;
  --text-muted: #9e9e9e;
  --border-color: #e0e0e0;
  
  /* Gradients */
  --gradient-primary: linear-gradient(135deg, #4CAF50, #2196F3);
  --gradient-blue: linear-gradient(90deg, #0062E6, #33A9FF);
  --gradient-green: linear-gradient(90deg, #4CAF50, #8BC34A);
}
```

### Typography

```css
/* Font Stack */
--font-primary: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
--font-mono: 'Fira Code', 'Cascadia Code', 'Consolas', monospace;

/* Font Sizes */
--text-xs: 0.75rem;      /* 12px */
--text-sm: 0.875rem;     /* 14px */
--text-base: 1rem;       /* 16px */
--text-lg: 1.125rem;     /* 18px */
--text-xl: 1.25rem;      /* 20px */
--text-2xl: 1.5rem;      /* 24px */
--text-3xl: 2rem;        /* 32px */
```

### Spacing Scale

```css
/* Spacing (matching Tailwind) */
--spacing-1: 0.25rem;    /* 4px */
--spacing-2: 0.5rem;     /* 8px */
--spacing-3: 0.75rem;    /* 12px */
--spacing-4: 1rem;       /* 16px */
--spacing-6: 1.5rem;     /* 24px */
--spacing-8: 2rem;       /* 32px */
```

### Component Patterns

#### Card Component
```tsx
<Card>
  <CardHeader>
    <CardTitle>Title</CardTitle>
    <Badge variant="success">Active</Badge>
  </CardHeader>
  <CardBody>
    Content
  </CardBody>
  <CardFooter>
    Actions
  </CardFooter>
</Card>
```

#### Status Badges
```tsx
<Badge variant="success">Approved</Badge>
<Badge variant="warning">Pending</Badge>
<Badge variant="error">Failed</Badge>
<Badge variant="info">In Progress</Badge>
```

#### Action Buttons
```tsx
<ActionButtons>
  <Button variant="primary" onClick={onApprove}>
    ✅ Approve
  </Button>
  <Button variant="secondary" onClick={onReject}>
    ✍️ Give Feedback
  </Button>
</ActionButtons>
```

### Animations

```css
/* Fade In */
@keyframes fadeIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}

/* Pulse Ring */
@keyframes pulseRing {
  from { transform: scale(1); opacity: 1; }
  to { transform: scale(1.4); opacity: 0; }
}

/* Progress Shimmer */
@keyframes shimmer {
  from { background-position: 200% 0; }
  to { background-position: -200% 0; }
}
```

---

## 8. Implementation Roadmap

### Phase 1: Foundation (Week 1)

#### Setup & Configuration
- [ ] Initialize Next.js 14 project with TypeScript
- [ ] Configure TailwindCSS with custom theme
- [ ] Set up directory structure
- [ ] Install and configure dependencies
- [ ] Create environment configuration
- [ ] Set up ESLint and Prettier

#### Core Infrastructure
- [ ] Create Zustand stores (workflow, config, UI)
- [ ] Set up React Query with API client
- [ ] Implement WebSocket client
- [ ] Create custom hooks (useWorkflow, useAgents, useWebSocket)
- [ ] Build error boundary and loading components
- [ ] Set up toast notification system

#### Layout Components
- [ ] Build Header component with branding
- [ ] Create enhanced Sidebar with LLM config
- [ ] Implement responsive layout structure
- [ ] Add theme provider and dark mode toggle

### Phase 2: Critical Features (Week 2)

#### Tab 1: Project Requirement
- [ ] Create ProjectRequirement component
- [ ] Build project name input with validation
- [ ] Implement requirements textarea
- [ ] Add "Let's Start" button with workflow initialization
- [ ] Integrate with POST /api/v2/projects endpoint
- [ ] Handle error states and validation

#### Tab 2: User Stories
- [ ] Create UserStories component
- [ ] Build UserStoryCard component with priority badges
- [ ] Implement user story list rendering
- [ ] Create FeedbackPanel for reviews
- [ ] Add approve/reject functionality
- [ ] Integrate with approval API

#### Tab 3: Design Documents
- [ ] Create DesignDocuments component
- [ ] Build MarkdownRenderer for functional design
- [ ] Build MarkdownRenderer for technical design
- [ ] Implement sub-tabs for design types
- [ ] Add review and feedback system
- [ ] Integrate with review flow API

#### Progress Tracker
- [ ] Create ProgressTracker component
- [ ] Build visual stepper with 8 phases
- [ ] Implement animated current phase indicator
- [ ] Add percentage calculation logic
- [ ] Style with matching Streamlit design
- [ ] Add responsive behavior

### Phase 3: Workflow Tabs (Week 3)

#### Tab 4: Code Generation
- [ ] Create CodeGeneration component
- [ ] Build CodeBlock with syntax highlighting
- [ ] Implement SecurityPanel for recommendations
- [ ] Add approve/implement buttons
- [ ] Handle security review flow
- [ ] Integrate with code review API

#### Tab 5: Test Cases
- [ ] Create TestCases component
- [ ] Render test cases as markdown
- [ ] Add review panel
- [ ] Implement approve/feedback buttons
- [ ] Connect to test case API

#### Tab 6: QA Testing
- [ ] Create QATesting component
- [ ] Display QA testing comments
- [ ] Add "Fix testing issues" button
- [ ] Implement feedback flow
- [ ] Connect to QA API

#### Tab 7: Deployment
- [ ] Create Deployment component
- [ ] Display deployment configuration
- [ ] Add "Proceed to Artifacts" button
- [ ] Implement stage transition
- [ ] Connect to deployment API

#### Tab 8: Artifacts
- [ ] Create Artifacts component
- [ ] Build FileList for artifact display
- [ ] Add download functionality
- [ ] Implement file preview
- [ ] Connect to artifacts API

### Phase 4: Advanced Features (Week 4)

#### Tab 9: Agent Dashboard
- [ ] Create AgentDashboard component
- [ ] Build AgentCard for each agent
- [ ] Display agent status and tasks
- [ ] Implement real-time status updates
- [ ] Add WebSocket integration
- [ ] Show agent communication history

#### Tab 10: Integrations
- [ ] Create Integrations component
- [ ] Build IntegrationCard (GitHub, Jira, Slack)
- [ ] Add connection status indicators
- [ ] Implement configure buttons
- [ ] Connect to integrations API

#### Tab 11: Workflow Graph
- [ ] Create WorkflowGraph component
- [ ] Implement DiagramRenderer with Mermaid
- [ ] Build interactive visualization
- [ ] Add legend and tooltips
- [ ] Show current stage highlight

#### Tab 12: Live Sandbox
- [ ] Create LiveSandbox component
- [ ] Build code editor with Monaco
- [ ] Implement Python executor (if backend supported)
- [ ] Add output display panel
- [ ] Handle execution errors

### Phase 5: Polish & Optimization (Week 5)

#### Performance Optimization
- [ ] Implement code splitting and lazy loading
- [ ] Optimize bundle size
- [ ] Add loading skeletons for all components
- [ ] Implement virtual scrolling for large lists
- [ ] Cache API responses appropriately
- [ ] Optimize re-renders with React.memo

#### UX Enhancements
- [ ] Add keyboard shortcuts
- [ ] Implement drag-and-drop for file uploads
- [ ] Add contextual help tooltips
- [ ] Create onboarding tour
- [ ] Implement undo/redo for certain actions
- [ ] Add confirmation dialogs for destructive actions

#### Accessibility
- [ ] Add ARIA labels to all interactive elements
- [ ] Implement keyboard navigation
- [ ] Ensure color contrast meets WCAG AA
- [ ] Add screen reader support
- [ ] Test with accessibility tools

#### Testing
- [ ] Write unit tests for utilities and hooks
- [ ] Create component tests with React Testing Library
- [ ] Add integration tests for workflows
- [ ] Implement E2E tests with Playwright
- [ ] Set up CI/CD for automated testing

### Phase 6: Deployment & Documentation (Week 6)

#### Documentation
- [ ] Create component documentation with Storybook
- [ ] Write API integration guide
- [ ] Document state management patterns
- [ ] Create deployment guide
- [ ] Write user manual

#### Deployment
- [ ] Set up production build configuration
- [ ] Configure environment variables
- [ ] Deploy to Vercel or similar platform
- [ ] Set up monitoring and analytics
- [ ] Configure error tracking (Sentry)

---

## 9. Testing Strategy

### Unit Tests
- **Utilities**: 100% coverage for formatters, validators, helpers
- **Hooks**: Test all custom hooks with @testing-library/react-hooks
- **Store**: Test Zustand store actions and state updates

### Component Tests
- **Shared Components**: Test all shared UI components
- **Workflow Tabs**: Test each tab component in isolation
- **Layout Components**: Test header, sidebar, footer

### Integration Tests
- **Workflow Flow**: Test complete workflow from start to artifacts
- **API Integration**: Mock API calls and test error handling
- **WebSocket**: Test real-time updates and reconnection

### E2E Tests
- **Critical Paths**: Test complete user journeys
- **Cross-browser**: Test on Chrome, Firefox, Safari
- **Responsive**: Test on mobile, tablet, desktop

### Testing Tools
```json
{
  "devDependencies": {
    "@testing-library/react": "^14.0.0",
    "@testing-library/jest-dom": "^6.0.0",
    "@testing-library/user-event": "^14.0.0",
    "@playwright/test": "^1.40.0",
    "jest": "^29.0.0",
    "jest-environment-jsdom": "^29.0.0"
  }
}
```

---

## 10. Deployment Considerations

### Environment Variables

```bash
# .env.local
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
NEXT_PUBLIC_APP_NAME=DevPilot
NEXT_PUBLIC_ENABLE_ANALYTICS=false
```

### Build Configuration

```javascript
// next.config.mjs
/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  swcMinify: true,
  images: {
    domains: ['localhost'],
  },
  env: {
    NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL,
  },
};

export default nextConfig;
```

### Performance Targets
- **First Contentful Paint**: < 1.5s
- **Time to Interactive**: < 3.5s
- **Lighthouse Score**: > 90
- **Bundle Size**: < 250KB (gzipped)

### Browser Support
- Chrome/Edge: Last 2 versions
- Firefox: Last 2 versions
- Safari: Last 2 versions
- Mobile Safari: iOS 13+
- Chrome Android: Last 2 versions

### Deployment Platforms
- **Recommended**: Vercel (optimized for Next.js)
- **Alternatives**: Netlify, AWS Amplify, Railway
- **Self-hosted**: Docker container with Node.js

---

## Appendix

### Required Dependencies

```json
{
  "dependencies": {
    "next": "^14.2.0",
    "react": "^18.3.0",
    "react-dom": "^18.3.0",
    "typescript": "^5.0.0",
    "@tanstack/react-query": "^5.0.0",
    "zustand": "^4.5.0",
    "axios": "^1.6.7",
    "react-hot-toast": "^2.4.1",
    "lucide-react": "^0.344.0",
    "clsx": "^2.1.0",
    "tailwind-merge": "^2.2.1",
    "react-markdown": "^9.0.0",
    "prism-react-renderer": "^2.3.0",
    "framer-motion": "^11.0.0",
    "mermaid": "^10.8.0",
    "recharts": "^2.10.0",
    "@monaco-editor/react": "^4.6.0",
    "socket.io-client": "^4.6.0"
  },
  "devDependencies": {
    "@types/node": "^20",
    "@types/react": "^18",
    "@types/react-dom": "^18",
    "autoprefixer": "^10.4.18",
    "postcss": "^8.4.35",
    "tailwindcss": "^3.4.1",
    "eslint": "^8.57.0",
    "eslint-config-next": "^14.2.0",
    "prettier": "^3.2.0",
    "@testing-library/react": "^14.0.0",
    "@playwright/test": "^1.40.0"
  }
}
```

### Key Files Reference

| File | Purpose |
|------|---------|
| [`streamlit_app.py`](../src/dev_pilot/ui/streamlit_ui/streamlit_app.py:1) | Source Streamlit implementation |
| [`custom.css`](../src/dev_pilot/ui/streamlit_ui/custom.css:1) | Streamlit styling to replicate |
| [`fastapi_app.py`](../src/dev_pilot/api/fastapi_app.py:1) | Backend API endpoints |
| [`constants.py`](../src/dev_pilot/utils/constants.py) | Stage constants |

---

## Conclusion

This implementation plan provides a comprehensive roadmap to develop a production-ready React UI for DevPilot that maintains feature parity with the Streamlit application while offering improved performance, better maintainability, and a more polished user experience.

The phased approach ensures critical features are implemented first, with 6 weeks allocated for complete implementation including testing and deployment. Each component is designed to be modular, reusable, and thoroughly tested.

The architecture leverages modern React patterns, Next.js 14 features, and industry-standard libraries to create a scalable, maintainable codebase that can evolve with the project's needs.
