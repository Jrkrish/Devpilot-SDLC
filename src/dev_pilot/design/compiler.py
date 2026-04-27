"""
Design Compiler — Orchestrator

The central orchestrator that coordinates all design engines to produce
a complete, consistent, previewable design from input documents.

Pipeline:
    1. Parse & validate inputs (SRS, HLD, requirements, stories, feedback)
    2. Extract design entities via LLM (FunctionalDesignEngine)
    3. Extract architecture via LLM (TechnicalDesignEngine)
    4. Build shared DesignSchema linking functional ↔ technical
    5. Generate Mermaid diagrams (DiagramGenerator)
    6. Render preview artifacts (DesignPreviewRenderer)
    7. Run consistency validation (DesignConsistencyChecker)
    8. Return DesignCompilationOutput
"""

from typing import Any, Dict, List, Optional
from datetime import datetime, timezone
from loguru import logger

from src.dev_pilot.design.models import (
    DesignCompilationOutput,
    DesignConsistencyCheck,
    DesignSchema,
    DesignType,
    FunctionalDesignModel,
    TechnicalDesignModel,
    DiagramSet,
)
from src.dev_pilot.design.functional_engine import FunctionalDesignEngine
from src.dev_pilot.design.technical_engine import TechnicalDesignEngine
from src.dev_pilot.design.diagram_generator import DiagramGenerator
from src.dev_pilot.design.preview_renderer import DesignPreviewRenderer
from src.dev_pilot.design.consistency_checker import DesignConsistencyChecker
from src.dev_pilot.design.schema_builder import DesignSchemaBuilder


