"""
Design Schema Builder

Builds the shared DesignSchema that links functional ↔ technical models:
- Entity → Page mapping (which pages use which data entities)
- Service → Page mapping (which pages call which services)
- API → Component mapping (which components call which endpoints)
- Full traceability from design elements to input requirements
"""

from typing import Any, Dict, List, Optional
from loguru import logger

from src.dev_pilot.design.models import (
    DesignSchema,
    DesignTraceEntry,
    FunctionalDesignModel,
    TechnicalDesignModel,
)


class DesignSchemaBuilder:
    """
    Builds the shared contract linking functional and technical designs.
    This ensures internal consistency and full traceability.
    """
    
    def build(
        self,
        project_name: str,
        functional_model: FunctionalDesignModel,
        technical_model: TechnicalDesignModel,
        requirements: List[str],
        user_stories: Any = None,
    ) -> DesignSchema:
        """
        Build the design schema from functional and technical models.
        
        Args:
            project_name: Project name
            functional_model: The functional design
            technical_model: The technical design
            requirements: Original requirements list
            user_stories: Original user stories
            
        Returns:
            DesignSchema with all mappings and traceability
        """
        arch = technical_model.architecture_model
        
        # 1. Entity → Page mapping
        entity_page_map = self._build_entity_page_map(functional_model, arch)
        
        # 2. Service → Page mapping
        service_page_map = self._build_service_page_map(functional_model, arch)
        
        # 3. API → Component mapping
        api_component_map = self._build_api_component_map(functional_model, arch)
        
        # 4. Traceability
        trace = self._build_trace(
            functional_model, technical_model, requirements, user_stories
        )
        
        return DesignSchema(
            project_name=project_name,
            entity_page_map=entity_page_map,
            service_page_map=service_page_map,
            api_component_map=api_component_map,
            trace=trace,
        )
    
    def _build_entity_page_map(
        self, func: FunctionalDesignModel, arch
    ) -> Dict[str, List[str]]:
        """Map data entities to pages that reference them."""
        entity_map: Dict[str, List[str]] = {}
        
        entity_names = {e.name.lower(): e.name for e in arch.data_model}
        
        for page in func.pages:
            page_text = (
                page.name.lower() + " " +
                page.description.lower() + " " +
                page.route.lower()
            )
            for comp in page.components:
                page_text += " " + comp.name.lower() + " " + comp.description.lower()
                if comp.data_source:
                    page_text += " " + comp.data_source.lower()
            
            for lower_name, original_name in entity_names.items():
                # Check if entity name appears in page context
                check_name = lower_name.replace("_", " ").replace("-", " ")
                singular = check_name.rstrip("s")  # naive singular
                
                if check_name in page_text or singular in page_text or lower_name in page_text:
                    entity_map.setdefault(original_name, [])
                    if page.id not in entity_map[original_name]:
                        entity_map[original_name].append(page.id)
        
        return entity_map
    
    def _build_service_page_map(
        self, func: FunctionalDesignModel, arch
    ) -> Dict[str, List[str]]:
        """Map services to pages that use them."""
        service_map: Dict[str, List[str]] = {}
        
        for page in func.pages:
            for comp in page.components:
                for action in comp.actions:
                    if action.api_endpoint:
                        # Find which service owns this endpoint
                        for svc in arch.services:
                            for ep in svc.api_endpoints:
                                if isinstance(ep, dict):
                                    ep_path = ep.get("path", "")
                                else:
                                    ep_path = str(ep)
                                
                                if ep_path and ep_path in action.api_endpoint:
                                    service_map.setdefault(svc.id, [])
                                    if page.id not in service_map[svc.id]:
                                        service_map[svc.id].append(page.id)
        
        return service_map
    
    def _build_api_component_map(
        self, func: FunctionalDesignModel, arch
    ) -> Dict[str, List[str]]:
        """Map API endpoints to components that call them."""
        api_map: Dict[str, List[str]] = {}
        
        for page in func.pages:
            for comp in page.components:
                for action in comp.actions:
                    if action.api_endpoint:
                        api_map.setdefault(action.api_endpoint, [])
                        if comp.id not in api_map[action.api_endpoint]:
                            api_map[action.api_endpoint].append(comp.id)
                
                if comp.data_source:
                    api_map.setdefault(comp.data_source, [])
                    if comp.id not in api_map[comp.data_source]:
                        api_map[comp.data_source].append(comp.id)
        
        return api_map
    
    def _build_trace(
        self,
        func: FunctionalDesignModel,
        tech: TechnicalDesignModel,
        requirements: List[str],
        user_stories: Any,
    ) -> List[DesignTraceEntry]:
        """Build full traceability from design elements to input sources."""
        trace = []
        arch = tech.architecture_model
        
        # Trace pages to user stories
        for page in func.pages:
            for story_id in page.linked_user_stories:
                trace.append(DesignTraceEntry(
                    element_type="page",
                    element_id=page.id,
                    element_name=page.name,
                    source_type="user_story",
                    source_ref=story_id,
                ))
        
        # Trace flows to user stories
        for flow in func.user_flows:
            for story_id in flow.linked_user_stories:
                trace.append(DesignTraceEntry(
                    element_type="flow",
                    element_id=flow.id,
                    element_name=flow.name,
                    source_type="user_story",
                    source_ref=story_id,
                ))
        
        # Trace services to requirements (best-effort matching)
        for svc in arch.services:
            desc_lower = svc.description.lower()
            for i, req in enumerate(requirements):
                req_lower = req.lower()
                # Check for keyword overlap
                req_words = set(req_lower.split())
                desc_words = set(desc_lower.split())
                overlap = req_words & desc_words - {"the", "a", "an", "is", "are", "can", "should", "must", "be", "to", "and", "or", "for", "in", "on", "with"}
                if len(overlap) >= 2:
                    trace.append(DesignTraceEntry(
                        element_type="service",
                        element_id=svc.id,
                        element_name=svc.name,
                        source_type="requirement",
                        source_ref=f"REQ-{i+1}: {req}",
                    ))
        
        # Trace entities to requirements
        for entity in arch.data_model:
            entity_lower = entity.name.lower().replace("_", " ")
            for i, req in enumerate(requirements):
                if entity_lower in req.lower() or entity_lower.rstrip("s") in req.lower():
                    trace.append(DesignTraceEntry(
                        element_type="entity",
                        element_id=entity.id,
                        element_name=entity.name,
                        source_type="requirement",
                        source_ref=f"REQ-{i+1}: {req}",
                    ))
        
        return trace
