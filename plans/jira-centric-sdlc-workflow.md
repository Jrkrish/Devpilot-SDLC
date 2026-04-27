# Jira-Centric SDLC Workflow Integration Plan

## Overview

Transform DevPilot to use Jira as the central project management hub throughout the entire Software Development Lifecycle, mirroring how real development teams operate.

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              JIRA (Central Hub)                              │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐ │
│  │   EPICS     │  │   STORIES   │  │    TASKS    │  │       BUGS          │ │
│  │ Requirements│  │ User Stories│  │ Dev Tasks   │  │   QA Issues         │ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                    ┌───────────────┴───────────────┐
                    │     MCP-Atlassian Server      │
                    │  (Bidirectional Sync)         │
                    └───────────────┬───────────────┘
                                    │
┌─────────────────────────────────────────────────────────────────────────────┐
│                           DevPilot AI Agents                                 │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────────┐│
│  │                    VALIDATOR AGENT (LangGraph)                          ││
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────────────┐ ││
│  │  │ Requirement│  │ Duplicate  │  │  Format    │  │    Workflow        │ ││
│  │  │ Validation │  │ Detection  │  │ Validation │  │   Sequencing       │ ││
│  │  └────────────┘  └────────────┘  └────────────┘  └────────────────────┘ ││
│  └─────────────────────────────────────────────────────────────────────────┘│
│                                                                              │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐ │
│  │ Requirements│  │ User Story  │  │   Design    │  │    Development      │ │
│  │   Agent     │  │   Agent     │  │   Agent     │  │      Agent          │ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────────────┘ │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐ │
│  │     QA      │  │  Security   │  │ Deployment  │  │    Orchestrator     │ │
│  │   Agent     │  │   Agent     │  │   Agent     │  │      Agent          │ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Validator Agent (LangGraph)

The Validator Agent is a LangGraph-based agent that validates and checks:

1. **Requirements Validation** - Ensures requirements from Jira are complete and valid
2. **Duplicate Detection** - Uses content hashing to prevent duplicate stories/designs/code
3. **Format Validation** - Validates required fields for each phase item type
4. **Workflow Sequencing** - Ensures phases execute in correct order with prerequisites

### LangGraph Workflow

```
START → Initialize → Validate Requirements → Check Duplicates → Validate Format → Validate Workflow → Finalize → END
```

### API Endpoints

- `POST /api/v1/jira-workflow/validate` - Full validation before push
- `GET /api/v1/jira-workflow/validation-status/{execution_id}` - Get validation results
- `POST /api/v1/jira-workflow/check-duplicates/{phase}` - Quick duplicate check

## Jira Issue Type Mapping

| DevPilot Phase | Jira Issue Type | Status Flow |
|----------------|-----------------|-------------|
| Requirements | Epic | To Do → In Progress → Done |
| User Stories | Story | Backlog → To Do → In Progress → Review → Done |
| Design Documents | Sub-task (under Story) | To Do → In Progress → Done |
| Development Tasks | Task | To Do → In Progress → Code Review → Done |
| Test Cases | Sub-task (under Story) | To Do → In Progress → Passed/Failed |
| Bugs | Bug | Open → In Progress → Resolved → Closed |
| Deployment | Task | To Do → In Progress → Deployed |

## Workflow Phases

### Phase 1: Requirements Management (Jira Epics)

**Input:** User provides project requirements in natural language
**Process:**
1. Requirements Agent analyzes input
2. Creates Epic in Jira with structured requirements
3. Links related requirements as sub-tasks

**MCP Tools Used:**
- `jira_create_issue` (type: Epic)
- `jira_update_issue`
- `jira_add_comment`

### Phase 2: User Story Generation (Jira Stories)

**Input:** Jira Epic with requirements
**Process:**
1. User Story Agent fetches Epic from Jira
2. Generates user stories with acceptance criteria
3. Creates Stories linked to Epic
4. Each story includes: Title, Description, Acceptance Criteria, Story Points

**MCP Tools Used:**
- `jira_get_issue` (fetch Epic)
- `jira_create_issue` (type: Story)
- `jira_link_issues` (link Story to Epic)

### Phase 3: Design & Architecture (Jira Sub-tasks)

**Input:** Jira Stories
**Process:**
1. Design Agent fetches Stories
2. Generates technical design documents
3. Creates design sub-tasks under each Story
4. Stores design in Confluence (optional)

**MCP Tools Used:**
- `jira_get_issue`
- `jira_create_issue` (type: Sub-task)
- `confluence_create_page` (optional)

### Phase 4: Development (Jira Tasks)

**Input:** Design documents from Jira
**Process:**
1. Development Agent fetches design sub-tasks
2. Generates code based on design
3. Creates development Tasks
4. Updates task with code snippets/links

**MCP Tools Used:**
- `jira_get_issue`
- `jira_create_issue` (type: Task)
- `jira_transition_issue` (move to In Progress)
- `jira_add_comment` (code updates)

### Phase 5: Testing (Jira Test Sub-tasks)

**Input:** Completed development Tasks
**Process:**
1. QA Agent fetches Tasks marked as "Code Review"
2. Generates test cases
3. Creates test sub-tasks
4. Records test results as comments
5. Creates Bug issues for failures

