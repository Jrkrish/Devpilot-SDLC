"use strict";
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
var __createBinding = (this && this.__createBinding) || (Object.create ? (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    var desc = Object.getOwnPropertyDescriptor(m, k);
    if (!desc || ("get" in desc ? !m.__esModule : desc.writable || desc.configurable)) {
      desc = { enumerable: true, get: function() { return m[k]; } };
    }
    Object.defineProperty(o, k2, desc);
}) : (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    o[k2] = m[k];
}));
var __setModuleDefault = (this && this.__setModuleDefault) || (Object.create ? (function(o, v) {
    Object.defineProperty(o, "default", { enumerable: true, value: v });
}) : function(o, v) {
    o["default"] = v;
});
var __importStar = (this && this.__importStar) || (function () {
    var ownKeys = function(o) {
        ownKeys = Object.getOwnPropertyNames || function (o) {
            var ar = [];
            for (var k in o) if (Object.prototype.hasOwnProperty.call(o, k)) ar[ar.length] = k;
            return ar;
        };
        return ownKeys(o);
    };
    return function (mod) {
        if (mod && mod.__esModule) return mod;
        var result = {};
        if (mod != null) for (var k = ownKeys(mod), i = 0; i < k.length; i++) if (k[i] !== "default") __createBinding(result, mod, k[i]);
        __setModuleDefault(result, mod);
        return result;
    };
})();
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.activate = activate;
exports.deactivate = deactivate;
const vscode = __importStar(require("vscode"));
const express_1 = __importDefault(require("express"));
let server = null;
let statusBarItem;
let outputChannel;
// ─── Helpers ─────────────────────────────────────────────────────────────────
function getConfig() {
    const config = vscode.workspace.getConfiguration("devpilot-lm-proxy");
    return {
        port: config.get("port", 3456),
        autoStart: config.get("autoStart", true),
        vendor: config.get("vendor", "copilot"),
    };
}
function log(msg) {
    const ts = new Date().toISOString().slice(11, 23);
    outputChannel.appendLine(`[${ts}] ${msg}`);
    console.log(`[DevPilot LM Proxy] ${msg}`);
}
/**
 * Select a LM model from VS Code.
 * If `modelId` is provided, selects that specific model by ID.
 * Otherwise picks the best available (highest maxInputTokens).
 */
async function getModel(vendor, modelId) {
    const selector = {};
    if (vendor) {
        selector.vendor = vendor;
    }
    const models = await vscode.lm.selectChatModels(selector);
    if (!models || models.length === 0) {
        return null;
    }
    // If a specific model ID was requested, find it
    if (modelId) {
        const match = models.find((m) => m.id === modelId || m.family === modelId);
        if (match) {
            log(`Selected model by ID: ${match.id} (${match.family})`);
            return match;
        }
        log(`Model '${modelId}' not found, falling back to best available`);
    }
    // Prefer models with higher maxInputTokens
    models.sort((a, b) => (b.maxInputTokens || 0) - (a.maxInputTokens || 0));
    return models[0];
}
/**
 * Send messages to the LM and collect the full response.
 */
