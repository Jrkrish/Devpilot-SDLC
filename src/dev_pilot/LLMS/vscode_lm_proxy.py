"""
VS Code Language Model Proxy — LangChain-compatible Chat Model

Wraps the DevPilot LM Proxy VS Code extension (Express server on localhost)
as a LangChain BaseChatModel so it can be used in the existing fallback chain:

    llm = vscode_proxy.with_fallbacks([groq_primary, ...])
    # or
    llm = groq_primary.with_fallbacks([vscode_proxy, ...])

The extension exposes:
    POST /chat    — OpenAI-compatible chat completions
    POST /generate — simple prompt → completion
    GET  /health  — health check

Usage:
    from src.dev_pilot.LLMS.vscode_lm_proxy import VSCodeLMProxy

    proxy = VSCodeLMProxy(base_url="http://localhost:3456")
    response = proxy.invoke([SystemMessage(...), HumanMessage(...)])
"""

import os
import logging
from typing import Any, Dict, Iterator, List, Optional

import httpx
from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
)
from langchain_core.outputs import ChatGeneration, ChatResult

logger = logging.getLogger(__name__)


class VSCodeLMProxy(BaseChatModel):
    """
    LangChain chat model that proxies requests to the DevPilot LM Proxy
    VS Code extension running on localhost.
    """

    base_url: str = "http://localhost:3456"
    timeout: float = 120.0
    vendor: Optional[str] = None
    model_id: Optional[str] = None  # Specific VS Code LM model ID (e.g. "gemini-3.1-pro-preview")
    model_name: str = "vscode-lm-proxy"

    class Config:
        arbitrary_types_allowed = True

    @property
    def _llm_type(self) -> str:
        return "vscode-lm-proxy"

    @property
    def _identifying_params(self) -> Dict[str, Any]:
        return {
            "base_url": self.base_url,
            "vendor": self.vendor,
            "model_id": self.model_id,
            "model_name": self.model_name,
        }

    def _check_health(self) -> bool:
        """Check if the VS Code LM Proxy extension is running."""
        try:
            resp = httpx.get(f"{self.base_url}/health", timeout=5.0)
            return resp.status_code == 200
        except Exception:
            return False

    def _convert_messages(
        self, messages: List[BaseMessage]
    ) -> List[Dict[str, str]]:
        """Convert LangChain messages to OpenAI-format dicts."""
        result = []
        for msg in messages:
            if isinstance(msg, SystemMessage):
                result.append({"role": "system", "content": msg.content})
            elif isinstance(msg, HumanMessage):
                result.append({"role": "user", "content": msg.content})
            elif isinstance(msg, AIMessage):
                result.append({"role": "assistant", "content": msg.content})
            else:
                # ToolMessage, FunctionMessage, etc. → treat as user
                result.append({"role": "user", "content": str(msg.content)})
        return result

    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        """
        Send messages to the VS Code LM Proxy and return the result.
        Uses the /chat endpoint with OpenAI-compatible format.
        """
        converted = self._convert_messages(messages)

        payload: Dict[str, Any] = {"messages": converted}
        if self.vendor:
            payload["vendor"] = self.vendor
        if self.model_id:
            payload["model"] = self.model_id

        try:
            resp = httpx.post(
                f"{self.base_url}/chat",
                json=payload,
                timeout=self.timeout,
            )
            resp.raise_for_status()
            data = resp.json()

            # Parse OpenAI-compatible response
            content = ""
            model_id = self.model_name
            if "choices" in data and len(data["choices"]) > 0:
                content = data["choices"][0]["message"]["content"]
            elif "output" in data:
                content = data["output"]
            if "model" in data:
                model_id = data["model"]

            message = AIMessage(content=content)
            generation = ChatGeneration(message=message)

            return ChatResult(
                generations=[generation],
                llm_output={"model": model_id},
            )

        except httpx.ConnectError:
            raise ConnectionError(
                f"Cannot connect to VS Code LM Proxy at {self.base_url}. "
                "Make sure the DevPilot LM Proxy extension is running in VS Code."
            )
        except httpx.HTTPStatusError as e:
            error_detail = ""
            try:
                error_detail = e.response.json().get("error", str(e))
            except Exception:
                error_detail = str(e)
            raise RuntimeError(
                f"VS Code LM Proxy error ({e.response.status_code}): {error_detail}"
            )
        except Exception as e:
            raise RuntimeError(f"VS Code LM Proxy request failed: {e}")


def get_vscode_lm_proxy(
    base_url: Optional[str] = None,
    vendor: Optional[str] = None,
    model_id: Optional[str] = None,
    timeout: float = 120.0,
) -> Optional[VSCodeLMProxy]:
    """
    Factory function to create a VSCodeLMProxy instance.

    Reads config from environment variables:
        VSCODE_LM_PROXY_URL  — e.g., http://localhost:3456
        VSCODE_LM_VENDOR     — e.g., copilot (optional)

    Returns None if the proxy URL is not configured or the server is not reachable.
    """
    url = base_url or os.environ.get("VSCODE_LM_PROXY_URL", "")
    if not url:
        return None

    vnd = vendor or os.environ.get("VSCODE_LM_VENDOR", "copilot")

    proxy = VSCodeLMProxy(base_url=url, vendor=vnd, model_id=model_id, timeout=timeout)

    # Check if the proxy is actually running
    if proxy._check_health():
        model_info = f" (model: {model_id})" if model_id else ""
        logger.info(f"VS Code LM Proxy is available at {url}{model_info}")
        return proxy
    else:
        logger.warning(
            f"VS Code LM Proxy at {url} is not reachable — "
            "make sure the extension is running in VS Code"
        )
        return None
