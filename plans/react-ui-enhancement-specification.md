# React UI Enhancement Specification
## Matching Streamlit UI Feature-for-Feature

### Executive Summary
The current React UI is a basic implementation. This specification details the comprehensive enhancements needed to match the Streamlit UI's appearance, functionality, and user experience.

---

## 1. Missing Features Analysis

### Current Status
- ✅ Basic project requirements form
- ✅ Simple sidebar navigation
- ✅ Basic LLM configuration
- ✅ 6 workflow tabs (partial implementation)
- ❌ Advanced styling and animations
- ❌ Agent Dashboard
- ❌ Integrations Panel
- ❌ Workflow Graph visualization
- ❌ Artifact Viewer
- ❌ Live Sandbox
- ❌ Enhanced Progress Tracker
- ❌ Notification system
- ❌ Agent status monitoring

### Streamlit UI Features (Must Implement)
1. **12 Tab System** instead of current 8
   - Project Requirement ✅
   - User Stories ✅
   - Design Documents ✅
   - Code Generation ✅
   - Test Cases ✅
   - QA Testing ✅
   - Deployment ⚠️ (placeholder only)
   - Artifacts ⚠️ (placeholder only)
   - **Agent Dashboard** ❌ (missing)
   - **Integrations** ❌ (missing)
   - **Workflow Graph** ❌ (missing)
   - **Live Sandbox** ❌ (missing)

2. **Enhanced Components**
   - Progress Tracker with animations
   - Agent status cards
   - Integration connection cards
   - Artifact viewer with tabs
   - Timeline components
   - Notification toasts
   - Code block with syntax highlighting
   - Status badges with pulsing effects

---

## 2. Design System Requirements

### Color Palette (from advanced_style.css)
```css
Primary: #2563eb (Blue)
Secondary: #10b981 (Green)
Accent: #f59e0b (Orange)
Success: #10b981
Warning: #f59e0b
Error: #ef4444
Info: #3b82f6

Agent Status Colors:
- Idle: #94a3b8 (Gray)
- Working: #06b6d4 (Cyan) + animation
- Completed: #10b981 (Green)
- Error: #ef4444 (Red)
- Waiting: #f59e0b (Orange)

Backgrounds:
- Primary: #ffffff
- Secondary: #f8fafc
- Tertiary: #f1f5f9
- Card: #ffffff

Text:
- Primary: #1e293b
- Secondary: #475569
- Muted: #64748b

Borders:
- Default: #e2e8f0
- Light: #f1f5f9
```

### Shadow System
```css
Small: 0 1px 2px rgba(0, 0, 0, 0.05)
Medium: 0 4px 6px rgba(0, 0, 0, 0.07)
Large: 0 10px 15px rgba(0, 0, 0, 0.1)
```

### Animation Timing
```css
Fast: 150ms ease-in-out
Normal: 250ms ease-in-out
Slow: 350ms ease-in-out
```

---

## 3. Component Specifications

### 3.1 Enhanced Progress Tracker
**Features:**
- Visual step indicators with icons
- Color-coded status (completed/active/pending)
- Animated pulse effect on active step
- Progress bar with shimmer animation
- Completion percentage display

**CSS Classes:**
- `.progress-tracker-container`
- `.progress-step` (completed/active/pending)
- `.progress-step-icon`
- `@keyframes pulse` animation

**Implementation:**
```typescript
interface ProgressStep {
  id: string;
  label: string;
  icon: string;
  status: 'completed' | 'active' | 'pending';
}
```

### 3.2 Agent Dashboard Tab
**Features:**
- Grid of agent cards (8 agents)
- Real-time status indicators
- Agent avatars with gradients
- Metrics display (tasks completed, avg time, success rate)
- Status badges with animations
- Mini agent timeline

**Agents to Display:**
1. 🎯 Supervisor Agent
2. 📋 Business Analyst Agent
3. 🏗️ Architect Agent
4. 💻 Developer Agent
5. 🔍 Code Review Agent
6. 🔒 Security Agent
7. 🧪 QA Agent
8. 🚀 DevOps Agent

**CSS Classes:**
- `.agent-card` with hover effects
- `.agent-avatar` with gradient backgrounds
- `.agent-status-badge` (idle/working/completed/error)
- `.agent-metrics` grid
- `@keyframes statusPulse`

### 3.3 Integrations Panel Tab
**Features:**
- Integration cards for external services
- Connection status indicators
- Configuration forms
- Test connection buttons
- Activity logs

