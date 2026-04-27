"""
Code Execution Agent Module

Handles code execution, preview generation, and output capture.
Implements the DevPilot Code Execution & Preview Contract.
"""

from typing import Any, Dict, List, Optional
import uuid
from loguru import logger

from src.dev_pilot.agents.base_agent import (
    BaseAgent,
    AgentConfig,
    AgentCapability,
)
from src.dev_pilot.agents.agent_message import AgentTask
from src.dev_pilot.agents.agent_registry import register_agent_type


SUPPORTED_LANGUAGES = {
    "python", "javascript", "typescript", "html", "css",
    "java", "c", "cpp", "go", "rust", "shell", "sql",
    "react", "nextjs", "json",
}


@register_agent_type("code_execution")
class CodeExecutionAgent(BaseAgent):
    """
    Code Execution Agent responsible for running generated code,
    capturing output, and producing structured preview payloads.

    Capabilities:
    - Detect target language from code or requirements
    - Execute code in an isolated subprocess sandbox
    - Capture stdout / stderr / exit status
    - Start web servers and expose preview URLs
    - Return machine-consumable preview payloads
    """

    def __init__(
        self,
        llm: Any,
        message_bus: Optional[Any] = None,
        context_manager: Optional[Any] = None,
    ):
        config = AgentConfig(
            agent_id=f"code-execution-{uuid.uuid4().hex[:8]}",
            agent_type="code_execution",
            name="Code Execution Agent",
            description="Executes generated code and produces structured previews",
            capabilities=[
                AgentCapability(
                    name="execute_code",
                    description="Execute code files and capture output",
                ),
                AgentCapability(
                    name="detect_language",
                    description="Detect programming language from code content",
                ),
                AgentCapability(
                    name="generate_preview",
                    description="Produce a structured preview payload (text, url, html, image, json)",
                ),
            ],
        )

        super().__init__(
            config=config,
            llm=llm,
            message_bus=message_bus,
            context_manager=context_manager,
        )
        logger.info("CodeExecutionAgent initialized")

    # ------------------------------------------------------------------
    # System prompt
    # ------------------------------------------------------------------
    def get_system_prompt(self) -> str:
        return (
            "You are a Code Execution Agent. Your sole purpose is to run code, "
            "capture its real output, and return a structured preview payload. "
            "You NEVER fake output or simulate execution."
        )

    # ------------------------------------------------------------------
    # Task dispatcher
    # ------------------------------------------------------------------
    async def process_task(self, task: AgentTask) -> Dict[str, Any]:
        task_type = task.task_type
        inp = task.input_data

        logger.info(f"CodeExecutionAgent processing task: {task_type}")

        if task_type == "execute_code":
            return await self._execute_code(
                files=inp.get("files", []),
                language=inp.get("language"),
                entry_point=inp.get("entry_point"),
                project_name=inp.get("project_name", "devpilot_project"),
            )
        elif task_type == "detect_language":
            return self._detect_language(
                code=inp.get("code", ""),
                filename=inp.get("filename", ""),
            )
        elif task_type == "generate_preview":
            return await self._execute_code(
                files=inp.get("files", []),
                language=inp.get("language"),
                entry_point=inp.get("entry_point"),
                project_name=inp.get("project_name", "devpilot_project"),
            )
        else:
            raise ValueError(f"Unknown task type: {task_type}")

    # ------------------------------------------------------------------
    # Language detection
    # ------------------------------------------------------------------
    def _detect_language(self, code: str, filename: str = "") -> Dict[str, Any]:
        """Detect language from filename extension or code content."""
        ext_map = {
            ".py": "python",
            ".js": "javascript",
            ".ts": "typescript",
            ".tsx": "typescript",
            ".jsx": "javascript",
            ".java": "java",
            ".c": "c",
            ".cpp": "cpp",
            ".go": "go",
            ".rs": "rust",
            ".sh": "shell",
            ".sql": "sql",
            ".html": "html",
            ".css": "css",
            ".json": "json",
        }

        if filename:
            for ext, lang in ext_map.items():
                if filename.endswith(ext):
                    return {"language": lang}

        # Heuristic content detection
        indicators = {
            "python": ["import ", "def ", "class ", "print("],
            "javascript": ["const ", "let ", "var ", "function ", "console.log"],
            "typescript": ["interface ", ": string", ": number", "const "],
            "java": ["public class ", "public static void main"],
            "html": ["<!DOCTYPE", "<html", "<head", "<body"],
            "go": ["package main", "func main"],
            "rust": ["fn main", "let mut"],
            "shell": ["#!/bin/bash", "#!/bin/sh", "echo "],
            "sql": ["SELECT ", "INSERT ", "CREATE TABLE"],
        }

        code_upper = code[:2000]
        for lang, patterns in indicators.items():
            if any(p in code_upper for p in patterns):
                return {"language": lang}

        return {"language": "text"}

    # ------------------------------------------------------------------
    # Core execution
    # ------------------------------------------------------------------
    async def _execute_code(
        self,
        files: List[Dict[str, Any]],
        language: Optional[str] = None,
        entry_point: Optional[str] = None,
        project_name: str = "devpilot_project",
    ) -> Dict[str, Any]:
        """
        Execute code files using the sandbox runner and return
        the structured preview payload defined by the Execution Contract.
        """
        from src.dev_pilot.execution.sandbox_runner import SandboxRunner

        runner = SandboxRunner(project_name=project_name)

        # Auto-detect language if not provided
        if not language and files:
            detected = self._detect_language(
                code=files[0].get("code", ""),
                filename=files[0].get("filename", ""),
            )
            language = detected["language"]

        result = await runner.execute(
            files=files,
            language=language or "python",
            entry_point=entry_point,
        )

        return result