class DesignCompiler:
    """
    Master orchestrator for the Design Compilation & Preview pipeline.
    
    Usage:
        compiler = DesignCompiler(llm)
        output = await compiler.compile(
            project_name="MyApp",
            requirements=["Users can register", "Users can login"],
            user_stories=user_story_list,
            architecture_notes="Microservices with PostgreSQL",
            review_comments="Add rate limiting",
        )
    """
    
    def __init__(self, llm: Any):
        """
        Initialize with a LangChain-compatible LLM.
        
        Args:
            llm: LangChain chat model (Groq, Gemini, OpenAI, etc.)
        """
        self.llm = llm
        self.functional_engine = FunctionalDesignEngine(llm)
        self.technical_engine = TechnicalDesignEngine(llm)
        self.diagram_generator = DiagramGenerator(llm)
        self.preview_renderer = DesignPreviewRenderer()
        self.consistency_checker = DesignConsistencyChecker()
        self.schema_builder = DesignSchemaBuilder()
        
        logger.info("DesignCompiler initialized")
    
    async def compile(
        self,
        project_name: str,
        requirements: List[str],
        user_stories: Any = None,
        srs_document: Optional[str] = None,
        hld_document: Optional[str] = None,
        architecture_notes: Optional[str] = None,
        review_comments: Optional[str] = None,
        existing_design: Optional[DesignCompilationOutput] = None,
        feedback: Optional[str] = None,
    ) -> DesignCompilationOutput:
        """
        Execute the full design compilation pipeline.
        
        This is the SINGLE ENTRY POINT for design generation.
        All inputs are treated as the source of truth.
        
        Args:
            project_name: Name of the project
            requirements: List of requirement strings
            user_stories: UserStoryList or raw user stories text
            srs_document: Software Requirements Specification (optional)
            hld_document: High-Level Design document (optional)
            architecture_notes: Architecture decisions/constraints (optional)
            review_comments: Stakeholder review feedback (optional)
            existing_design: Previous design output for refinement (optional)
            feedback: Specific feedback to incorporate (optional)
            
        Returns:
            DesignCompilationOutput — complete, previewable design
        """
        logger.info(f"▶ Design compilation started for: {project_name}")
        start_time = datetime.now(timezone.utc)
        
        # ─── Step 0: Build unified input context ───
        input_context = self._build_input_context(
            project_name=project_name,
            requirements=requirements,
            user_stories=user_stories,
            srs_document=srs_document,
            hld_document=hld_document,
            architecture_notes=architecture_notes,
            review_comments=review_comments,
            feedback=feedback,
        )
        
        logger.info("  ✓ Input context assembled")
        
        # ─── Step 1: Generate Functional Design ───
        logger.info("  → Generating functional design model...")
        functional_model = await self.functional_engine.generate(
            project_name=project_name,
            input_context=input_context,
            existing_model=existing_design.functional_design if existing_design else None,
        )
        logger.info(f"  ✓ Functional design: {len(functional_model.pages)} pages, "
                     f"{len(functional_model.user_flows)} flows, "
                     f"{len(functional_model.user_roles)} roles")
        
        # ─── Step 2: Generate Technical Design ───
        logger.info("  → Generating technical design model...")
        technical_model = await self.technical_engine.generate(
            project_name=project_name,
            input_context=input_context,
            functional_model=functional_model,
            existing_model=existing_design.technical_design if existing_design else None,
        )
        logger.info(f"  ✓ Technical design: {len(technical_model.architecture_model.services)} services, "
                     f"{len(technical_model.architecture_model.data_model)} entities, "
                     f"{len(technical_model.architecture_model.api_specifications)} endpoints")
        
        # ─── Step 3: Build Shared Design Schema ───
        logger.info("  → Building design schema (functional ↔ technical link)...")
        design_schema = self.schema_builder.build(
            project_name=project_name,
            functional_model=functional_model,
            technical_model=technical_model,
            requirements=requirements,
            user_stories=user_stories,
        )
        logger.info(f"  ✓ Schema built: {len(design_schema.trace)} trace entries")
        
        # ─── Step 4: Generate Mermaid Diagrams ───
        logger.info("  → Generating Mermaid diagrams...")
        diagrams = await self.diagram_generator.generate_all(
            project_name=project_name,
            functional_model=functional_model,
            technical_model=technical_model,
        )
        technical_model.diagrams = diagrams
        logger.info("  ✓ All 8 diagrams generated")
        
        # ─── Step 5: Render Previews ───
        logger.info("  → Rendering design previews...")
        functional_preview = self.preview_renderer.render_functional(
            project_name=project_name,
            functional_model=functional_model,
        )
        technical_preview = self.preview_renderer.render_technical(
            project_name=project_name,
            technical_model=technical_model,
        )
        diagram_preview = self.preview_renderer.render_diagrams(
            diagrams=diagrams,
        )
        logger.info("  ✓ Previews rendered")
        
        # ─── Step 6: Consistency Validation ───
        logger.info("  → Running consistency checks...")
        consistency = self.consistency_checker.validate(
            requirements=requirements,
            user_stories=user_stories,
            functional_model=functional_model,
            technical_model=technical_model,
            design_schema=design_schema,
        )
        logger.info(f"  ✓ Consistency: matches={consistency.matches_input_documents}, "
                     f"coverage={consistency.coverage_score:.0f}%, "
                     f"assumptions={len(consistency.assumptions_made)}")
        
        # ─── Step 7: Assemble final output ───
        elapsed = (datetime.now(timezone.utc) - start_time).total_seconds()
        logger.info(f"◼ Design compilation complete in {elapsed:.1f}s")
        
        design_schema.created_at = datetime.now(timezone.utc).isoformat()
        
        return DesignCompilationOutput(
            design_type=self._infer_design_type(input_context),
            functional_design=functional_model,
            technical_design=technical_model,
            design_schema=design_schema,
            design_consistency_check=consistency,
            next_node="review_design",
            functional_preview=functional_preview,
            technical_preview=technical_preview,
            diagram_preview=diagram_preview,
        )
    
    def _build_input_context(
        self,
        project_name: str,
        requirements: List[str],
        user_stories: Any,
        srs_document: Optional[str],
        hld_document: Optional[str],
        architecture_notes: Optional[str],
        review_comments: Optional[str],
        feedback: Optional[str],
    ) -> Dict[str, Any]:
        """Assemble all inputs into a unified context dict."""
        context = {
            "project_name": project_name,
            "requirements": requirements,
            "requirements_text": "\n".join(f"- {r}" for r in requirements) if requirements else "",
        }
        
        # User stories - handle multiple formats
        if user_stories:
            if hasattr(user_stories, "user_stories"):
                # Pydantic UserStoryList
                stories_text = []
                for s in user_stories.user_stories:
                    stories_text.append(
                        f"**US-{s.id}: {s.title}**\n"
                        f"  Description: {s.description}\n"
                        f"  Priority: {s.priority}\n"
                        f"  Acceptance Criteria: {s.acceptance_criteria}"
                    )
                context["user_stories_text"] = "\n\n".join(stories_text)
                context["user_stories_structured"] = [
                    {"id": s.id, "title": s.title, "description": s.description,
                     "priority": s.priority, "acceptance_criteria": s.acceptance_criteria}
                    for s in user_stories.user_stories
                ]
            elif isinstance(user_stories, str):
                context["user_stories_text"] = user_stories
                context["user_stories_structured"] = []
            elif isinstance(user_stories, list):
                context["user_stories_text"] = "\n".join(str(s) for s in user_stories)
                context["user_stories_structured"] = user_stories
            else:
                context["user_stories_text"] = str(user_stories)
                context["user_stories_structured"] = []
        else:
            context["user_stories_text"] = ""
            context["user_stories_structured"] = []
        
        if srs_document:
            context["srs_document"] = srs_document
        if hld_document:
            context["hld_document"] = hld_document
        if architecture_notes:
            context["architecture_notes"] = architecture_notes
        if review_comments:
            context["review_comments"] = review_comments
        if feedback:
            context["feedback"] = feedback
        
        return context
    
    def _infer_design_type(self, context: Dict[str, Any]) -> DesignType:
        """Infer whether this is high-level, low-level, or mixed."""
        has_hld = "hld_document" in context
        has_srs = "srs_document" in context
        has_detailed_stories = bool(context.get("user_stories_structured"))
        
        if has_hld and not has_srs and not has_detailed_stories:
            return DesignType.HIGH_LEVEL
        elif has_srs and has_detailed_stories:
            return DesignType.LOW_LEVEL
        else:
            return DesignType.MIXED
