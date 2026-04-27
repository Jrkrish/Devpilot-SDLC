/**
 * DevPilot LM Proxy — VS Code Extension
 *
 * Exposes the VS Code Language Model API (vscode.lm) as a local HTTP server
 * so the DevPilot FastAPI backend can use Copilot / any VS Code LM as a model provider.
 *
 * Architecture:
 *   DevPilot Backend (FastAPI)
 *       ↓ HTTP POST /generate
 *   This Extension (Express on localhost:3456)
 *       ↓ vscode.lm.selectChatModels()
 *   VS Code Language Model (Copilot, etc.)
 *       ↓ streaming response
 *   Return to DevPilot
 *
 * Endpoints:
 *   POST /generate        — Send prompt, get completion
 *   POST /chat            — Send messages array (system + user), get completion
 *   GET  /health          — Health check
 *   GET  /models          — List available models
 */
import * as vscode from "vscode";
export declare function activate(context: vscode.ExtensionContext): void;
export declare function deactivate(): void;
//# sourceMappingURL=extension.d.ts.map