"""
Testing Phase Workflow Executor
Implements the multi-agent regression test case generation workflow:
1. Test Lead - Gather Information from SRS/HLD
2. Tester - Generate Regression Test Cases
3. Senior Tester - Review Test Cases
4. Tester - Revise Test Cases (if needed)
5. Store Test Cases - Write to disk
"""

import json
import os
import re
import logging
from typing import Optional, Dict, Any, List, Callable
from datetime import datetime
from enum import Enum

from .output_schemas import (
    TestingClarifications,
    TestingGatheringOutput,
    RTCTestCase,
    RegressionTestSuite,
    RTCReviewOutput,
    RTCReviewComment,
    RTCCoverageSummary,
    TestingWorkflowState,
    TestingPhaseOutput
)
from .prompt_registry import PromptRegistry

logger = logging.getLogger(__name__)


class TestingPhase(str, Enum):
    """Testing workflow phases."""
    GATHER_INFO = "gather_info"
    GENERATE_RTC = "generate_rtc"
    REVIEW_RTC = "review_rtc"
    REVISE_RTC = "revise_rtc"
    STORE_RTC = "store_rtc"
    COMPLETE = "complete"


class TestingWorkflowExecutor:
    """
    Executes the multi-agent testing workflow.
    
    Flow:
    1. Test Lead gathers information from SRS + HLD
    2. Tester generates regression test cases
    3. Senior Tester reviews test cases
    4. If ENHANCE: Tester revises test cases
    5. Repeat 3-4 until SATISFIED or max iterations
    6. Store test cases to disk
    """
    
    def __init__(
        self,
        llm_client: Any,
        prompt_registry: Optional[PromptRegistry] = None,
        max_iterations: int = 3,
        output_dir: str = "output"
    ):
        """
        Initialize the testing workflow executor.
        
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
    
    async def execute(
        self,
        srs: str,
        hld: str,
        user_clarifications: Optional[List[str]] = None,
        initial_info: Optional[Dict[str, Any]] = None,
        on_phase_change: Optional[Callable] = None,
        on_output: Optional[Callable] = None
    ) -> TestingPhaseOutput:
        """
        Execute the complete testing workflow.
        
        Args:
            srs: Software Requirements Specification
            hld: High Level Design document
            user_clarifications: Optional list of user clarifications
            initial_info: Optional pre-gathered info
            on_phase_change: Callback when phase changes
            on_output: Callback for intermediate outputs
            
        Returns:
            TestingPhaseOutput with complete test suite
        """
        # Initialize state
        state = TestingWorkflowState(
            srs=srs,
            hld=hld,
            clarifications=user_clarifications or [],
            max_iterations=self.max_iterations
        )
        
        if initial_info:
            state.gathered_info = TestingClarifications(**initial_info)
            state.is_clarified = True
            state.current_phase = TestingPhase.GENERATE_RTC.value
        
        review_history: List[RTCReviewOutput] = []
        
        while state.should_continue():
            current_phase = state.current_phase
            
            if on_phase_change:
                await on_phase_change(current_phase, state.iteration)
            
            logger.info(f"Testing workflow - Phase: {current_phase}, Iteration: {state.iteration}")
            
            if current_phase == TestingPhase.GATHER_INFO.value:
                # Test Lead gathers information
                gathering_result = await self._gather_info(state)
                
                if gathering_result.status == "CONFIRMED":
                    state.gathered_info = gathering_result.gathered_info
                    state.is_clarified = True
                    state.current_phase = TestingPhase.GENERATE_RTC.value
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
                        state.current_phase = TestingPhase.GENERATE_RTC.value
                    else:
                        break
            
            elif current_phase == TestingPhase.GENERATE_RTC.value:
                # Tester generates regression test cases
                test_suite = await self._generate_rtc(state)
                state.current_rtc = test_suite
                state.current_phase = TestingPhase.REVIEW_RTC.value
                
                # Save intermediate version
                await self._save_version(test_suite, state.iteration)
                
                if on_output:
                    await on_output("rtc_generated", {
                        "test_cases": test_suite.total_cases,
                        "iteration": state.iteration
                    })
            
            elif current_phase == TestingPhase.REVIEW_RTC.value:
                # Senior Tester reviews test cases
                state.iteration += 1
                review = await self._review_rtc(state)
                review_history.append(review)
                
                if on_output:
                    await on_output("review_complete", {
                        "review": review.dict(),
                        "iteration": state.iteration
                    })
                
                if review.status == "SATISFIED" and review.ready_for_execution:
                    state.is_reviewed = True
                    state.current_phase = TestingPhase.STORE_RTC.value
                elif state.iteration >= self.max_iterations:
                    logger.warning(f"Max iterations ({self.max_iterations}) reached, storing current RTC")
                    state.current_phase = TestingPhase.STORE_RTC.value
                else:
                    # Needs revision
                    state.review_history.append(review)
                    state.current_phase = TestingPhase.REVISE_RTC.value
            
            elif current_phase == TestingPhase.REVISE_RTC.value:
                # Tester revises test cases
                revised_suite = await self._revise_rtc(state)
                state.current_rtc = revised_suite
                state.current_phase = TestingPhase.REVIEW_RTC.value
                
                # Save intermediate version
                await self._save_version(revised_suite, state.iteration)
                
                if on_output:
                    await on_output("rtc_revised", {
                        "test_cases": revised_suite.total_cases,
                        "revision": state.iteration
                    })
            
            elif current_phase == TestingPhase.STORE_RTC.value:
                # Store final test cases
                await self._store_rtc(state)
                state.is_complete = True
                state.current_phase = TestingPhase.COMPLETE.value
                
                if on_output:
                    await on_output("rtc_stored", {
                        "directory": self.output_dir,
                        "test_cases": state.current_rtc.total_cases if state.current_rtc else 0
                    })
        
        # Create final output
        final_review = review_history[-1] if review_history else None
        
        return TestingPhaseOutput(
            test_suite=state.current_rtc,
            gathered_info=state.gathered_info,
            review_history=review_history,
            revision_count=state.iteration,
            final_review=final_review,
            test_cases_generated=state.current_rtc.total_cases if state.current_rtc else 0,
            coverage_score=final_review.coverage_score if final_review else 0
        )
    
    async def _gather_info(self, state: TestingWorkflowState) -> TestingGatheringOutput:
        """Phase 1: Test Lead gathers information."""
        template = self.prompt_registry.get("tester.gather_info")
        
        clarifications_text = "\n".join(state.clarifications) if state.clarifications else "None"
        
        prompt = template.render(
            srs=state.srs,
            hld=state.hld,
            clarifications=clarifications_text
        )
        
        response = self.llm.invoke(prompt)
        response_text = response.content if hasattr(response, 'content') else str(response)
        
        # Parse JSON response
        try:
            json_match = re.search(r'```json\s*(.*?)\s*```', response_text, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group(1))
            else:
                data = json.loads(response_text)
            
            gathered_info = None
            if data.get("gathered_info"):
                gathered_info = TestingClarifications(**data["gathered_info"])
            
            return TestingGatheringOutput(
                status=data.get("status", "NEEDS_CLARIFICATION"),
                gathered_info=gathered_info,
                clarification_questions=data.get("clarification_questions", []),
                confirmation_summary=data.get("confirmation_summary")
            )
        except Exception as e:
            logger.error(f"Failed to parse gathering response: {e}")
            # Return with needs clarification status
            return TestingGatheringOutput(
                status="NEEDS_CLARIFICATION",
                clarification_questions=["Could not parse response. Please provide clarifications."]
            )
    
    async def _generate_rtc(self, state: TestingWorkflowState) -> RegressionTestSuite:
        """Phase 2: Generate regression test cases."""
        template = self.prompt_registry.get("tester.generate_rtc")
        
        gathered_info_text = ""
        if state.gathered_info:
            gathered_info_text = json.dumps(state.gathered_info.dict(), indent=2)
        
        previous_rtc = ""
        if state.current_rtc:
            previous_rtc = state.current_rtc.to_markdown()
        
        prompt = template.render(
            srs=state.srs,
            hld=state.hld,
            gathered_info=gathered_info_text,
            previous_rtc=previous_rtc
        )
        
        response = self.llm.invoke(prompt)
        response_text = response.content if hasattr(response, 'content') else str(response)
        
        # Parse test cases from markdown
        test_cases = self._extract_test_cases(response_text)
        
        return RegressionTestSuite(
            test_cases=test_cases,
            revision=state.iteration + 1,
            generated_at=datetime.now().isoformat()
        )
    
    def _extract_test_cases(self, response_text: str) -> List[RTCTestCase]:
        """Extract test cases from markdown response."""
        test_cases = []
        
        # Pattern to match test case blocks
        tc_pattern = r'##\s*Test\s*Case\s*ID:\s*(\w+[-_]?\d*)(.*?)(?=##\s*Test\s*Case\s*ID:|---|\Z)'
        matches = re.findall(tc_pattern, response_text, re.DOTALL | re.IGNORECASE)
        
        for match in matches:
            tc_id = match[0]
            tc_content = match[1]
            
            # Extract fields
            title_match = re.search(r'\*\*Title\*\*:\s*(.+?)(?:\n|$)', tc_content)
            desc_match = re.search(r'\*\*Description\*\*:\s*(.+?)(?:\n|$)', tc_content)
            priority_match = re.search(r'\*\*Priority\*\*:\s*(High|Medium|Low)', tc_content, re.IGNORECASE)
            type_match = re.search(r'\*\*Type\*\*:\s*(.+?)(?:\n|$)', tc_content)
            req_match = re.search(r'\*\*Related\s*Requirement\*\*:\s*(.+?)(?:\n|$)', tc_content)
            
            # Extract preconditions
            preconditions = []
            pre_section = re.search(r'###\s*Preconditions\s*(.*?)(?=###|\Z)', tc_content, re.DOTALL)
            if pre_section:
                preconditions = re.findall(r'[-*]\s*(.+)', pre_section.group(1))
            
            # Extract test steps
            test_steps = []
            steps_section = re.search(r'###\s*Test\s*Steps\s*(.*?)(?=###|\Z)', tc_content, re.DOTALL)
            if steps_section:
                test_steps = re.findall(r'\d+\.\s*(.+)', steps_section.group(1))
            
            # Extract expected results
            expected_results = []
            results_section = re.search(r'###\s*Expected\s*Results?\s*(.*?)(?=###|\Z)', tc_content, re.DOTALL)
            if results_section:
                expected_results = re.findall(r'[-*]\s*(.+)', results_section.group(1))
            
            # Extract test data
            test_data = {}
            data_section = re.search(r'###\s*Test\s*Data\s*(.*?)(?=###|\Z)', tc_content, re.DOTALL)
            if data_section:
                data_matches = re.findall(r'\|\s*(\w+)\s*\|\s*([^|]+)\s*\|', data_section.group(1))
                for key, value in data_matches:
                    if key.lower() not in ['field', 'value', '---', '----']:
                        test_data[key] = value.strip()
            
            # Extract remarks
            remarks = None
            remarks_section = re.search(r'###\s*Remarks\s*(.*?)(?=###|---|\Z)', tc_content, re.DOTALL)
            if remarks_section:
                remarks = remarks_section.group(1).strip()
            
            # Create test case if we have minimum required fields
            if test_steps and expected_results:
                test_cases.append(RTCTestCase(
                    id=tc_id,
                    title=title_match.group(1).strip() if title_match else f"Test {tc_id}",
                    description=desc_match.group(1).strip() if desc_match else None,
                    priority=priority_match.group(1).capitalize() if priority_match else "Medium",
                    type=type_match.group(1).strip() if type_match else "Functional",
                    related_requirement=req_match.group(1).strip() if req_match else None,
                    preconditions=preconditions if preconditions else None,
                    test_steps=test_steps,
                    test_data=test_data if test_data else None,
                    expected_results=expected_results,
                    remarks=remarks
                ))
        
        # If no test cases found, create a placeholder
        if not test_cases:
            logger.warning("No test cases extracted, creating placeholder")
            test_cases.append(RTCTestCase(
                id="RTC_001",
                title="Placeholder Test Case",
                description="Could not parse test cases from response",
                test_steps=["Review generated content manually"],
                expected_results=["Manual review required"]
            ))
        
        return test_cases
    
    async def _review_rtc(self, state: TestingWorkflowState) -> RTCReviewOutput:
        """Phase 3: Senior Tester reviews test cases."""
        template = self.prompt_registry.get("tester.review_rtc")
        
        rtc_text = state.current_rtc.to_markdown() if state.current_rtc else ""
        
        prompt = template.render(
            srs=state.srs,
            hld=state.hld,
            rtc=rtc_text,
            iteration=str(state.iteration)
        )
        
        response = self.llm.invoke(prompt)
        response_text = response.content if hasattr(response, 'content') else str(response)
        
        # Parse JSON response
        try:
            json_match = re.search(r'```json\s*(.*?)\s*```', response_text, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group(1))
            else:
                data = json.loads(response_text)
            
            review_comments = []
            for comment_data in data.get("review_comments", []):
                review_comments.append(RTCReviewComment(**comment_data))
            
            coverage_summary = None
            if data.get("coverage_summary"):
                coverage_summary = RTCCoverageSummary(**data["coverage_summary"])
            
            return RTCReviewOutput(
                status=data.get("status", "ENHANCE"),
                coverage_score=data.get("coverage_score", 70),
                review_comments=review_comments,
                coverage_summary=coverage_summary,
                alignments=data.get("alignments"),
                mismatches=data.get("mismatches"),
                match_percentage=data.get("match_percentage", 70),
                positive_aspects=data.get("positive_aspects"),
                summary=data.get("summary"),
                ready_for_execution=data.get("ready_for_execution", False)
            )
        except Exception as e:
            logger.error(f"Failed to parse review response: {e}")
            return RTCReviewOutput(
                status="ENHANCE",
                coverage_score=70,
                review_comments=[RTCReviewComment(
                    test_case_id="GENERAL",
                    severity="MAJOR",
                    category="Quality",
                    issue="Could not parse review response",
                    recommendation="Manual review required"
                )],
                ready_for_execution=False
            )
    
    async def _revise_rtc(self, state: TestingWorkflowState) -> RegressionTestSuite:
        """Phase 4: Revise test cases based on feedback."""
        template = self.prompt_registry.get("tester.revise_rtc")
        
        rtc_text = state.current_rtc.to_markdown() if state.current_rtc else ""
        
        # Get latest review feedback
        review_feedback = ""
        if state.review_history:
            latest_review = state.review_history[-1]
            review_feedback = json.dumps(latest_review.dict(), indent=2)
        
        prompt = template.render(
            srs=state.srs,
            hld=state.hld,
            rtc=rtc_text,
            review_feedback=review_feedback,
            revision=str(state.iteration + 1)
        )
        
        response = self.llm.invoke(prompt)
        response_text = response.content if hasattr(response, 'content') else str(response)
        
        # Parse revised test cases
        test_cases = self._extract_test_cases(response_text)
        
        return RegressionTestSuite(
            test_cases=test_cases,
            revision=state.iteration + 1,
            generated_at=datetime.now().isoformat()
        )
    
    async def _save_version(self, test_suite: RegressionTestSuite, iteration: int):
        """Save intermediate version of test cases."""
        filename = f"rtc_v{iteration}.md"
        filepath = os.path.join(self.output_dir, filename)
        
        content = test_suite.to_markdown()
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        
        logger.info(f"Saved RTC version {iteration} to {filepath}")
    
    async def _store_rtc(self, state: TestingWorkflowState):
        """Store final test cases."""
        if not state.current_rtc:
            return
        
        # Save final version
        filename = "regression_test_cases.md"
        filepath = os.path.join(self.output_dir, filename)
        
        content = state.current_rtc.to_markdown()
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        
        logger.info(f"Stored final RTC to {filepath}")
        
        # Also save as JSON for automation
        json_filename = "regression_test_cases.json"
        json_filepath = os.path.join(self.output_dir, json_filename)
        
        json_data = {
            "test_cases": [tc.dict() for tc in state.current_rtc.test_cases],
            "revision": state.current_rtc.revision,
            "generated_at": state.current_rtc.generated_at,
            "summary": {
                "total": state.current_rtc.total_cases,
                "by_priority": state.current_rtc.by_priority,
                "by_type": state.current_rtc.by_type
            }
        }
        
        with open(json_filepath, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, indent=2)
        
        logger.info(f"Stored RTC JSON to {json_filepath}")


class TestingWorkflowUIAdapter:
    """Adapts testing workflow output for UI display."""
    
    @staticmethod
    def format_for_ui(output: TestingPhaseOutput) -> Dict[str, Any]:
        """Format testing output for UI display."""
        sections = []
        
        # Status card
        is_approved = output.is_approved()
        status_data = {
            "status": "SATISFIED" if is_approved else "ENHANCE",
            "ready": is_approved,
            "score": output.coverage_score,
            "summary": output.final_review.summary if output.final_review else "Pending review",
            "test_cases_count": output.test_cases_generated,
            "revisions": output.revision_count,
            "critical_issues": output.final_review.has_critical_issues if output.final_review else False
        }
        sections.append({
            "id": "status",
            "title": "Test Suite Status",
            "type": "status_card",
            "data": status_data
        })
        
        # Gathered info
        if output.gathered_info:
            sections.append({
                "id": "gathered_info",
                "title": "Testing Requirements",
                "type": "key_value",
                "data": output.gathered_info.dict()
            })
        
        # Test cases summary
        if output.test_suite:
            sections.append({
                "id": "test_summary",
                "title": "Test Cases Summary",
                "type": "summary_card",
                "data": output.get_test_summary()
            })
            
            # Test cases list
            sections.append({
                "id": "test_cases",
                "title": "Regression Test Cases",
                "type": "test_cases_list",
                "data": {
                    "test_cases": [tc.dict() for tc in output.test_suite.test_cases],
                    "markdown": output.test_suite.to_markdown()
                }
            })
        
        # Review history
        if output.review_history:
            review_timeline = []
            for i, review in enumerate(output.review_history):
                review_timeline.append({
                    "iteration": i + 1,
                    "status": review.status,
                    "score": review.coverage_score,
                    "summary": review.summary,
                    "comments": [c.dict() for c in review.review_comments],
                    "match_percentage": review.match_percentage,
                    "positive_aspects": review.positive_aspects
                })
            
            sections.append({
                "id": "review_history",
                "title": "Review History",
                "type": "review_timeline",
                "data": review_timeline
            })
        
        return {
            "type": "testing_workflow",
            "status": "approved" if is_approved else "pending_review",
            "revision_count": output.revision_count,
            "test_cases_generated": output.test_cases_generated,
            "sections": sections
        }
    
    @staticmethod
    def format_for_artifact(output: TestingPhaseOutput) -> str:
        """Format testing output as markdown artifact."""
        lines = ["# Regression Test Cases - Artifact\n"]
        
        # Summary
        lines.append("## Summary\n")
        lines.append(f"- **Status**: {'✅ Approved' if output.is_approved() else '⏳ Pending Review'}")
        lines.append(f"- **Test Cases Generated**: {output.test_cases_generated}")
        lines.append(f"- **Coverage Score**: {output.coverage_score}%")
        lines.append(f"- **Revisions**: {output.revision_count}")
        
        # Test suite
        if output.test_suite:
            lines.append("\n---\n")
            lines.append(output.test_suite.to_markdown())
        
        return "\n".join(lines)
