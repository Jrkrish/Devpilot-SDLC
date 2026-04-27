"""
Design Consistency Checker

Validates internal consistency of the compiled design:
1. Requirement coverage — every requirement maps to at least one page/flow
2. Orphaned components — components not linked to any requirement
3. API alignment — every referenced API exists in the technical model
4. Entity alignment — every referenced entity exists in the data model
5. Role coverage — every role can access at least one page
6. Flow completeness — every flow references valid pages
"""

from typing import Any, Dict, List, Optional, Set
from loguru import logger

from src.dev_pilot.design.models import (
    DesignConsistencyCheck,
    DesignSchema,
    FunctionalDesignModel,
    TechnicalDesignModel,
)


class DesignConsistencyChecker:
    """
    Validates that functional and technical designs are
    internally consistent and trace back to input documents.
    """
    
    def validate(
        self,
        requirements: List[str],
        user_stories: Any,
        functional_model: FunctionalDesignModel,
        technical_model: TechnicalDesignModel,
        design_schema: DesignSchema,
    ) -> DesignConsistencyCheck:
        """
        Run all consistency checks.
        
        Returns:
            DesignConsistencyCheck with validation results
        """
        assumptions = []
        warnings = []
        orphaned = []
        missing_reqs = []
        
        arch = technical_model.architecture_model
        
        # ── 1. Requirement Coverage ──
        covered_reqs = self._get_covered_requirements(design_schema, requirements)
        for i, req in enumerate(requirements):
            req_id = f"REQ-{i+1}"
            if req_id not in covered_reqs:
                missing_reqs.append(f"{req_id}: {req[:80]}")
        
        # ── 2. User Story Coverage ──
        story_ids = self._extract_story_ids(user_stories)
        linked_stories: Set[str] = set()
        for page in functional_model.pages:
            linked_stories.update(page.linked_user_stories)
        for flow in functional_model.user_flows:
            linked_stories.update(flow.linked_user_stories)
        
        for sid in story_ids:
            if sid not in linked_stories:
                warnings.append(f"User story {sid} not linked to any page or flow")
        
        # ── 3. Orphaned Components ──
        all_page_ids = {p.id for p in functional_model.pages}
        all_comp_ids = set()
        linked_comp_ids = set()
        
        for page in functional_model.pages:
            for comp in page.components:
                all_comp_ids.add(comp.id)
                if page.linked_user_stories:
                    linked_comp_ids.add(comp.id)
        
        for comp_id in all_comp_ids - linked_comp_ids:
            # Components on pages without linked stories
            orphaned.append(comp_id)
        
        # ── 4. API Alignment ──
        referenced_apis = set()
        for page in functional_model.pages:
            for comp in page.components:
                for action in comp.actions:
                    if action.api_endpoint:
                        referenced_apis.add(action.api_endpoint)
                if comp.data_source:
                    referenced_apis.add(comp.data_source)
        
        defined_apis = set()
        for api in arch.api_specifications:
            defined_apis.add(f"{api.method} {api.path}")
            defined_apis.add(api.path)
        
        for ref_api in referenced_apis:
            # Check if any defined API partially matches
            matched = any(
                ref_api in dapi or dapi in ref_api
                for dapi in defined_apis
            )
            if not matched:
                warnings.append(f"Referenced API `{ref_api}` not found in technical specifications")
        
        # ── 5. Entity Alignment ──
        entity_names_lower = {e.name.lower() for e in arch.data_model}
        for page in functional_model.pages:
            for comp in page.components:
                if comp.data_source and "/api/" not in (comp.data_source or ""):
                    # Direct entity reference
                    ds_lower = comp.data_source.lower()
                    if ds_lower not in entity_names_lower:
                        warnings.append(
                            f"Component {comp.name} references data source `{comp.data_source}` "
                            f"which is not a known entity or API"
                        )
        
        # ── 6. Role-Page Consistency ──
        for role in functional_model.user_roles:
            if not role.accessible_pages and not role.permissions:
                warnings.append(f"Role `{role.name}` has no accessible pages or permissions")
        
        # ── 7. Flow-Page Consistency ──
        for flow in functional_model.user_flows:
            for step in flow.steps:
                if step.page_id and step.page_id not in all_page_ids:
                    # Could be a page ID or name
                    page_names_lower = {p.name.lower() for p in functional_model.pages}
                    if step.page_id.lower() not in page_names_lower:
                        warnings.append(
                            f"Flow `{flow.name}` step {step.step_number} references "
                            f"non-existent page `{step.page_id}`"
                        )
        
        # ── 8. Assumptions ──
        if not user_stories:
            assumptions.append("No user stories provided; design inferred from requirements only")
        if not arch.deployment_nodes:
            assumptions.append("No deployment topology specified; default cloud deployment assumed")
        if not arch.security.compliance:
            assumptions.append("No compliance requirements specified; basic OWASP assumed")
        
        # ── Calculate coverage score ──
        total_reqs = len(requirements) + len(story_ids)
        covered = (len(requirements) - len(missing_reqs)) + len(linked_stories & story_ids)
        coverage = (covered / total_reqs * 100) if total_reqs > 0 else 100.0
        
        matches = len(missing_reqs) == 0 and len(warnings) < 5
        
        return DesignConsistencyCheck(
            matches_input_documents=matches,
            assumptions_made=assumptions,
            warnings=warnings,
            coverage_score=round(coverage, 1),
            orphaned_components=orphaned,
            missing_requirements=missing_reqs,
        )
    
    def _get_covered_requirements(
        self, schema: DesignSchema, requirements: List[str]
    ) -> Set[str]:
        """Get set of requirement IDs covered by the design."""
        covered = set()
        for entry in schema.trace:
            if entry.source_type == "requirement":
                # Extract REQ-N from source_ref
                ref = entry.source_ref
                if ref.startswith("REQ-"):
                    req_id = ref.split(":")[0]
                    covered.add(req_id)
        return covered
    
    def _extract_story_ids(self, user_stories: Any) -> Set[str]:
        """Extract story IDs from various user story formats."""
        ids = set()
        if not user_stories:
            return ids
        
        if hasattr(user_stories, "user_stories"):
            for s in user_stories.user_stories:
                ids.add(f"US-{s.id}")
        elif isinstance(user_stories, list):
            for s in user_stories:
                if isinstance(s, dict):
                    sid = s.get("id", "")
                    ids.add(f"US-{sid}" if sid else "")
                elif hasattr(s, "id"):
                    ids.add(f"US-{s.id}")
        
        ids.discard("")
        return ids