async function sendToLM(messages, vendor, modelId) {
    const model = await getModel(vendor, modelId);
    if (!model) {
        throw new Error("No language model available. Make sure GitHub Copilot is installed and signed in.");
    }
    const response = await model.sendRequest(messages);
    let result = "";
    for await (const chunk of response.text) {
        result += chunk;
    }
    return {
        output: result,
        model: `${model.vendor}/${model.family}/${model.id}`,
    };
}
// ─── Express Server ──────────────────────────────────────────────────────────
function createExpressApp() {
    const app = (0, express_1.default)();
    app.use(express_1.default.json({ limit: "10mb" }));
    // ── Health Check ──
    app.get("/health", (_req, res) => {
        res.json({
            status: "ok",
            service: "devpilot-lm-proxy",
            uptime: process.uptime(),
        });
    });
    // ── List Available Models ──
    app.get("/models", async (_req, res) => {
        try {
            const models = await vscode.lm.selectChatModels({});
            const modelList = models.map((m) => ({
                id: m.id,
                vendor: m.vendor,
                family: m.family,
                maxInputTokens: m.maxInputTokens,
            }));
            res.json({ models: modelList });
        }
        catch (err) {
            res.status(500).json({ error: err.message });
        }
    });
    // ── Simple Prompt → Completion ──
    app.post("/generate", async (req, res) => {
        try {
            const { prompt, system, vendor, model: reqModel } = req.body;
            if (!prompt) {
                return res.status(400).json({ error: "Missing 'prompt' field" });
            }
            log(`POST /generate — prompt length: ${prompt.length}${reqModel ? ` model: ${reqModel}` : ''}`);
            const messages = [];
            if (system) {
                messages.push(vscode.LanguageModelChatMessage.User(`[SYSTEM INSTRUCTION]\n${system}\n[END SYSTEM INSTRUCTION]`));
            }
            messages.push(vscode.LanguageModelChatMessage.User(prompt));
            const result = await sendToLM(messages, vendor || getConfig().vendor, reqModel);
            log(`Response from ${result.model} — length: ${result.output.length}`);
            res.json(result);
        }
        catch (err) {
            log(`ERROR /generate: ${err.message}`);
            res.status(500).json({ error: err.message });
        }
    });
    // ── Chat Messages → Completion (LangChain-compatible) ──
    app.post("/chat", async (req, res) => {
        try {
            const { messages: msgArray, vendor, model: reqModel } = req.body;
            if (!msgArray || !Array.isArray(msgArray)) {
                return res
                    .status(400)
                    .json({ error: "Missing 'messages' array" });
            }
            log(`POST /chat — ${msgArray.length} message(s)${reqModel ? ` model: ${reqModel}` : ''}`);
            const vsMessages = msgArray.map((msg) => {
                if (msg.role === "system") {
                    // VS Code LM API doesn't have a System role — wrap in User message
                    return vscode.LanguageModelChatMessage.User(`[SYSTEM INSTRUCTION]\n${msg.content}\n[END SYSTEM INSTRUCTION]`);
                }
                else if (msg.role === "assistant") {
                    return vscode.LanguageModelChatMessage.Assistant(msg.content);
                }
                else {
                    return vscode.LanguageModelChatMessage.User(msg.content);
                }
            });
            const result = await sendToLM(vsMessages, vendor || getConfig().vendor, reqModel);
            log(`Response from ${result.model} — length: ${result.output.length}`);
            // Return in OpenAI-compatible format for LangChain
            res.json({
                id: `devpilot-${Date.now()}`,
                object: "chat.completion",
                model: result.model,
                choices: [
                    {
                        index: 0,
                        message: {
                            role: "assistant",
                            content: result.output,
                        },
                        finish_reason: "stop",
                    },
                ],
                usage: {
                    prompt_tokens: 0,
                    completion_tokens: 0,
                    total_tokens: 0,
                },
            });
        }
        catch (err) {
            log(`ERROR /chat: ${err.message}`);
            res.status(500).json({ error: err.message });
        }
    });
    return app;
}
// ─── Server Lifecycle ────────────────────────────────────────────────────────
function startServer() {
    if (server) {
        vscode.window.showInformationMessage("DevPilot LM Proxy is already running.");
        return;
    }
    const { port } = getConfig();
    const app = createExpressApp();
    server = app.listen(port, () => {
        log(`DevPilot LM Proxy running on http://localhost:${port}`);
        vscode.window.showInformationMessage(`DevPilot LM Proxy started on port ${port}`);
        updateStatusBar(true, port);
    });
    server.on("error", (err) => {
        if (err.code === "EADDRINUSE") {
            log(`Port ${port} is already in use. Try a different port.`);
            vscode.window.showErrorMessage(`Port ${port} is already in use. Change devpilot-lm-proxy.port in settings.`);
        }
        else {
            log(`Server error: ${err.message}`);
            vscode.window.showErrorMessage(`DevPilot LM Proxy error: ${err.message}`);
        }
        server = null;
        updateStatusBar(false);
    });
}
function stopServer() {
    if (server) {
        server.close(() => {
            log("DevPilot LM Proxy stopped.");
            vscode.window.showInformationMessage("DevPilot LM Proxy stopped.");
        });
        server = null;
        updateStatusBar(false);
    }
    else {
        vscode.window.showInformationMessage("DevPilot LM Proxy is not running.");
    }
}
function updateStatusBar(running, port) {
    if (running) {
        statusBarItem.text = `$(radio-tower) LM Proxy :${port}`;
        statusBarItem.tooltip = `DevPilot LM Proxy running on port ${port}`;
        statusBarItem.backgroundColor = undefined;
    }
    else {
        statusBarItem.text = `$(circle-slash) LM Proxy OFF`;
        statusBarItem.tooltip = "DevPilot LM Proxy is not running";
        statusBarItem.backgroundColor = new vscode.ThemeColor("statusBarItem.warningBackground");
    }
    statusBarItem.show();
}
// ─── Extension Activation ────────────────────────────────────────────────────
function activate(context) {
    outputChannel = vscode.window.createOutputChannel("DevPilot LM Proxy");
    log("DevPilot LM Proxy extension activating...");
    // Status bar
    statusBarItem = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Right, 100);
    statusBarItem.command = "devpilot-lm-proxy.status";
    context.subscriptions.push(statusBarItem);
    // Commands
    context.subscriptions.push(vscode.commands.registerCommand("devpilot-lm-proxy.start", startServer), vscode.commands.registerCommand("devpilot-lm-proxy.stop", stopServer), vscode.commands.registerCommand("devpilot-lm-proxy.status", async () => {
        if (server) {
            const { port } = getConfig();
            const modelInfo = await getModel(getConfig().vendor);
            const modelStr = modelInfo
                ? `${modelInfo.vendor}/${modelInfo.family} (max ${modelInfo.maxInputTokens} tokens)`
                : "No model available";
            vscode.window.showInformationMessage(`DevPilot LM Proxy: Running on port ${port} | Model: ${modelStr}`);
        }
        else {
            vscode.window.showInformationMessage("DevPilot LM Proxy: Not running.");
        }
    }));
    // Auto-start if configured
    if (getConfig().autoStart) {
        startServer();
    }
    else {
        updateStatusBar(false);
    }
}
function deactivate() {
    if (server) {
        server.close();
        server = null;
    }
    log("DevPilot LM Proxy deactivated.");
}
//# sourceMappingURL=extension.js.map