"""
Code Execution API Routes

FastAPI routes for the DevPilot Code Execution & Preview system.
Provides endpoints to execute code, get previews, and run generated
project code from the SDLC workflow.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional
from loguru import logger

from src.dev_pilot.execution.sandbox_runner import SandboxRunner
from src.dev_pilot.execution.preview_generator import PreviewGenerator


router = APIRouter(
    prefix="/api/v1/execute",
    tags=["Code Execution & Preview"],
)


# ==================== Request / Response Models ====================

class CodeFileInput(BaseModel):
    """A single code file to execute."""
    filename: str = Field(..., description="Filename including extension (e.g. main.py)")
    code: str = Field(..., description="Full source code content")
    language: Optional[str] = Field(None, description="Language override (auto-detected from extension if omitted)")


class ExecuteCodeRequest(BaseModel):
    """Request to execute one or more code files."""
    files: List[CodeFileInput] = Field(..., min_items=1, description="Code files to execute")
    language: Optional[str] = Field(None, description="Primary language (auto-detected if omitted)")
    entry_point: Optional[str] = Field(None, description="Entry-point filename (auto-resolved if omitted)")
    project_name: Optional[str] = Field("devpilot_project", description="Sandbox project name")


class ExecuteSnippetRequest(BaseModel):
    """Quick single-snippet execution."""
    code: str = Field(..., description="Code to execute")
    language: str = Field("python", description="Language for execution")
    filename: Optional[str] = Field(None, description="Filename override")


class PreviewPayload(BaseModel):
    """Structured preview output."""
    type: str = Field(..., description="text | url | html | image | json")
    content: str = Field(..., description="Actual output / preview link / rendered content")


class ExecutionResponse(BaseModel):
    """Full execution result conforming to the Execution Contract."""
    language: str
    execution_type: str
    files_generated: List[str]
    run_command: str
    preview: PreviewPayload
    execution_status: str
    logs: Dict[str, str]


class DetectLanguageRequest(BaseModel):
    code: str
    filename: Optional[str] = ""


class DetectLanguageResponse(BaseModel):
    language: str


# ==================== Endpoints ====================

@router.post("/run", response_model=ExecutionResponse)
async def execute_code(request: ExecuteCodeRequest):
    """
    Execute one or more code files in an isolated sandbox.

    Returns the structured preview payload with stdout, stderr,
    and a renderable preview.
    """
    try:
        runner = SandboxRunner(project_name=request.project_name or "devpilot_project")

        files = [
            {"filename": f.filename, "code": f.code, "language": f.language}
            for f in request.files
        ]

        result = await runner.execute(
            files=files,
            language=request.language or _detect_lang(request.files),
            entry_point=request.entry_point,
        )

        # Enrich preview
        result = PreviewGenerator.from_execution_result(result)

        return ExecutionResponse(**result)
    except Exception as e:
        logger.error(f"Code execution failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/snippet", response_model=ExecutionResponse)
async def execute_snippet(request: ExecuteSnippetRequest):
    """
    Quick execution of a single code snippet.
    Wraps the snippet in a single file and runs it.
    """
    try:
        ext_map = {
            "python": ".py",
            "javascript": ".js",
            "typescript": ".ts",
            "java": ".java",
            "go": ".go",
            "rust": ".rs",
            "c": ".c",
            "cpp": ".cpp",
            "shell": ".sh",
            "html": ".html",
        }
        ext = ext_map.get(request.language, ".py")
        filename = request.filename or f"main{ext}"

        runner = SandboxRunner(project_name="snippet")
        result = await runner.execute(
            files=[{"filename": filename, "code": request.code}],
            language=request.language,
        )

        result = PreviewGenerator.from_execution_result(result)
        return ExecutionResponse(**result)
    except Exception as e:
        logger.error(f"Snippet execution failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/detect-language", response_model=DetectLanguageResponse)
async def detect_language(request: DetectLanguageRequest):
    """Detect the programming language from code content or filename."""
    from src.dev_pilot.agents.specialized.code_execution_agent import CodeExecutionAgent

    # Use agent's detection (no LLM needed)
    agent = CodeExecutionAgent.__new__(CodeExecutionAgent)
    detected = agent._detect_language(code=request.code, filename=request.filename or "")
    return DetectLanguageResponse(language=detected["language"])


@router.post("/preview-from-workflow", response_model=ExecutionResponse)
async def execute_workflow_code(execution_id: str, file_index: Optional[int] = None):
    """
    Execute code that was generated during the SDLC workflow.
    Pulls files from the workflow execution context and runs them.
    """
    try:
        from src.dev_pilot.orchestration.jira_sdlc_orchestrator import jira_orchestrator

        execution = jira_orchestrator.get_execution(execution_id)
        if not execution:
            raise HTTPException(status_code=404, detail="Execution not found")

        # Pull generated code from context
        code_files = execution.context.get("generated_code", [])
        if not code_files:
            raise HTTPException(
                status_code=400,
                detail="No generated code found in this execution. Run the Development phase first.",
            )

        # Optionally execute a single file
        if file_index is not None:
            if file_index >= len(code_files):
                raise HTTPException(status_code=400, detail=f"File index {file_index} out of range")
            code_files = [code_files[file_index]]

        runner = SandboxRunner(project_name=execution.project_name)
        result = await runner.execute(
            files=code_files,
            language=code_files[0].get("language", "python"),
            entry_point=code_files[0].get("filename"),
        )

        result = PreviewGenerator.from_execution_result(result)

        # Store preview in execution context for LangGraph compatibility
        execution.context["execution_preview"] = result
        execution.context["next_node"] = "review_code_execution"

        return ExecutionResponse(**result)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Workflow code execution failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Helpers ====================

def _detect_lang(files: List[CodeFileInput]) -> str:
    """Quick language detection from the first file."""
    if not files:
        return "python"
    fname = files[0].filename
    ext_map = {
        ".py": "python", ".js": "javascript", ".ts": "typescript",
        ".java": "java", ".go": "go", ".rs": "rust", ".c": "c",
        ".cpp": "cpp", ".sh": "shell", ".html": "html",
    }
    for ext, lang in ext_map.items():
        if fname.endswith(ext):
            return lang
    return files[0].language or "python"
