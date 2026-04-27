# DevPilot – Claude Code Project Rules

## Project Overview
AI-powered SDLC automation platform. Multi-agent LangGraph backend (FastAPI + Python) with a Next.js 14 frontend. Agents automate Requirements → Design → Code → Testing → Deployment phases.

## Architecture
- **Backend**: `src/dev_pilot/` — FastAPI app, LangGraph graphs, agent nodes, integrations
- **Frontend**: `devpilot-ui/` — Next.js 14 App Router, TypeScript, Tailwind CSS
- **Primary LLM**: VS Code LM Proxy (`localhost:3456`) via GitHub Copilot extension
- **Fallback chain**: `groq_llama → groq_scout → groq_qwen → gemini`
- **State**: `src/dev_pilot/state/sdlc_state.py` — central TypedDict, add new fields here

## LLM Priority (CRITICAL)
VS Code LM Proxy is PRIMARY. Groq/Gemini are fallbacks only. Never swap this order.
The proxy wraps `gemini-3.1-pro-preview` via Copilot extension on `localhost:3456`.

## Key Files
| File | Purpose |
|---|---|
| `src/dev_pilot/api/fastapi_app.py` | App startup, LLM wiring, GraphBuilder init |
| `src/dev_pilot/graph/graph_builder.py` | LangGraph SDLC graph — nodes + edges |
| `src/dev_pilot/graph/testing_graph_builder.py` | 3-agent RTC workflow (notebook pattern) |
| `src/dev_pilot/nodes/coding_node.py` | Code gen + 5-step testing pipeline |
| `src/dev_pilot/nodes/deployment_node.py` | GitHub Actions + Docker deployment node |
| `src/dev_pilot/nodes/markdown_node.py` | Artifacts writer — reads state fields |
| `devpilot-ui/src/app/page.tsx` | Main layout, tab routing, ErrorBoundary |
| `devpilot-ui/src/components/workflow/TestCases.tsx` | Testing UI — 4 tabs, MarkdownRenderer |
| `devpilot-ui/src/lib/api/jiraWorkflow.ts` | Frontend API client |

## Coding Rules

### Backend
- All new graph nodes must follow the 3-agent pattern: Consultant/Lead → Engineer/Tester → Reviewer
- Node methods take `SDLCState` and return `{**state, new_fields}`
- New state fields go in `sdlc_state.py` first, then use in nodes
- Tool binding must use `_bind_tools_safely()` — proxy LLM doesn't support `bind_tools`
- Trim code/results before passing to later steps: use `_trim_code()` or `_summarize_results()`
- `fast_testing=True` is controlled via `FAST_TESTING=true` env var → `GraphBuilder` → `CodingNode`
- All file writes go to `output/` (deployment) or `artifacts/` (markdown artifacts)

### Frontend
- Dark theme only — background `#030014`, cards `#0f0f23`, borders `white/10`
- Use `MarkdownRenderer` for all LLM text output — never raw `<pre>` or `dangerouslySetInnerHTML`
- No `max-h-[Xvh]` height caps on content panels — let page scroll naturally
- Wrap all tab content in `<ErrorBoundary>` (already done in page.tsx)
- API base: `process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'`
- State management: `useWorkflowStore` (Zustand) + `useUIStore`

### Testing
- Unit tests: `tests/` folder, pytest, mock the LLM with `MagicMock`
- Live integration tests: top-level `test_*.py`, require `GROQ_API_KEY` in `.env`
- Latency benchmarks: `test_testing_latency.py`

## Environment Variables
```
GROQ_API_KEY=gsk_...          # Required for fallback LLM
FAST_TESTING=false             # Set true to merge testing steps 1+2 and 3+4
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## Known Issues / Fixed
- `donwload_artifacts` typo → fixed to `download_artifacts` in graph_builder.py
- VS Code proxy has no startup health check — if proxy is down, all calls silently fall to Groq
- `deployment_feedback` = review only; `deployment_scripts_final` = scripts blob (separated in finalize_deployment)
- Testing endpoint (`/generate-testing`) is a blocking 120s call — SSE streaming not yet implemented for it

## Do Not
- Do not use `bind_tools` directly on the proxy LLM or fallback chain — use `_bind_tools_safely()`
- Do not add `max-h` scroll caps to content panels in the UI
- Do not hardcode secrets — use `${{ secrets.NAME }}` in GitHub Actions templates
- Do not import `CodingNode` testing methods for the Jira workflow — use `TestingGraphBuilder` instead
- Do not modify `MarkdownArtifactsNode` field names without updating `SDLCState` and `deployment_node.py`
