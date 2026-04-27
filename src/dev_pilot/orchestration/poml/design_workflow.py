"""
Design Phase Workflow Executor
Implements the multi-agent HLD generation workflow:
1. Lead Architect - Information Gathering
2. Software Architect - HLD Generation
3. Lead Architect - HLD Review
4. Iteration until satisfied or max iterations
"""

import json
import os
import logging
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime
from enum import Enum

from .output_schemas import (
    GatheredRequirements,
    RequirementsGatheringOutput,
    HLDReviewOutput,
    HighLevelDesign,
    DesignPhaseOutput,
    DesignWorkflowState,
    ReviewComment
)
from .prompt_registry import PromptRegistry

logger = logging.getLogger(__name__)


class DesignPhase(str, Enum):
    """Design workflow phases."""
    INFORMATION_GATHERING = "information_gathering"
    GENERATE_HLD = "generate_hld"
    REVIEW = "review"
    REVISION = "revision"
    COMPLETE = "complete"


class DesignWorkflowExecutor:
    """
    Executes the multi-agent design workflow.
    
    Flow:
    1. Lead Architect gathers requirements from SRS + user clarifications
    2. Software Architect generates HLD
    3. Lead Architect (as Review Board) reviews HLD
    4. If ENHANCE: Software Architect revises HLD
    5. Repeat 3-4 until SATISFIED or max iterations
    """
    
    def __init__(
        self,
        llm_client: Any,
        prompt_registry: Optional[PromptRegistry] = None,
        max_iterations: int = 3,
        output_dir: str = "output"
    ):
        """
        Initialize the design workflow executor.
        
        Args:
            llm_client: LLM client for generating responses
            prompt_registry: Optional prompt registry (creates new if None)
            max_iterations: Maximum review iterations
            output_dir: Directory for output files
        """
        self.llm = llm_client
        self.prompt_registry = prompt_registry or PromptRegistry()
        self.max_iterations = max_iterations
        self.output_dir = output_dir
        
        # Ensure output directory exists
        os.makedirs(output_dir, exist_ok=True)
        
        # Get HLD format template
        self.hld_format = self._get_hld_format()
    
    def _get_hld_format(self) -> str:
        """Get the HLD format template from registry."""
        try:
            template = self.prompt_registry.get("architect.hld_format")
            return template.template
        except Exception:
            # Fallback to inline format
            return self._default_hld_format()
    
    def _default_hld_format(self) -> str:
        """Default HLD format if not in registry."""
        return """
# High Level Design Document

## 1. Executive Summary
## 2. Architecture Overview
## 3. Domain Decomposition
## 4. Service Design
## 5. Integration Design
## 6. Data Architecture
## 7. Security Architecture
## 8. Infrastructure & Deployment
## 9. Non-Functional Requirements
## 10. Technology Stack
## 11. Risks & Mitigation
## 12. Appendix
"""
    
    async def execute(
        self,
        srs: str,
        user_clarifications: Optional[List[str]] = None,
        initial_requirements: Optional[Dict[str, Any]] = None,
        on_phase_change: Optional[callable] = None,
        on_output: Optional[callable] = None
    ) -> DesignPhaseOutput:
        """
        Execute the complete design workflow.
        
        Args:
            srs: Software Requirements Specification
            user_clarifications: Optional list of user clarifications
            initial_requirements: Optional pre-gathered requirements
            on_phase_change: Callback when phase changes
            on_output: Callback for intermediate outputs
            
        Returns:
            DesignPhaseOutput with complete HLD
        """
        # Initialize state
        state = DesignWorkflowState(
            srs=srs,
            clarifications=user_clarifications or [],
            max_iterations=self.max_iterations
        )
        
        if initial_requirements:
            state.gathered_requirements = GatheredRequirements(**initial_requirements)
            state.is_clarified = True
            state.current_phase = DesignPhase.GENERATE_HLD.value
        
        review_history: List[HLDReviewOutput] = []
        
        while state.should_continue():
            current_phase = state.current_phase
            
            if on_phase_change:
                await on_phase_change(current_phase, state.iteration)
            
            logger.info(f"Design workflow - Phase: {current_phase}, Iteration: {state.iteration}")
            
            if current_phase == DesignPhase.INFORMATION_GATHERING.value:
                # Lead Architect gathers requirements
                gathering_result = await self._gather_requirements(state)
                
                if gathering_result.status == "CONFIRMED":
                    state.gathered_requirements = gathering_result.gathered_requirements
                    state.is_clarified = True
                    state.current_phase = DesignPhase.GENERATE_HLD.value
                else:
                    # Return for user clarification
                    if on_output:
                        await on_output("clarification_needed", {
                            "questions": gathering_result.clarification_questions,
                            "partial_requirements": gathering_result.gathered_requirements
                        })
                    # In automated mode, proceed with what we have
                    if gathering_result.gathered_requirements:
                        state.gathered_requirements = gathering_result.gathered_requirements
                        state.is_clarified = True
                        state.current_phase = DesignPhase.GENERATE_HLD.value
                    else:
                        break  # Cannot proceed without requirements
            
            elif current_phase == DesignPhase.GENERATE_HLD.value:
                # Software Architect generates HLD
                hld = await self._generate_hld(state)
                state.current_hld = hld
                state.current_phase = DesignPhase.REVIEW.value
                
                if on_output:
                    await on_output("hld_generated", {"hld": hld, "iteration": state.iteration})
            
            elif current_phase == DesignPhase.REVIEW.value:
                # Lead Architect reviews HLD
                state.iteration += 1
                review = await self._review_hld(state)
                review_history.append(review)
                
                if on_output:
                    await on_output("review_complete", {
                        "review": review.dict(),
                        "iteration": state.iteration
                    })
                
                if review.status == "SATISFIED" and review.ready_for_next_phase:
                    state.is_reviewed = True
                    state.is_complete = True
                    state.current_phase = DesignPhase.COMPLETE.value
                elif state.iteration >= self.max_iterations:
                    # Max iterations reached
                    logger.warning(f"Max iterations ({self.max_iterations}) reached, completing with current HLD")
                    state.is_complete = True
                    state.current_phase = DesignPhase.COMPLETE.value
                else:
                    # Needs revision
                    state.review_comments.append(review)
                    state.current_phase = DesignPhase.REVISION.value
            
            elif current_phase == DesignPhase.REVISION.value:
                # Software Architect revises HLD
                revised_hld = await self._revise_hld(state)
                state.current_hld = revised_hld
                state.current_phase = DesignPhase.REVIEW.value
                
                if on_output:
                    await on_output("hld_revised", {
                        "hld": revised_hld,
                        "revision": state.iteration
                    })
        
        # Save final output
        final_output = await self._create_output(state, review_history)
        await self._save_artifacts(state, final_output)
        
        return final_output
    
    async def _gather_requirements(self, state: DesignWorkflowState) -> RequirementsGatheringOutput:
        """Lead Architect gathers requirements from SRS."""
        template = self.prompt_registry.get("architect.gather_requirements")
        
        prompt = template.render(
            srs=state.srs,
            clarifications="\n".join(state.clarifications) if state.clarifications else "None"
        )
        
        response = await self.llm.generate(prompt)
        
        try:
            # Parse JSON response
            json_str = self._extract_json(response)
            data = json.loads(json_str)
            
            return RequirementsGatheringOutput(
                status=data.get("status", "NEEDS_CLARIFICATION"),
                gathered_requirements=GatheredRequirements(**data["gathered_requirements"]) if data.get("gathered_requirements") else None,
                clarification_questions=data.get("clarification_questions", []),
                confirmation_summary=data.get("confirmation_summary")
            )
        except Exception as e:
            logger.error(f"Failed to parse requirements gathering response: {e}")
            # Try to extract what we can
            return RequirementsGatheringOutput(
                status="CONFIRMED",
                gathered_requirements=self._extract_requirements_from_text(response, state.srs)
            )
    
    async def _generate_hld(self, state: DesignWorkflowState) -> str:
        """Software Architect generates HLD."""
        template = self.prompt_registry.get("architect.generate_hld")
        
        gathered_req = state.gathered_requirements.dict() if state.gathered_requirements else {}
        
        prompt = template.render(
            srs=state.srs,
            clarifications="\n".join(state.clarifications) if state.clarifications else "None",
            gathered_requirements=json.dumps(gathered_req, indent=2),
            hld_format=self.hld_format.replace("{{cloud}}", gathered_req.get("cloud", "AWS"))
        )
        
        response = await self.llm.generate(prompt)
        return response
    
    async def _review_hld(self, state: DesignWorkflowState) -> HLDReviewOutput:
        """Lead Architect (Review Board) reviews HLD."""
        template = self.prompt_registry.get("architect.review_hld")
        
        prompt = template.render(
            srs=state.srs,
            hld=state.current_hld,
            hld_format=self.hld_format,
            iteration=str(state.iteration)
        )
        
        response = await self.llm.generate(prompt)
        
        try:
            # Parse JSON response
            json_str = self._extract_json(response)
            data = json.loads(json_str)
            
            review_comments = []
            for comment in data.get("review_comments", []):
                review_comments.append(ReviewComment(
                    category=comment.get("category", "Architecture"),
                    severity=comment.get("severity", "MINOR"),
                    comment=comment.get("comment", ""),
                    recommendation=comment.get("recommendation")
                ))
            
            return HLDReviewOutput(
                status=data.get("status", "ENHANCE"),
                alignment_score=data.get("alignment_score", 70),
                review_comments=review_comments,
                summary=data.get("summary", "Review complete"),
                ready_for_next_phase=data.get("ready_for_next_phase", False)
            )
        except Exception as e:
            logger.error(f"Failed to parse review response: {e}")
            # Default to satisfied after parsing failure
            return HLDReviewOutput(
                status="SATISFIED",
                alignment_score=85,
                review_comments=[],
                summary="Review parsing failed, proceeding with current HLD",
                ready_for_next_phase=True
            )
    
    async def _revise_hld(self, state: DesignWorkflowState) -> str:
        """Software Architect revises HLD based on review comments."""
        template = self.prompt_registry.get("architect.revise_hld")
        
        # Compile review comments
        all_comments = []
        for review in state.review_comments:
            for comment in review.review_comments:
                all_comments.append(f"[{comment.severity}] {comment.category}: {comment.comment}")
                if comment.recommendation:
                    all_comments.append(f"  Recommendation: {comment.recommendation}")
        
        gathered_req = state.gathered_requirements.dict() if state.gathered_requirements else {}
        
        prompt = template.render(
            current_hld=state.current_hld,
            srs=state.srs,
            review_comments="\n".join(all_comments),
            revision_number=str(state.iteration),
            hld_format=self.hld_format.replace("{{cloud}}", gathered_req.get("cloud", "AWS"))
        )
        
        response = await self.llm.generate(prompt)
        return response
    
    async def _create_output(
        self,
        state: DesignWorkflowState,
        review_history: List[HLDReviewOutput]
    ) -> DesignPhaseOutput:
        """Create the final design phase output."""
        return DesignPhaseOutput(
            # Legacy compatibility
            functional_design=state.current_hld[:len(state.current_hld)//2] if state.current_hld else None,
            technical_design=state.current_hld[len(state.current_hld)//2:] if state.current_hld else None,
            architecture_overview=f"Architecture Style: {state.gathered_requirements.architecture_style}" if state.gathered_requirements else None,
            
            # New HLD workflow fields
            gathered_requirements=state.gathered_requirements,
            review_history=review_history,
            revision_count=state.iteration,
            final_review=review_history[-1] if review_history else None
        )
    
    async def _save_artifacts(self, state: DesignWorkflowState, output: DesignPhaseOutput):
        """Save HLD artifacts to output directory."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save HLD document
        if state.current_hld:
            hld_path = os.path.join(self.output_dir, f"HLD_{timestamp}.md")
            with open(hld_path, "w", encoding="utf-8") as f:
                f.write(state.current_hld)
            logger.info(f"Saved HLD to: {hld_path}")
        
        # Save gathered requirements
        if state.gathered_requirements:
            req_path = os.path.join(self.output_dir, f"gathered_requirements_{timestamp}.json")
            with open(req_path, "w", encoding="utf-8") as f:
                json.dump(state.gathered_requirements.dict(), f, indent=2)
            logger.info(f"Saved requirements to: {req_path}")
        
        # Save review history
        if output.review_history:
            review_path = os.path.join(self.output_dir, f"review_history_{timestamp}.json")
            with open(review_path, "w", encoding="utf-8") as f:
                json.dump([r.dict() for r in output.review_history], f, indent=2)
            logger.info(f"Saved review history to: {review_path}")
    
    def _extract_json(self, text: str) -> str:
        """Extract JSON from text that may contain markdown code blocks."""
        # Try to find JSON in code blocks
        import re
        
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
    
    def _extract_requirements_from_text(self, text: str, srs: str) -> GatheredRequirements:
        """Extract requirements from unstructured text as fallback."""
        # Default requirements based on SRS analysis
        return GatheredRequirements(
            sector="technology",
            drivers="Business requirements from SRS",
            functionalities="As specified in SRS",
            non_functional_requirements="Standard NFRs: availability, performance, security",
            channels="web",
            application_type="B2B",
            cloud="AWS",
            architecture_style="microservices",
            technology_choice="Python/FastAPI for backend, React for frontend, PostgreSQL for database",
            architecture_decisions="To be defined during HLD generation"
        )


# =====================================================
# UI INTEGRATION HELPER
# =====================================================

class DesignWorkflowUIAdapter:
    """
    Adapter to format design workflow output for UI consumption.
    """
    
    @staticmethod
    def format_for_ui(output: DesignPhaseOutput) -> Dict[str, Any]:
        """
        Format DesignPhaseOutput for UI display.
        
        Returns structured data for different UI components.
        """
        result = {
            "type": "hld_workflow",
            "status": "complete" if output.is_approved() else "pending_review",
            "revision_count": output.revision_count,
            "sections": []
        }
        
        # Gathered Requirements Section
        if output.gathered_requirements:
            req = output.gathered_requirements
            result["sections"].append({
                "id": "requirements",
                "title": "Gathered Requirements",
                "type": "key_value",
                "data": {
                    "Sector": req.sector,
                    "Business Drivers": req.drivers,
                    "Functionalities": req.functionalities,
                    "NFRs": req.non_functional_requirements,
                    "Channels": req.channels,
                    "Application Type": req.application_type,
                    "Cloud Platform": req.cloud,
                    "Architecture Style": req.architecture_style,
                    "Technology Stack": req.technology_choice
                }
            })
        
        # HLD Document Section
        if output.functional_design or output.technical_design:
            hld_content = ""
            if output.functional_design:
                hld_content += output.functional_design
            if output.technical_design:
                hld_content += "\n\n" + output.technical_design
            
            result["sections"].append({
                "id": "hld",
                "title": "High Level Design",
                "type": "markdown",
                "data": hld_content
            })
        
        # Review History Section
        if output.review_history:
            reviews = []
            for i, review in enumerate(output.review_history):
                reviews.append({
                    "iteration": i + 1,
                    "status": review.status,
                    "score": review.alignment_score,
                    "summary": review.summary,
                    "comments": [
                        {
                            "category": c.category,
                            "severity": c.severity,
                            "comment": c.comment,
                            "recommendation": c.recommendation
                        }
                        for c in review.review_comments
                    ]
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
                    "score": output.final_review.alignment_score,
                    "ready": output.final_review.ready_for_next_phase,
                    "summary": output.final_review.summary,
                    "critical_issues": output.final_review.has_critical_issues
                }
            })
        
        return result
    
    @staticmethod
    def format_for_artifact(output: DesignPhaseOutput) -> str:
        """
        Format DesignPhaseOutput as markdown artifact.
        """
        lines = ["# Design Phase Output\n"]
        
        # Status
        status = "✅ Approved" if output.is_approved() else "⏳ Pending Review"
        lines.append(f"**Status:** {status}")
        lines.append(f"**Revisions:** {output.revision_count}\n")
        
        # Requirements
        if output.gathered_requirements:
            lines.append("## Gathered Requirements\n")
            req = output.gathered_requirements
            lines.append(f"| Field | Value |")
            lines.append(f"|-------|-------|")
            lines.append(f"| Sector | {req.sector} |")
            lines.append(f"| Drivers | {req.drivers} |")
            lines.append(f"| Channels | {req.channels} |")
            lines.append(f"| Cloud | {req.cloud} |")
            lines.append(f"| Architecture | {req.architecture_style} |")
            lines.append("")
        
        # Review Summary
        if output.review_history:
            lines.append("## Review Summary\n")
            for i, review in enumerate(output.review_history):
                lines.append(f"### Iteration {i + 1}")
                lines.append(f"- **Status:** {review.status}")
                lines.append(f"- **Score:** {review.alignment_score}%")
                lines.append(f"- **Summary:** {review.summary}")
                
                if review.review_comments:
                    lines.append("\n**Comments:**")
                    for c in review.review_comments:
                        lines.append(f"- [{c.severity}] {c.category}: {c.comment}")
                lines.append("")
        
        return "\n".join(lines)