**MCP Tools Used:**
- `jira_search` (JQL: status = "Code Review")
- `jira_create_issue` (type: Sub-task for tests)
- `jira_create_issue` (type: Bug for failures)
- `jira_transition_issue`

### Phase 6: Security Review (Jira Security Sub-tasks)

**Input:** Code from development phase
**Process:**
1. Security Agent reviews code
2. Creates security review sub-tasks
3. Logs vulnerabilities as Bugs (priority: Critical/High)

**MCP Tools Used:**
- `jira_create_issue` (type: Bug, label: security)
- `jira_add_comment`

### Phase 7: Deployment (Jira Deployment Tasks)

**Input:** Approved Stories/Tasks
**Process:**
1. Deployment Agent fetches approved items
2. Generates deployment scripts
3. Creates deployment Task
4. Updates with deployment status

**MCP Tools Used:**
- `jira_search` (JQL: status = "Ready for Deploy")
- `jira_create_issue` (type: Task, label: deployment)
- `jira_transition_issue` (Deployed)

## Implementation Tasks

### Task 1: Update MCP Jira Integration

- [x] Install mcp-atlassian
- [x] Configure with direct executable path
- [x] Fix all parameter names (snake_case)
- [x] Add all MCP tool methods
- [x] Test connection with WD-1

### Task 2: Create Jira Workflow Service

Create `src/dev_pilot/integrations/jira_workflow_service.py`:
- [x] Centralized Jira operations
- [x] Issue type templates
- [x] Status transition logic
- [x] Sprint management
- [x] create_task method for design/code

### Task 3: Create Validator Agent (LangGraph)

Created `src/dev_pilot/agents/validator_agent.py`:
- [x] LangGraph-based validation workflow
- [x] Requirements validation (completeness check)
- [x] Duplicate detection using content hashing
- [x] Format validation for stories/designs/code
- [x] Workflow sequencing validation
- [x] Integration with orchestrator

### Task 4: Update Agents for Jira Integration

Update each agent to:
1. [x] Read input from Jira (instead of local files)
2. [x] Write output to Jira (instead of artifacts/)
3. [ ] Update issue status via transitions
4. [ ] Add comments for progress updates

### Task 5: Update Orchestrator

Modify orchestrator to:
1. [x] Use Jira as source of truth
2. [x] Track workflow via Jira status
3. [x] Integrate ValidatorAgent for duplicate prevention
4. [x] HITL methods for stories/design/code

### Task 6: Update FastAPI Endpoints

New endpoints:
- [x] `POST /api/v1/jira/workflow/start` - Start SDLC from Epic
- [x] `GET /api/v1/jira/workflow/status` - Get workflow status
- [x] `POST /api/v1/jira/workflow/advance` - Advance to next phase
- [x] `POST /api/v1/jira-workflow/validate` - Validate items
- [x] `GET /api/v1/jira-workflow/validation-status` - Get validation results
- [x] `POST /api/v1/jira-workflow/check-duplicates` - Quick duplicate check

### Task 7: Update React UI

Add Jira integration to dashboard:
- [x] Display Jira board view
- [x] Show real-time status updates
- [x] Link to Jira issues
- [x] HITL components for review

## MCP-Atlassian Available Tools

Based on mcp-atlassian server:

| Tool Name | Description | Parameters |
|-----------|-------------|------------|
| `jira_get_issue` | Get issue details | `issue_key` |
| `jira_create_issue` | Create new issue | `project_key`, `summary`, `description`, `issue_type` |
| `jira_update_issue` | Update issue fields | `issue_key`, `fields` |
| `jira_search` | Search with JQL | `jql`, `max_results` |
| `jira_get_transitions` | Get available transitions | `issue_key` |
| `jira_transition_issue` | Change issue status | `issue_key`, `transition_id` |
| `jira_add_comment` | Add comment to issue | `issue_key`, `body` |
| `jira_get_projects` | List all projects | - |
| `jira_get_boards` | List all boards | - |
| `jira_get_sprints` | Get sprints for board | `board_id` |

## Configuration

```env
# .env
JIRA_DOMAIN=sdlcproject.atlassian.net
JIRA_EMAIL=fyzalfaz623@gmail.com
JIRA_API_TOKEN=<token>
JIRA_PROJECT_KEY=DEV
MCP_ATLASSIAN_EXE=C:\Users\Fyzal\AppData\Roaming\Python\Python312\Scripts\mcp-atlassian.exe
```

## Priority Implementation Order

1. **Fix MCP Integration** - Get basic operations working
2. **Create Jira Workflow Service** - Centralized Jira logic
3. **Update Requirements Agent** - Read/write to Jira Epics
4. **Update User Story Agent** - Create Stories from Epics
5. **Update remaining agents** - Full Jira integration
6. **Update FastAPI** - New workflow endpoints
7. **Update UI** - Jira visualization

## Success Criteria

- [ ] Can create Epic from requirements input
- [ ] Can generate and create Stories from Epic
- [ ] Can track progress via Jira status
- [ ] All agents read/write to Jira
- [ ] UI shows real-time Jira status
- [ ] End-to-end workflow completes in Jira
