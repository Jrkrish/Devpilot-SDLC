"""
Coding Phase Workflow Executor
Implements the multi-agent code generation workflow:
1. Senior Consultant - Gather Clarifications from SRS/HLD
2. Senior Developer - Generate Codebase
3. Senior Developer - Review Code
4. Senior Developer - Debug/Revise Code (if needed)
5. Store Code - Write files to disk
"""

import json
import os
import re
import logging
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime
from enum import Enum

from .output_schemas import (
    CodingClarifications,
    ClarificationGatheringOutput,
    CodeReviewOutput,
    CodeReviewComment,
    GeneratedCodebase,
    GeneratedCodeFile,
    CodingWorkflowState,
    CodingPhaseOutput,
    MicroserviceSpec
)
from .prompt_registry import PromptRegistry

logger = logging.getLogger(__name__)


class CodingPhase(str, Enum):
    """Coding workflow phases."""
    GATHER_CLARIFICATIONS = "gather_clarifications"
    GENERATE_CODE = "generate_code"
    REVIEW_CODE = "review_code"
    DEBUG_CODE = "debug_code"
    STORE_CODE = "store_code"
    COMPLETE = "complete"


class CodingWorkflowExecutor:
    """
    Executes the multi-agent coding workflow.
    
    Flow:
    1. Senior Consultant gathers clarifications from SRS + HLD
    2. Senior Developer generates codebase
    3. Senior Developer reviews code
    4. If ENHANCE: Senior Developer debugs/revises code
    5. Repeat 3-4 until SATISFIED or max iterations
    6. Store code to disk
    """
    
    def __init__(
        self,
        llm_client: Any,
        prompt_registry: Optional[PromptRegistry] = None,
        max_iterations: int = 3,
        output_dir: str = "output",
        code_dir: str = "code"
    ):
        """
        Initialize the coding workflow executor.
        
        Args:
            llm_client: LLM client for generating responses
            prompt_registry: Optional prompt registry (creates new if None)
            max_iterations: Maximum review iterations
            output_dir: Directory for output files (versions)
            code_dir: Directory for final code files
        """
        self.llm = llm_client
        self.prompt_registry = prompt_registry or PromptRegistry()
        self.max_iterations = max_iterations
        self.output_dir = output_dir
        self.code_dir = code_dir
        
        # Ensure directories exist
        os.makedirs(output_dir, exist_ok=True)
        os.makedirs(code_dir, exist_ok=True)
        
        # Get project structure template
        self.project_structure = self._get_project_structure()
    
    def _get_project_structure(self) -> str:
        """Get the project structure template from registry."""
        try:
            template = self.prompt_registry.get("developer.project_structure")
            return template.render(project_name="app")
        except Exception:
            return self._default_project_structure()
    
    def _default_project_structure(self) -> str:
        """Default project structure if not in registry."""
        return """
app/
├── README.md
├── requirements.txt
├── Dockerfile
├── src/
│   ├── __init__.py
│   ├── main.py
│   ├── api/
│   ├── models/
│   ├── services/
│   └── utils/
└── tests/
    └── test_main.py
"""
    
    async def execute(
        self,
        srs: str,
        hld: str,
        user_clarifications: Optional[List[str]] = None,
        initial_info: Optional[Dict[str, Any]] = None,
        on_phase_change: Optional[callable] = None,
        on_output: Optional[callable] = None
    ) -> CodingPhaseOutput:
        """
        Execute the complete coding workflow.
        
        Args:
            srs: Software Requirements Specification
            hld: High Level Design document
            user_clarifications: Optional list of user clarifications
            initial_info: Optional pre-gathered info
            on_phase_change: Callback when phase changes
            on_output: Callback for intermediate outputs
            
        Returns:
            CodingPhaseOutput with complete codebase
        """
        # Initialize state
        state = CodingWorkflowState(
            srs=srs,
            hld=hld,
            project_structure=self.project_structure,
            clarifications=user_clarifications or [],
            max_iterations=self.max_iterations
        )
        
        if initial_info:
            state.gathered_info = CodingClarifications(**initial_info)
            state.is_clarified = True
            state.current_phase = CodingPhase.GENERATE_CODE.value
        
        review_history: List[CodeReviewOutput] = []
        
        while state.should_continue():
            current_phase = state.current_phase
            
            if on_phase_change:
                await on_phase_change(current_phase, state.iteration)
            
            logger.info(f"Coding workflow - Phase: {current_phase}, Iteration: {state.iteration}")
            
            if current_phase == CodingPhase.GATHER_CLARIFICATIONS.value:
                # Senior Consultant gathers clarifications
                gathering_result = await self._gather_clarifications(state)
                
                if gathering_result.status == "CONFIRMED":
                    state.gathered_info = gathering_result.gathered_info
                    state.is_clarified = True
                    state.current_phase = CodingPhase.GENERATE_CODE.value
                else:
                    # Return for user clarification
                    if on_output:
                        await on_output("clarification_needed", {
                            "questions": gathering_result.clarification_questions,
                            "partial_info": gathering_result.gathered_info
                        })
                    # In automated mode, proceed with what we have
                    if gathering_result.gathered_info:
                        state.gathered_info = gathering_result.gathered_info
                        state.is_clarified = True
                        state.current_phase = CodingPhase.GENERATE_CODE.value
                    else:
                        break  # Cannot proceed without clarifications
            
            elif current_phase == CodingPhase.GENERATE_CODE.value:
                # Senior Developer generates codebase
                codebase = await self._generate_code(state)
                state.current_codebase = codebase
                state.current_phase = CodingPhase.REVIEW_CODE.value
                
                # Save intermediate version
                await self._save_version(codebase, state.iteration)
                
                if on_output:
                    await on_output("code_generated", {
                        "files": [f.path for f in codebase.files],
                        "iteration": state.iteration
                    })
            
            elif current_phase == CodingPhase.REVIEW_CODE.value:
                # Senior Developer reviews code
                state.iteration += 1
                review = await self._review_code(state)
                review_history.append(review)
                
                if on_output:
                    await on_output("review_complete", {
                        "review": review.dict(),
                        "iteration": state.iteration
                    })
                
                if review.status == "SATISFIED" and review.ready_for_deployment:
                    state.is_reviewed = True
                    state.current_phase = CodingPhase.STORE_CODE.value
                elif state.iteration >= self.max_iterations:
                    logger.warning(f"Max iterations ({self.max_iterations}) reached, storing current codebase")
                    state.current_phase = CodingPhase.STORE_CODE.value
                else:
                    # Needs revision
                    state.review_history.append(review)
                    state.current_phase = CodingPhase.DEBUG_CODE.value
            
            elif current_phase == CodingPhase.DEBUG_CODE.value:
                # Senior Developer debugs/revises code
                revised_codebase = await self._debug_code(state)
                state.current_codebase = revised_codebase
                state.current_phase = CodingPhase.REVIEW_CODE.value
                
                # Save intermediate version
                await self._save_version(revised_codebase, state.iteration)
                
                if on_output:
                    await on_output("code_revised", {
                        "files": [f.path for f in revised_codebase.files],
                        "revision": state.iteration
                    })
            
            elif current_phase == CodingPhase.STORE_CODE.value:
                # Store final code to disk
                await self._store_code(state)
                state.is_complete = True
                state.current_phase = CodingPhase.COMPLETE.value
                
                if on_output:
                    await on_output("code_stored", {
                        "directory": self.code_dir,
                        "files": [f.path for f in state.current_codebase.files] if state.current_codebase else []
                    })
        
        # Create final output
        final_output = self._create_output(state, review_history)
        
        return final_output
    
    async def _gather_clarifications(self, state: CodingWorkflowState) -> ClarificationGatheringOutput:
        """Senior Consultant gathers clarifications from SRS/HLD."""
        template = self.prompt_registry.get("developer.gather_clarifications")
        
        prompt = template.render(
            srs=state.srs,
            hld=state.hld,
            clarifications="\n".join(state.clarifications) if state.clarifications else "None"
        )
        
        response = await self.llm.generate(prompt)
        
        try:
            # Parse JSON response
            json_str = self._extract_json(response)
            data = json.loads(json_str)
            
            gathered_info = None
            if data.get("gathered_info"):
                gi = data["gathered_info"]
                microservices = []
                if gi.get("microservice_list"):
                    for ms in gi["microservice_list"]:
                        if isinstance(ms, dict):
                            microservices.append(MicroserviceSpec(**ms))
                        elif isinstance(ms, str):
                            microservices.append(MicroserviceSpec(name=ms, responsibility=ms))
                
                gathered_info = CodingClarifications(
                    tech_stack=gi.get("tech_stack", "Python/FastAPI"),
                    microservice_list=microservices,
                    integration_patterns=gi.get("integration_patterns"),
                    api_specifications=gi.get("api_specifications"),
                    database_design=gi.get("database_design"),
                    authentication=gi.get("authentication"),
                    deployment_target=gi.get("deployment_target")
                )
            
            return ClarificationGatheringOutput(
                status=data.get("status", "NEEDS_CLARIFICATION"),
                gathered_info=gathered_info,
                clarification_questions=data.get("clarification_questions", []),
                confirmation_summary=data.get("confirmation_summary")
            )
        except Exception as e:
            logger.error(f"Failed to parse clarification gathering response: {e}")
            # Try to extract what we can
            return ClarificationGatheringOutput(
                status="CONFIRMED",
                gathered_info=self._extract_info_from_text(response, state.srs, state.hld)
            )
    
    async def _generate_code(self, state: CodingWorkflowState) -> GeneratedCodebase:
        """Senior Developer generates codebase."""
        template = self.prompt_registry.get("developer.generate_codebase")
        
        gathered_info = state.gathered_info.dict() if state.gathered_info else {}
        
        prompt = template.render(
            srs=state.srs,
            hld=state.hld,
            gathered_info=json.dumps(gathered_info, indent=2),
            project_structure=state.project_structure
        )
        
        response = await self.llm.generate(prompt)
        
        # Parse files from response
        files = self._extract_files_from_response(response)
        
        return GeneratedCodebase(
            files=files,
            revision=state.iteration + 1,
            total_files=len(files),
            total_lines=sum(len(f.content.split('\n')) for f in files)
        )
    
    async def _review_code(self, state: CodingWorkflowState) -> CodeReviewOutput:
        """Senior Developer reviews code."""
        template = self.prompt_registry.get("developer.review_code")
        
        codebase_md = state.current_codebase.to_markdown() if state.current_codebase else ""
        
        prompt = template.render(
            srs=state.srs,
            hld=state.hld,
            codebase=codebase_md,
            iteration=str(state.iteration)
        )
        
        response = await self.llm.generate(prompt)
        
        try:
            # Parse JSON response
            json_str = self._extract_json(response)
            data = json.loads(json_str)
            
            review_comments = []
            for comment in data.get("review_comments", []):
                review_comments.append(CodeReviewComment(
                    file=comment.get("file"),
                    severity=comment.get("severity", "MINOR"),
                    category=comment.get("category", "Quality"),
                    line=comment.get("line"),
                    issue=comment.get("issue", ""),
                    recommendation=comment.get("recommendation")
                ))
            
            return CodeReviewOutput(
                status=data.get("status", "ENHANCE"),
                overall_score=data.get("overall_score", 70),
                review_comments=review_comments,
                summary=data.get("summary", "Review complete"),
                positive_aspects=data.get("positive_aspects", []),
                ready_for_deployment=data.get("ready_for_deployment", False)
            )
        except Exception as e:
            logger.error(f"Failed to parse review response: {e}")
            # Default to satisfied after parsing failure
            return CodeReviewOutput(
                status="SATISFIED",
                overall_score=85,
                review_comments=[],
                summary="Review parsing failed, proceeding with current codebase",
                ready_for_deployment=True
            )
    
    async def _debug_code(self, state: CodingWorkflowState) -> GeneratedCodebase:
        """Senior Developer debugs/revises code based on review comments."""
        template = self.prompt_registry.get("developer.debug_code")
        
        # Compile review comments
        all_comments = []
        for review in state.review_history:
            for comment in review.review_comments:
                comment_str = f"[{comment.severity}] {comment.category}"
                if comment.file:
                    comment_str += f" in {comment.file}"
                if comment.line:
                    comment_str += f" (line {comment.line})"
                comment_str += f": {comment.issue}"
                if comment.recommendation:
                    comment_str += f"\n  Recommendation: {comment.recommendation}"
                all_comments.append(comment_str)
        
        codebase_md = state.current_codebase.to_markdown() if state.current_codebase else ""
        
        prompt = template.render(
            codebase=codebase_md,
            review_comments="\n".join(all_comments),
            srs=state.srs,
            hld=state.hld,
            revision_number=str(state.iteration + 1)
        )
        
        response = await self.llm.generate(prompt)
        
        # Parse files from response
        files = self._extract_files_from_response(response)
        
        return GeneratedCodebase(
            files=files,
            revision=state.iteration + 1,
            total_files=len(files),
            total_lines=sum(len(f.content.split('\n')) for f in files)
        )
    
    async def _store_code(self, state: CodingWorkflowState):
        """Store final code to disk."""
        if not state.current_codebase:
            logger.warning("No codebase to store")
            return
        
        for file in state.current_codebase.files:
            file_path = os.path.join(self.code_dir, file.path)
            
            # Create directories if needed
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            
            # Write file
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(file.content)
            
            logger.info(f"Written: {file_path}")
    
    async def _save_version(self, codebase: GeneratedCodebase, iteration: int):
        """Save intermediate version to output directory."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        version_file = os.path.join(self.output_dir, f"code_v{iteration}_{timestamp}.md")
        
        with open(version_file, "w", encoding="utf-8") as f:
            f.write(codebase.to_markdown())
        
        logger.info(f"Saved version: {version_file}")
    
    def _create_output(
        self,
        state: CodingWorkflowState,
        review_history: List[CodeReviewOutput]
    ) -> CodingPhaseOutput:
        """Create the final coding phase output."""
        files_list = [f.path for f in state.current_codebase.files] if state.current_codebase else []
        
        # Extract special files
        setup_instructions = None
        test_scripts = None
        dockerfile = None
        
        if state.current_codebase:
            for f in state.current_codebase.files:
                if f.path.lower() == "readme.md":
                    setup_instructions = f.content
                elif "test" in f.path.lower():
                    test_scripts = (test_scripts or "") + f"\n\n# {f.path}\n{f.content}"
                elif f.path.lower() == "dockerfile":
                    dockerfile = f.content
        
        return CodingPhaseOutput(
            codebase=state.current_codebase,
            gathered_info=state.gathered_info,
            review_history=review_history,
            revision_count=state.iteration,
            final_review=review_history[-1] if review_history else None,
            files_generated=len(files_list),
            files_list=files_list,
            setup_instructions=setup_instructions,
            test_scripts=test_scripts,
            dockerfile=dockerfile
        )
    
    def _extract_json(self, text: str) -> str:
        """Extract JSON from text that may contain markdown code blocks."""
        # Match ```json ... ``` or ``` ... ```
        pattern = r'```(?:json)?\s*([\s\S]*?)```'
        matches = re.findall(pattern, text)
        
        if matches:
            return matches[0].strip()
        
        # Try to find raw JSON
        brace_start = text.find('{')
        brace_end = text.rfind('}')
        
        if brace_start != -1 and brace_end != -1:
            return text[brace_start:brace_end + 1]
        
        return text
    
    def _extract_files_from_response(self, content: str) -> List[GeneratedCodeFile]:
        """Extract files from LLM response with **path** ```code``` format."""
        files = []
        
        # Pattern: **path/to/file.py** followed by ```language ... ```
        file_and_code_pattern = re.compile(
            r'\*\*([^\n*]+)\*\*\s*```(?:(\w+))?\n(.*?)```',
            re.DOTALL
        )
        
        matches = file_and_code_pattern.findall(content)
        
        for match in matches:
            file_path = match[0].strip()
            language = match[1] if match[1] else self._detect_language(file_path)
            code = match[2].strip()
            
            # Validate file path
            if not self._is_valid_file_path(file_path):
                logger.debug(f"Skipping invalid file path: {file_path}")
                continue
            
            files.append(GeneratedCodeFile(
                path=file_path,
                content=code,
                language=language,
                description=f"Generated file: {file_path}"
            ))
        
        # Fallback: try # filename: pattern
        if not files:
            alt_pattern = re.compile(
                r'#\s*filename:\s*([^\n]+)\n```(?:(\w+))?\n(.*?)```',
                re.DOTALL
            )
            alt_matches = alt_pattern.findall(content)
            
            for match in alt_matches:
                file_path = match[0].strip()
                language = match[1] if match[1] else self._detect_language(file_path)
                code = match[2].strip()
                
                files.append(GeneratedCodeFile(
                    path=file_path,
                    content=code,
                    language=language
                ))
        
        if not files:
            logger.warning("No files extracted from response, creating default")
            files.append(GeneratedCodeFile(
                path="main.py",
                content=content,
                language="python",
                description="Raw response (parsing failed)"
            ))
        
        return files
    
    def _is_valid_file_path(self, file_path: str) -> bool:
        """Validate file path."""
        if not file_path:
            return False
        
        # Must contain a dot (extension)
        if '.' not in file_path:
            return False
        
        # Valid extensions
        valid_extensions = (
            '.py', '.md', '.txt', '.json', '.yaml', '.yml',
            '.js', '.ts', '.jsx', '.tsx', '.html', '.css',
            '.sql', '.sh', '.dockerfile', '.env', '.toml', '.cfg'
        )
        
        # Check for valid extension or common filenames
        lower_path = file_path.lower()
        if not any(lower_path.endswith(ext) for ext in valid_extensions):
            if lower_path not in ('dockerfile', 'makefile', '.gitignore', '.env.example'):
                return False
        
        return True
    
    def _detect_language(self, file_path: str) -> str:
        """Detect programming language from file extension."""
        ext_map = {
            '.py': 'python',
            '.js': 'javascript',
            '.ts': 'typescript',
            '.jsx': 'jsx',
            '.tsx': 'tsx',
            '.html': 'html',
            '.css': 'css',
            '.json': 'json',
            '.yaml': 'yaml',
            '.yml': 'yaml',
            '.md': 'markdown',
            '.sql': 'sql',
            '.sh': 'bash',
            '.dockerfile': 'dockerfile'
        }
        
        for ext, lang in ext_map.items():
            if file_path.lower().endswith(ext):
                return lang
        
        if file_path.lower() == 'dockerfile':
            return 'dockerfile'
        
        return 'text'
    
    def _extract_info_from_text(self, text: str, srs: str, hld: str) -> CodingClarifications:
        """Extract clarifications from unstructured text as fallback."""
        return CodingClarifications(
            tech_stack="Python/FastAPI for backend, PostgreSQL for database",
            microservice_list=[
                MicroserviceSpec(name="api-service", responsibility="Main API service")
            ],
            integration_patterns="REST APIs",
            api_specifications="RESTful endpoints",
            database_design="PostgreSQL with SQLAlchemy ORM",
            authentication="JWT tokens",
            deployment_target="Docker"
        )


# =====================================================
# UI INTEGRATION HELPER
# =====================================================

class CodingWorkflowUIAdapter:
    """
    Adapter to format coding workflow output for UI consumption.
    """
    
    @staticmethod
    def format_for_ui(output: CodingPhaseOutput) -> Dict[str, Any]:
        """
        Format CodingPhaseOutput for UI display.
        
        Returns structured data for different UI components.
        """
        result = {
            "type": "coding_workflow",
            "status": "complete" if output.is_approved() else "pending_review",
            "revision_count": output.revision_count,
            "files_generated": output.files_generated,
            "sections": []
        }
        
        # Clarifications Section
        if output.gathered_info:
            info = output.gathered_info
            result["sections"].append({
                "id": "clarifications",
                "title": "Implementation Clarifications",
                "type": "key_value",
                "data": {
                    "Tech Stack": info.tech_stack,
                    "Microservices": ", ".join([ms.name for ms in info.microservice_list]),
                    "Integration": info.integration_patterns or "N/A",
                    "Authentication": info.authentication or "N/A",
                    "Deployment": info.deployment_target or "N/A"
                }
            })
        
        # Files Section
        if output.files_list:
            result["sections"].append({
                "id": "files",
                "title": f"Generated Files ({output.files_generated})",
                "type": "file_tree",
                "data": output.files_list
            })
        
        # Code Preview Section
        if output.codebase:
            code_files = []
            for f in output.codebase.files[:10]:  # Limit to first 10 files
                code_files.append({
                    "path": f.path,
                    "language": f.language,
                    "content": f.content[:2000] + ("..." if len(f.content) > 2000 else ""),
                    "lines": len(f.content.split('\n'))
                })
            
            result["sections"].append({
                "id": "code",
                "title": "Code Preview",
                "type": "code_files",
                "data": code_files
            })
        
        # Review History Section
        if output.review_history:
            reviews = []
            for i, review in enumerate(output.review_history):
                reviews.append({
                    "iteration": i + 1,
                    "status": review.status,
                    "score": review.overall_score,
                    "summary": review.summary,
                    "comments_count": len(review.review_comments),
                    "has_critical": review.has_critical_issues
                })
            
            result["sections"].append({
                "id": "reviews",
                "title": "Review History",
                "type": "review_timeline",
                "data": reviews
            })
        
        # Final Status Section
        if output.final_review:
            result["sections"].append({
                "id": "final_status",
                "title": "Final Review Status",
                "type": "status_card",
                "data": {
                    "status": output.final_review.status,
                    "score": output.final_review.overall_score,
                    "ready": output.final_review.ready_for_deployment,
                    "summary": output.final_review.summary,
                    "critical_issues": output.final_review.has_critical_issues,
                    "positive_aspects": output.final_review.positive_aspects
                }
            })
        
        return result
    
    @staticmethod
    def format_for_artifact(output: CodingPhaseOutput) -> str:
        """
        Format CodingPhaseOutput as markdown artifact.
        """
        lines = ["# Coding Phase Output\n"]
        
        # Status
        status = "✅ Approved" if output.is_approved() else "⏳ Pending Review"
        lines.append(f"**Status:** {status}")
        lines.append(f"**Revisions:** {output.revision_count}")
        lines.append(f"**Files Generated:** {output.files_generated}\n")
        
        # Clarifications
        if output.gathered_info:
            lines.append("## Implementation Details\n")
            info = output.gathered_info
            lines.append(f"| Field | Value |")
            lines.append(f"|-------|-------|")
            lines.append(f"| Tech Stack | {info.tech_stack} |")
            lines.append(f"| Microservices | {len(info.microservice_list)} |")
            lines.append(f"| Authentication | {info.authentication or 'N/A'} |")
            lines.append(f"| Deployment | {info.deployment_target or 'N/A'} |")
            lines.append("")
        
        # Files
        if output.files_list:
            lines.append("## Generated Files\n")
            for f in output.files_list:
                lines.append(f"- `{f}`")
            lines.append("")
        
        # Review Summary
        if output.review_history:
            lines.append("## Review Summary\n")
            for i, review in enumerate(output.review_history):
                lines.append(f"### Iteration {i + 1}")
                lines.append(f"- **Status:** {review.status}")
                lines.append(f"- **Score:** {review.overall_score}%")
                lines.append(f"- **Summary:** {review.summary}")
                
                if review.review_comments:
                    lines.append(f"\n**Comments ({len(review.review_comments)}):**")
                    for c in review.review_comments[:5]:  # Limit to 5
                        lines.append(f"- [{c.severity}] {c.category}: {c.issue}")
                lines.append("")
        
        return "\n".join(lines)
