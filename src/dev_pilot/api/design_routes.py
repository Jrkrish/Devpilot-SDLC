"""
Design Compilation & Preview API Routes

FastAPI endpoints for the Design Compilation & Preview Engine.
These endpoints power the advanced design phase with structured,
previewable, and stakeholder-ready design artifacts.

Endpoints:
    POST /api/v1/design/compile          — Full design compilation
    POST /api/v1/design/compile-preview   — Quick preview without full compilation
    GET  /api/v1/design/{task_id}/schema  — Get design schema
    GET  /api/v1/design/{task_id}/diagrams — Get all Mermaid diagrams
    GET  /api/v1/design/{task_id}/functional — Get functional preview
    GET  /api/v1/design/{task_id}/technical  — Get technical preview
    GET  /api/v1/design/{task_id}/consistency — Get consistency report
    GET  /api/v1/design/{task_id}/full    — Get complete compilation output
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional
from loguru import logger
from datetime import datetime, timezone
import uuid

from src.dev_pilot.design.compiler import DesignCompiler
from src.dev_pilot.design.models import DesignCompilationOutput
from src.dev_pilot.LLMS.llm_manager import LLMManager


router = APIRouter(prefix="/api/v1/design", tags=["Design Compilation & Preview"])

# ── In-memory cache for design compilations ──
_design_cache: Dict[str, Dict[str, Any]] = {}


# ═══════════════════════════════════════════════════════════════
# REQUEST / RESPONSE MODELS
# ═══════════════════════════════════════════════════════════════

class DesignCompileRequest(BaseModel):
    """Request to compile a full design."""
    project_name: str = Field(..., description="Project name")
    requirements: List[str] = Field(..., description="List of requirements")
    user_stories: Optional[Any] = Field(None, description="User stories (structured or text)")
    srs_document: Optional[str] = Field(None, description="Software Requirements Specification")
    hld_document: Optional[str] = Field(None, description="High-Level Design document")
    architecture_notes: Optional[str] = Field(None, description="Architecture notes/constraints")
    review_comments: Optional[str] = Field(None, description="Review feedback to incorporate")
    feedback: Optional[str] = Field(None, description="Specific feedback")
    execution_id: Optional[str] = Field(None, description="Link to workflow execution")
    epic_key: Optional[str] = Field(None, description="Jira epic key")


class DesignCompileResponse(BaseModel):
    """Response with full design compilation results."""
    design_id: str = Field(..., description="Unique design compilation ID")
    design_type: str
    
    # Previews (ready for rendering)
    functional_preview: str
    technical_preview: str
    diagram_preview: str
    
    # Structured data
    functional_schema: Dict[str, Any]
    technical_schema: Dict[str, Any]
    design_schema: Dict[str, Any]
    
    # Validation
    consistency_check: Dict[str, Any]
    
    # Metadata
    next_node: str
    compiled_at: str
    
    # Statistics
    stats: Dict[str, Any]


class DiagramsResponse(BaseModel):
    """Response with all diagram definitions."""
    design_id: str
    diagrams: Dict[str, str]
    diagram_preview: str


class ConsistencyResponse(BaseModel):
    """Response with consistency validation results."""
    design_id: str
    matches_input_documents: bool
    coverage_score: float
    assumptions_made: List[str]
    warnings: List[str]
    orphaned_components: List[str]
    missing_requirements: List[str]


# ═══════════════════════════════════════════════════════════════
# ENDPOINTS
# ═══════════════════════════════════════════════════════════════

@router.post("/compile", response_model=DesignCompileResponse)
async def compile_design(request: DesignCompileRequest):
    """
    Execute the full Design Compilation & Preview pipeline.
    
    This is the main endpoint that produces:
    - Structured functional design (pages, components, flows, roles)
    - Structured technical design (architecture, data model, APIs)
    - 8 Mermaid diagrams
    - Rendered preview artifacts
    - Consistency validation report
    """
    try:
        logger.info(f"Design compilation requested for: {request.project_name}")
        
        # Get LLM instance
        llm_manager = LLMManager()
        llm = llm_manager.get_llm()
        
        # Create compiler and run
        compiler = DesignCompiler(llm)
        compilation: DesignCompilationOutput = await compiler.compile(
            project_name=request.project_name,
            requirements=request.requirements,
            user_stories=request.user_stories,
            srs_document=request.srs_document,
            hld_document=request.hld_document,
            architecture_notes=request.architecture_notes,
            review_comments=request.review_comments,
            feedback=request.feedback,
        )
        
        # Generate design ID
        design_id = f"design-{uuid.uuid4().hex[:12]}"
        compiled_at = datetime.now(timezone.utc).isoformat()
        
        # Serialize
        compilation_dict = compilation.model_dump(mode="json")
        
        # Cache the result
        _design_cache[design_id] = {
            "compilation": compilation_dict,
            "compiled_at": compiled_at,
            "project_name": request.project_name,
            "execution_id": request.execution_id,
            "epic_key": request.epic_key,
        }
        
        # Build stats
        func = compilation.functional_design
        tech = compilation.technical_design.architecture_model
        stats = {
            "pages": len(func.pages),
            "components": sum(len(p.components) for p in func.pages) + len(func.components),
            "user_flows": len(func.user_flows),
            "user_roles": len(func.user_roles),
            "business_rules": len(func.business_rules),
            "services": len(tech.services),
            "data_entities": len(tech.data_model),
            "api_endpoints": len(tech.api_specifications),
            "tech_stack_items": len(tech.tech_stack),
            "deployment_nodes": len(tech.deployment_nodes),
            "diagrams_generated": sum(1 for d in [
                compilation.technical_design.diagrams.system_context,
                compilation.technical_design.diagrams.application_architecture,
                compilation.technical_design.diagrams.data_model,
                compilation.technical_design.diagrams.data_flow,
                compilation.technical_design.diagrams.interaction_flow,
                compilation.technical_design.diagrams.deployment_architecture,
                compilation.technical_design.diagrams.user_journey,
                compilation.technical_design.diagrams.state_machine,
            ] if d and d.strip()),
            "coverage_score": compilation.design_consistency_check.coverage_score,
            "warnings": len(compilation.design_consistency_check.warnings),
        }
        
        return DesignCompileResponse(
            design_id=design_id,
            design_type=compilation.design_type.value,
            functional_preview=compilation.functional_preview,
            technical_preview=compilation.technical_preview,
            diagram_preview=compilation.diagram_preview,
            functional_schema=compilation.functional_design.model_dump(mode="json"),
            technical_schema=compilation.technical_design.model_dump(mode="json"),
            design_schema=compilation.design_schema.model_dump(mode="json"),
            consistency_check=compilation.design_consistency_check.model_dump(mode="json"),
            next_node="review_design",
            compiled_at=compiled_at,
            stats=stats,
        )
        
    except Exception as e:
        logger.error(f"Design compilation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{design_id}/diagrams", response_model=DiagramsResponse)
async def get_design_diagrams(design_id: str):
    """Get all Mermaid diagram definitions for a compiled design."""
    cached = _design_cache.get(design_id)
    if not cached:
        raise HTTPException(status_code=404, detail=f"Design {design_id} not found")
    
    comp = cached["compilation"]
    diagrams_data = comp.get("technical_design", {}).get("diagrams", {})
    diagram_preview = comp.get("diagram_preview", "")
    
    return DiagramsResponse(
        design_id=design_id,
        diagrams=diagrams_data,
        diagram_preview=diagram_preview,
    )


@router.get("/{design_id}/functional")
async def get_functional_preview(design_id: str):
    """Get the functional design preview."""
    cached = _design_cache.get(design_id)
    if not cached:
        raise HTTPException(status_code=404, detail=f"Design {design_id} not found")
    
    comp = cached["compilation"]
    return {
        "design_id": design_id,
        "preview": comp.get("functional_preview", ""),
        "schema": comp.get("functional_design", {}),
    }


@router.get("/{design_id}/technical")
async def get_technical_preview(design_id: str):
    """Get the technical design preview."""
    cached = _design_cache.get(design_id)
    if not cached:
        raise HTTPException(status_code=404, detail=f"Design {design_id} not found")
    
    comp = cached["compilation"]
    return {
        "design_id": design_id,
        "preview": comp.get("technical_preview", ""),
        "schema": comp.get("technical_design", {}),
    }


@router.get("/{design_id}/consistency", response_model=ConsistencyResponse)
async def get_consistency_report(design_id: str):
    """Get the design consistency validation report."""
    cached = _design_cache.get(design_id)
    if not cached:
        raise HTTPException(status_code=404, detail=f"Design {design_id} not found")
    
    comp = cached["compilation"]
    check = comp.get("design_consistency_check", {})
    
    return ConsistencyResponse(
        design_id=design_id,
        matches_input_documents=check.get("matches_input_documents", False),
        coverage_score=check.get("coverage_score", 0.0),
        assumptions_made=check.get("assumptions_made", []),
        warnings=check.get("warnings", []),
        orphaned_components=check.get("orphaned_components", []),
        missing_requirements=check.get("missing_requirements", []),
    )


@router.get("/{design_id}/schema")
async def get_design_schema(design_id: str):
    """Get the shared design schema (functional ↔ technical linkage)."""
    cached = _design_cache.get(design_id)
    if not cached:
        raise HTTPException(status_code=404, detail=f"Design {design_id} not found")
    
    comp = cached["compilation"]
    return {
        "design_id": design_id,
        "schema": comp.get("design_schema", {}),
    }


@router.get("/{design_id}/full")
async def get_full_compilation(design_id: str):
    """Get the complete design compilation output."""
    cached = _design_cache.get(design_id)
    if not cached:
        raise HTTPException(status_code=404, detail=f"Design {design_id} not found")
    
    return {
        "design_id": design_id,
        "compilation": cached["compilation"],
        "compiled_at": cached.get("compiled_at"),
        "project_name": cached.get("project_name"),
    }


@router.get("/list")
async def list_design_compilations():
    """List all cached design compilations."""
    return {
        "designs": [
            {
                "design_id": did,
                "project_name": data.get("project_name"),
                "compiled_at": data.get("compiled_at"),
            }
            for did, data in _design_cache.items()
        ]
    }
