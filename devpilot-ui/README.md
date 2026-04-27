# DevPilot React UI

Modern React-based user interface for DevPilot AI-Powered SDLC platform with **Jira-style Project Management**, built with Next.js 14, TypeScript, and TailwindCSS.

## ✨ New Features

### 🎯 Jira Integration (Latest)
- **Kanban Boards**: Drag-and-drop issue tracking for requirements and user stories
- **Issue Management**: Create, edit, delete, and filter issues with multiple types (Story, Task, Bug, Epic, Requirement)
- **Priority Levels**: 5-level priority system with visual indicators
- **Workflow Tracking**: Move issues through To Do → In Progress → In Review → Done
- **Story Points**: Agile estimation and velocity tracking
- **Team Collaboration**: Assign team members, add labels, and track progress

📚 **Documentation**:
- [JIRA_INTEGRATION.md](JIRA_INTEGRATION.md) - Complete feature documentation
- [JIRA_QUICK_START.md](JIRA_QUICK_START.md) - Quick start guide
- [JIRA_VISUAL_DEMO.md](JIRA_VISUAL_DEMO.md) - Visual walkthrough
- [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md) - Technical summary

## 🚀 Quick Start

### Prerequisites

- Node.js 18+ and npm
- Python backend running on `http://localhost:8000`

### Installation

```bash
# Navigate to the UI directory
cd "DevPilot-main Phase 2/DevPilot-main/devpilot-ui"

# Install dependencies
npm install

# Create environment file
cp .env.example .env.local

# Start development server
npm run dev
```