**Integrations:**
1. **Slack** (Logo: #4A154B gradient)
   - Webhook URL input
   - Channel selection
   - Test notification
2. **Jira** (Logo: #0052CC gradient)
   - API token
   - Project key
   - Issue type mapping
3. **GitHub** (Logo: #24292e gradient)
   - Personal access token
   - Repository selection
   - Branch strategy
4. **Webhook** (Logo: #FF9800 gradient)
   - Custom webhook URLs
   - Event subscriptions
   - Payload templates

**CSS Classes:**
- `.integration-card` (connected/disconnected states)
- `.integration-logo` with service-specific gradients
- `.integration-status-dot` with glow effect

### 3.4 Workflow Graph Tab
**Features:**
- Interactive SVG/Canvas visualization
- Node-edge graph representation
- Color-coded stages (active/completed/pending)
- Animated flow indicators
- Zoom and pan controls
- Legend

**Implementation Options:**
- React Flow library
- D3.js integration
- Custom SVG rendering

**CSS Classes:**
- `.workflow-graph-container`
- `.workflow-node` (active/completed states)
- `.workflow-edge` with flow animation
- `@keyframes flowAnimation`

### 3.5 Artifact Viewer Component
**Features:**
- Tabbed interface for different artifact types
- Markdown rendering
- Code syntax highlighting (Prism/Highlight.js)
- Download buttons
- Copy to clipboard
- File tree navigation

**Artifact Types:**
- User Stories (Markdown)
- Design Documents (Markdown)
- Generated Code (Syntax highlighted)
- Test Cases (Markdown)
- Deployment Config (YAML/JSON)

**CSS Classes:**
- `.artifact-viewer`
- `.artifact-tabs` with active state
- `.artifact-content` with scroll
- `.code-block` with header and copy button

### 3.6 Live Sandbox Tab
**Features:**
- Code editor (Monaco Editor recommended)
- Execute Python code button
- Output display area
- Error handling
- Restricted execution environment
- Example code snippets

**Security:**
- Backend API endpoint for safe execution
- Timeout limits
- Resource constraints
- Whitelist of allowed modules

### 3.7 Notification Toast System
**Features:**
- Fixed position (top-right)
- Auto-dismiss after 5 seconds
- Slide-in animation
- Color-coded by type (success/error/warning/info)
- Close button
- Stack multiple notifications

**CSS Classes:**
- `.notification-container`
- `.notification-toast` (success/error/warning/info)
- `@keyframes slideIn` and `@keyframes fadeOut`

### 3.8 Enhanced Sidebar
**Additional Features:**
- Mini agent status section (when workflow active)
- Quick stats panel
- Workflow overview graph thumbnail
- Collapsible sections

---

## 4. Animation Requirements

### Required Animations

1. **Pulse Animation** (Active Progress Step)
```css
@keyframes pulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(37, 99, 235, 0.2); }
  50% { box-shadow: 0 0 0 10px rgba(37, 99, 235, 0); }
}
```

2. **Status Pulse** (Working Agent)
```css
@keyframes statusPulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.6; }
}
```

3. **Progress Shimmer**
```css
@keyframes progressShimmer {
  0% { background-position: 200% 0; }
  100% { background-position: -200% 0; }
}
```

4. **Slide In** (Notifications)
```css
@keyframes slideIn {
  from { opacity: 0; transform: translateX(100%); }
  to { opacity: 1; transform: translateX(0); }
}
```

5. **Fade In** (Cards)
```css
@keyframes fadeIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}
```

6. **Skeleton Loading**
```css
@keyframes skeletonLoading {
  0% { background-position: 200% 0; }
  100% { background-position: -200% 0; }
}
```

7. **Spin** (Loading spinner)
```css
@keyframes spin {
  to { transform: rotate(360deg); }
}
```

---

## 5. New Dependencies Required

### UI Libraries
```json
{
  "dependencies": {
    "@monaco-editor/react": "^4.6.0",  // Code editor for Live Sandbox
    "react-flow-renderer": "^10.3.17", // Workflow graph visualization
    "react-syntax-highlighter": "^15.5.0", // Code highlighting
    "react-markdown": "^9.0.1",        // Already added
    "mermaid": "^10.6.1",              // Diagram rendering (optional)
    "d3": "^7.8.5",                    // Graph visualization (optional)
    "@tanstack/react-query": "^5.28.0" // Already added
  }
}
```

---

## 6. Implementation Priority

### Phase 1: Core Enhancements (Critical)
1. ✅ Update design system (colors, shadows, animations)
2. ✅ Enhance Progress Tracker with animations
3. ✅ Implement Notification Toast system
4. ✅ Add missing CSS animations
5. ✅ Improve card hover effects

### Phase 2: Missing Tabs (High Priority)
6. ✅ Agent Dashboard tab with full functionality
7. ✅ Integrations Panel tab
8. ✅ Workflow Graph visualization tab
9. ✅ Complete Deployment tab (not just placeholder)
10. ✅ Complete Artifacts tab with viewer

### Phase 3: Advanced Features (Medium Priority)
11. ✅ Live Sandbox with code execution
12. ✅ Enhanced sidebar with agent status
13. ✅ Timeline component for activity log
14. ✅ Skeleton loading states

### Phase 4: Polish (Low Priority)
15. ✅ Code block with copy functionality
16. ✅ Tooltips
17. ✅ Responsive optimizations
18. ✅ Print styles

---

## 7. File Structure Changes

### New Files to Create
```
devpilot-ui/src/
├── components/
│   ├── workflow/
│   │   ├── AgentDashboard.tsx          // NEW
│   │   ├── IntegrationsPanel.tsx       // NEW
│   │   ├── WorkflowGraph.tsx           // NEW
│   │   ├── ArtifactViewer.tsx          // NEW
│   │   ├── LiveSandbox.tsx             // NEW
│   │   ├── Deployment.tsx              // ENHANCE
│   │   ├── EnhancedProgressTracker.tsx // ENHANCE
│   │   └── NotificationToast.tsx       // NEW
│   ├── shared/
│   │   ├── Timeline.tsx                // NEW
│   │   ├── CodeBlock.tsx               // NEW
│   │   ├── StatusBadge.tsx             // NEW
│   │   ├── AgentCard.tsx               // NEW
│   │   ├── IntegrationCard.tsx         // NEW
│   │   └── Skeleton.tsx                // NEW
├── lib/
│   ├── hooks/
│   │   ├── useAgentStatus.ts           // NEW
│   │   ├── useNotifications.ts         // NEW
│   │   └── useIntegrations.ts          // NEW
│   ├── utils/
│   │   ├── animations.ts               // NEW
│   │   └── codeHighlight.ts            // NEW
└── styles/
    └── streamlit-enhanced.css          // NEW - Port Streamlit CSS
```

---

## 8. API Integration Points

### New API Endpoints Needed
```typescript
// Agent Status
GET /api/v2/agents/status
GET /api/v2/agents/:agentId/metrics

// Integrations
GET /api/v2/integrations
POST /api/v2/integrations/:service/connect
POST /api/v2/integrations/:service/test

// Workflow Graph
GET /api/v2/workflow/graph/:taskId

// Sandbox Execution
POST /api/v2/sandbox/execute

// Artifacts
GET /api/v2/projects/:projectId/artifacts
GET /api/v2/projects/:projectId/artifacts/:artifactId
```

---

## 9. Testing Requirements

### Component Tests
- [ ] Agent Dashboard renders correctly
- [ ] Progress Tracker animations work
- [ ] Notifications appear and dismiss
- [ ] Integration cards show correct status
- [ ] Workflow graph visualizes properly
- [ ] Code highlighting works
- [ ] Live Sandbox executes code safely

### Integration Tests
- [ ] API calls succeed
- [ ] Real-time updates work
- [ ] State persists correctly
- [ ] Navigation between tabs works

### Visual Regression Tests
- [ ] Screenshot comparisons with Streamlit UI
- [ ] Responsive layout on mobile/tablet/desktop
- [ ] Dark mode support (future)

---

## 10. Success Criteria

The React UI will be considered complete when:

1. ✅ All 12 tabs are implemented and functional
2. ✅ Visual appearance matches Streamlit UI ≥95%
3. ✅ All animations are smooth and performant
4. ✅ Agent dashboard shows real-time status
5. ✅ Integrations can be configured and tested
6. ✅ Workflow graph visualizes current state
7. ✅ Artifacts can be viewed and downloaded
8. ✅ Live Sandbox executes code safely
9. ✅ Notifications work for all user actions
10. ✅ No console errors or warnings
11. ✅ Build succeeds with 0 errors
12. ✅ Responsive on all screen sizes

---

## 11. Timeline Estimate

**Note:** Per instructions, no time estimates provided. Focus on quality implementation.

---

## 12. Next Steps

1. Review and approve this specification
2. Switch to Code mode for implementation
3. Implement Phase 1 enhancements
4. Implement Phase 2 missing tabs
5. Add Phase 3 advanced features
6. Polish with Phase 4 improvements
7. Test thoroughly
8. Deploy and validate

---

**Document Version:** 1.0  
**Created:** 2026-01-02  
**Status:** Ready for Implementation
