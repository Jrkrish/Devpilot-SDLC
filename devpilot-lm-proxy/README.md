# DevPilot LM Proxy — VS Code Extension

Exposes the **VS Code Language Model API** (`vscode.lm`) as a local HTTP server so the DevPilot FastAPI backend can use **GitHub Copilot** (or any VS Code LM) as a model provider.

## Architecture

```
DevPilot Backend (FastAPI :8000)
        ↓ HTTP POST
VS Code Extension (Express :3456)
        ↓ vscode.lm API
GitHub Copilot / LM
        ↓ streaming response
Return to DevPilot
```

## Setup

```bash
cd devpilot-lm-proxy
npm install
npm run compile
```

## Running

1. Open this folder in VS Code (or add to workspace)
2. Press **F5** to launch Extension Development Host
3. The proxy auto-starts on port 3456
4. Server status shows in the status bar: `$(radio-tower) LM Proxy :3456`

## Commands

| Command                          | Description              |
|----------------------------------|--------------------------|
| `DevPilot: Start LM Proxy Server` | Start the Express server |
| `DevPilot: Stop LM Proxy Server`  | Stop the server          |
| `DevPilot: LM Proxy Status`       | Show server + model info |

## API Endpoints

### `POST /generate`
Simple prompt → completion.

```json
{
  "prompt": "Explain binary search in Java",
  "system": "You are a helpful assistant",  
  "vendor": "copilot"                        
}
```

Response:
```json
{
  "output": "Binary search is...",
  "model": "copilot/gpt-4o/..."
}
```

### `POST /chat`
OpenAI-compatible chat format (used by LangChain).

```json
{
  "messages": [
    {"role": "system", "content": "You are a test engineer"},
    {"role": "user", "content": "Generate test cases"}
  ],
  "vendor": "copilot"
}
```

Response (OpenAI-compatible):
```json
{
  "id": "devpilot-...",
  "object": "chat.completion",
  "model": "copilot/gpt-4o/...",
  "choices": [{
    "index": 0,
    "message": {"role": "assistant", "content": "..."},
    "finish_reason": "stop"
  }]
}
```

### `GET /health`
Health check.

### `GET /models`
List available VS Code language models.

## Configuration

| Setting                          | Default   | Description                    |
|----------------------------------|-----------|--------------------------------|
| `devpilot-lm-proxy.port`        | `3456`    | HTTP server port               |
| `devpilot-lm-proxy.autoStart`   | `true`    | Auto-start on VS Code launch   |
| `devpilot-lm-proxy.vendor`      | `copilot` | Default LM vendor              |

## Backend Integration

In `fastapi_app.py`, the VS Code LM proxy is automatically added to the LLM fallback chain when `VSCODE_LM_PROXY_URL` is set in the environment:

```bash
VSCODE_LM_PROXY_URL=http://localhost:3456
```

Or you can use it as the **primary** LLM by setting it first in the chain.