The application will be available at [http://localhost:3000](http://localhost:3000)

## 📁 Project Structure

```
devpilot-ui/
├── src/
│   ├── app/                          # Next.js app router
│   │   ├── layout.tsx               # Root layout
│   │   ├── page.tsx                 # Main workflow page
│   │   └── globals.css              # Global styles
│   ├── components/
│   │   ├── shared/                   # Reusable UI components
│   │   │   ├── Button.tsx
│   │   │   ├── Card.tsx
│   │   │   ├── Badge.tsx
│   │   │   └── Input.tsx
│   │   ├── workflow/                 # Workflow-specific components
│   │   │   ├── ProgressTracker.tsx
│   │   │   ├── ProjectRequirement.tsx
│   │   │   └── UserStories.tsx
│   │   ├── layout/                   # Layout components
│   │   │   ├── Header.tsx
│   │   │   └── Sidebar.tsx
│   │   └── features/                 # Feature components
│   ├── lib/
│   │   ├── api/                      # API client and functions
│   │   │   ├── client.ts
│   │   │   └── workflow.ts
│   │   ├── store/                    # Zustand state management
│   │   │   ├── workflowStore.ts
│   │   │   └── uiStore.ts
│   │   ├── types/                    # TypeScript types
│   │   │   ├── workflow.ts
│   │   │   └── api.ts
│   │   ├── utils/                    # Utility functions
│   │   │   └── constants.ts
│   │   └── hooks/                    # Custom React hooks
│   └── styles/                       # Additional styles
├── public/                           # Static assets
├── package.json
├── tsconfig.json
├── tailwind.config.ts
└── next.config.mjs
```

## 🎯 Features

### Completed ✅

- **Type-Safe Architecture**: Full TypeScript support with comprehensive type definitions
- **State Management**: Zustand stores for workflow and UI state
- **API Integration**: Axios client with error handling and interceptors
- **Shared Components**: Button, Card, Badge, Input, Textarea
- **Constants & Configuration**: All workflow stages and LLM configurations
- **Planning Documentation**: Complete implementation plan and architecture

### Implementation Status

| Component | Status | Priority |
|-----------|--------|----------|
| Foundation (Types, Stores, API) | ✅ Complete | Critical |
| Shared UI Components | ✅ Complete | Critical |
| Progress Tracker | 🔄 In Progress | Critical |
| Project Requirement Tab | 🔄 In Progress | Critical |
| User Stories Tab | ⏳ Pending | Critical |
| Design Documents Tab | ⏳ Pending | Critical |
| Code Generation Tab | ⏳ Pending | High |
| Test Cases Tab | ⏳ Pending | High |
| QA Testing Tab | ⏳ Pending | High |
| Deployment Tab | ⏳ Pending | High |
| Artifacts Tab | ⏳ Pending | High |
| Agent Dashboard | ⏳ Pending | Medium |
| Integrations | ⏳ Pending | Medium |
| Workflow Graph | ⏳ Pending | Low |
| Live Sandbox | ⏳ Pending | Low |

## 🛠️ Development

### Available Scripts

```bash
# Development server
npm run dev

# Production build
npm run build

# Start production server
npm start

# Lint code
npm run lint

# Type check
npm run type-check
```

### Environment Variables

Create a `.env.local` file:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
NEXT_PUBLIC_APP_NAME=DevPilot
```

## 📚 Component Usage

### Button Component

```tsx
import { Button } from '@/components/shared/Button';

<Button variant="primary" size="md" onClick={handleClick}>
  Submit
</Button>
```

### Card Component

```tsx
import { Card, CardHeader, CardTitle, CardBody } from '@/components/shared/Card';

<Card>
  <CardHeader>
    <CardTitle>Title</CardTitle>
  </CardHeader>
  <CardBody>
    Content here
  </CardBody>
</Card>
```

### Badge Component

```tsx
import { Badge } from '@/components/shared/Badge';

<Badge variant="success">Active</Badge>
```

### Input Component

```tsx
import { Input, Textarea } from '@/components/shared/Input';

<Input
  label="Project Name"
  placeholder="Enter project name"
  fullWidth
/>

<Textarea
  label="Requirements"
  rows={5}
  fullWidth
/>
```

## 🏗️ State Management

### Workflow Store

```tsx
import { useWorkflowStore } from '@/lib/store/workflowStore';

function MyComponent() {
  const { taskId, projectName, setProjectName, updateState } = useWorkflowStore();
  
  return (
    <Input
      value={projectName}
      onChange={(e) => setProjectName(e.target.value)}
    />
  );
}
```

### UI Store

```tsx
import { useUIStore } from '@/lib/store/uiStore';

function MyComponent() {
  const { activeTab, setActiveTab } = useUIStore();
  
  return <TabNavigation activeTab={activeTab} onTabChange={setActiveTab} />;
}
```

## 🔌 API Integration

### Workflow API

```tsx
import { workflowAPI } from '@/lib/api/workflow';

// Create project
const result = await workflowAPI.createProject({
  project_name: 'My Project',
  requirements: ['Requirement 1', 'Requirement 2'],
  use_agents: true,
});

// Get project status
const status = await workflowAPI.getProjectStatus(taskId);

// Approve stage
await workflowAPI.approveStage(taskId, { task_id: taskId });
```

## 🎨 Styling

The UI uses TailwindCSS with custom theme matching the Streamlit design:

- **Primary Blue**: `#0062E6`
- **Primary Green**: `#4CAF50`
- **Success**: `#48bb78`
- **Warning**: `#FF9800`
- **Error**: `#F44336`

## 📖 Documentation

- [Implementation Plan](../plans/react-ui-implementation-plan.md) - Complete architecture and roadmap
- [Implementation Status](./IMPLEMENTATION_STATUS.md) - Current progress and next steps
- [API Documentation](../src/dev_pilot/api/fastapi_app.py) - Backend API reference

## 🧪 Testing

```bash
# Run tests (when implemented)
npm test

# Run E2E tests (when implemented)
npm run test:e2e
```

## 🚢 Deployment

### Build for Production

```bash
npm run build
npm start
```

### Deploy to Vercel

```bash
vercel --prod
```

### Docker Deployment

```dockerfile
FROM node:18-alpine
WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production
COPY . .
RUN npm run build
EXPOSE 3000
CMD ["npm", "start"]
```

## 📝 Next Steps

1. **Install Dependencies**: Run `npm install`
2. **Implement Progress Tracker**: Create visual workflow progress component
3. **Build Workflow Tabs**: Implement critical workflow tabs (Requirements, User Stories, Design)
4. **Enhance Sidebar**: Add LLM configuration UI
5. **Add WebSocket Support**: Real-time updates for agent status
6. **Testing**: Write unit and integration tests

## 🤝 Contributing

The UI is structured to match the Streamlit implementation while providing better performance and maintainability. When adding new features:

1. Follow the established component patterns
2. Use TypeScript types from `lib/types`
3. Manage state with Zustand stores
4. Use shared components for consistency
5. Follow TailwindCSS conventions

## 📄 License

Same license as the main DevPilot project.

## 🆘 Support

For issues or questions:
- Check [Implementation Status](./IMPLEMENTATION_STATUS.md)
- Review [Implementation Plan](../plans/react-ui-implementation-plan.md)
- Refer to backend API documentation

---

**Status**: Foundation Complete ✅ | Components In Progress 🔄

Last Updated: 2026-01-02
