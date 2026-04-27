"""
Functional Design Engine

Generates the complete Functional Design Model from input context.
This engine focuses on WHAT USERS SEE AND EXPERIENCE:
- Pages / screens
- UI components
- User flows
- Interactions
- States (loading, success, error)
- User roles & permissions
- Business rules
"""

import json
import re
from typing import Any, Dict, List, Optional
from loguru import logger

from src.dev_pilot.design.models import (
    FunctionalDesignModel,
    PageDefinition,
    ComponentDefinition,
    ComponentType,
    UserFlowDefinition,
    UserFlowStep,
    UserRoleDefinition,
    BusinessRule,
    FieldDefinition,
    ActionDefinition,
    InteractionType,
    StateDefinition,
    StateType,
)


class FunctionalDesignEngine:
    """
    Generates a structured Functional Design Model using LLM.
    
    The engine sends a carefully crafted prompt that forces the LLM
    to output a JSON structure matching our Pydantic models, then
    parses and validates the result.
    """
    
    def __init__(self, llm: Any):
        self.llm = llm
    
    async def generate(
        self,
        project_name: str,
        input_context: Dict[str, Any],
        existing_model: Optional[FunctionalDesignModel] = None,
    ) -> FunctionalDesignModel:
        """
        Generate the complete functional design model.
        
        Args:
            project_name: Project name
            input_context: Unified input context from compiler
            existing_model: Previous model for refinement
            
        Returns:
            FunctionalDesignModel with all pages, components, flows, roles, rules
        """
        prompt = self._build_prompt(project_name, input_context, existing_model)
        
        try:
            response = self.llm.invoke(prompt)
            raw = response.content if hasattr(response, 'content') else str(response)
            model = self._parse_response(raw)
            logger.info(f"Functional design generated: {len(model.pages)} pages")
            return model
        except Exception as e:
            logger.error(f"Functional design generation failed: {e}")
            # Return conservative fallback
            return self._generate_fallback(project_name, input_context)
    
    def _build_prompt(
        self,
        project_name: str,
        ctx: Dict[str, Any],
        existing: Optional[FunctionalDesignModel],
    ) -> str:
        """Build the LLM prompt for functional design extraction."""
        
        feedback_section = ""
        if ctx.get("feedback"):
            feedback_section = f"\n**FEEDBACK TO INCORPORATE:**\n{ctx['feedback']}\n"
        if ctx.get("review_comments"):
            feedback_section += f"\n**REVIEW COMMENTS:**\n{ctx['review_comments']}\n"
        
        existing_section = ""
        if existing:
            existing_section = f"""
**EXISTING DESIGN (refine, do not replace arbitrarily):**
Pages: {[p.name for p in existing.pages]}
Flows: {[f.name for f in existing.user_flows]}
Roles: {[r.name for r in existing.user_roles]}
"""
        
        srs_section = ""
        if ctx.get("srs_document"):
            srs_section = f"\n**SRS DOCUMENT:**\n{ctx['srs_document'][:3000]}\n"
        
        hld_section = ""
        if ctx.get("hld_document"):
            hld_section = f"\n**HLD DOCUMENT:**\n{ctx['hld_document'][:2000]}\n"
        
        return f"""You are a Senior UI/UX Architect. Analyze the following inputs and generate a COMPLETE Functional Design Model as a JSON object.

**PROJECT:** {project_name}

**REQUIREMENTS:**
{ctx.get('requirements_text', 'No requirements provided')}

**USER STORIES:**
{ctx.get('user_stories_text', 'No user stories provided')}
{srs_section}{hld_section}{feedback_section}{existing_section}

**CRITICAL RULES:**
1. Design EVERY page/screen the application needs
2. Define EVERY UI component with fields, actions, and states
3. Map EVERY user story to at least one page
4. Define ALL user roles with permissions
5. Define ALL user flows (happy path + error paths)
6. Include loading, success, error, and empty states for ALL interactive components
7. Do NOT invent features not in the requirements
8. Do NOT omit any requirement
9. Use realistic route patterns (e.g., /dashboard, /users/:id/edit)
10. Each component must have a valid component_type from: form, table, card, modal, navigation, dashboard, chart, list, detail_view, search, notification, file_upload, authentication, sidebar, header, footer, wizard, timeline, kanban, calendar, custom

**OUTPUT FORMAT — Return ONLY valid JSON matching this structure:**
```json
{{
  "description": "High-level functional description of {project_name}",
  "pages": [
    {{
      "id": "page-001",
      "name": "Dashboard",
      "route": "/dashboard",
      "description": "Main dashboard showing overview metrics",
      "layout": "dashboard",
      "required_auth": true,
      "required_roles": ["admin", "user"],
      "breadcrumb": ["Home", "Dashboard"],
      "linked_user_stories": ["US-1"],
      "components": [
        {{
          "id": "comp-001",
          "name": "MetricsGrid",
          "component_type": "dashboard",
          "description": "Shows key performance metrics",
          "fields": [
            {{"name": "total_users", "label": "Total Users", "field_type": "number", "required": false, "validation_rules": []}}
          ],
          "actions": [
            {{"label": "Refresh", "action_type": "read", "target_page": null, "api_endpoint": "GET /api/metrics", "confirmation_required": false, "permissions": ["view_dashboard"]}}
          ],
          "states": [
            {{"state_type": "loading", "description": "Fetching metrics data", "visual_cue": "skeleton_loader", "message": null, "transitions_to": ["success", "error"]}},
            {{"state_type": "success", "description": "Metrics displayed", "visual_cue": null, "message": null, "transitions_to": ["loading"]}},
            {{"state_type": "error", "description": "Failed to load metrics", "visual_cue": "error_banner", "message": "Unable to load dashboard data. Please try again.", "transitions_to": ["loading"]}}
          ],
          "data_source": "GET /api/metrics",
          "permissions": ["view_dashboard"],
          "props": {{}},
          "children": []
        }}
      ],
      "states": [
        {{"state_type": "loading", "description": "Page loading", "visual_cue": "page_skeleton", "message": null, "transitions_to": ["success", "error"]}},
        {{"state_type": "success", "description": "Page loaded", "visual_cue": null, "message": null, "transitions_to": []}},
        {{"state_type": "error", "description": "Page failed to load", "visual_cue": "error_page", "message": "Something went wrong", "transitions_to": ["loading"]}}
      ]
    }}
  ],
  "components": [],
  "user_flows": [
    {{
      "id": "flow-001",
      "name": "User Registration Flow",
      "description": "New user creates an account",
      "actor": "anonymous",
      "preconditions": ["User is not logged in"],
      "steps": [
        {{"step_number": 1, "page_id": "page-register", "description": "User fills registration form", "action": "submit", "expected_result": "Form validated", "alternative_paths": ["Validation error shown"]}},
        {{"step_number": 2, "page_id": "page-verify", "description": "User verifies email", "action": "navigate", "expected_result": "Account activated", "alternative_paths": ["Resend verification"]}}
      ],
      "postconditions": ["User account created", "User redirected to dashboard"],
      "linked_user_stories": ["US-1"],
      "happy_path": true
    }}
  ],
  "user_roles": [
    {{
      "id": "role-admin",
      "name": "Admin",
      "description": "Full system access",
      "permissions": ["manage_users", "view_dashboard", "manage_settings"],
      "accessible_pages": ["page-001", "page-admin"]
    }}
  ],
  "business_rules": [
    {{
      "id": "rule-001",
      "name": "Password Complexity",
      "description": "Password must meet security requirements",
      "entity": "User",
      "condition": "User creates or updates password",
      "action": "Validate password has min 8 chars, 1 uppercase, 1 number, 1 special char",
      "priority": 1
    }}
  ],
  "feature_page_mapping": {{
    "US-1": ["page-001", "page-register"]
  }},
  "navigation_structure": {{
    "main_nav": [
      {{"label": "Dashboard", "route": "/dashboard", "icon": "home", "roles": ["admin", "user"]}},
      {{"label": "Settings", "route": "/settings", "icon": "gear", "roles": ["admin"]}}
    ]
  }}
}}
```

**RETURN ONLY THE JSON. No explanation. No markdown fences. No commentary.**"""
    
    def _parse_response(self, raw: str) -> FunctionalDesignModel:
        """Parse LLM response into FunctionalDesignModel."""
        # Extract JSON from potential markdown fences
        json_str = self._extract_json(raw)
        data = json.loads(json_str)
        
        # Build pages
        pages = []
        for p in data.get("pages", []):
            components = []
            for c in p.get("components", []):
                fields = [FieldDefinition(**f) for f in c.get("fields", [])]
                actions = [
                    ActionDefinition(
                        label=a["label"],
                        action_type=self._safe_interaction_type(a.get("action_type", "read")),
                        target_page=a.get("target_page"),
                        api_endpoint=a.get("api_endpoint"),
                        confirmation_required=a.get("confirmation_required", False),
                        permissions=a.get("permissions", []),
                    )
                    for a in c.get("actions", [])
                ]
                states = [
                    StateDefinition(
                        state_type=self._safe_state_type(s.get("state_type", "loading")),
                        description=s.get("description", ""),
                        visual_cue=s.get("visual_cue"),
                        message=s.get("message"),
                        transitions_to=s.get("transitions_to", []),
                    )
                    for s in c.get("states", [])
                ]
                components.append(ComponentDefinition(
                    id=c.get("id", ""),
                    name=c.get("name", ""),
                    component_type=self._safe_component_type(c.get("component_type", "custom")),
                    description=c.get("description", ""),
                    fields=fields,
                    actions=actions,
                    states=states,
                    data_source=c.get("data_source"),
                    permissions=c.get("permissions", []),
                    props=c.get("props", {}),
                    children=c.get("children", []),
                ))
            
            page_states = [
                StateDefinition(
                    state_type=self._safe_state_type(s.get("state_type", "loading")),
                    description=s.get("description", ""),
                    visual_cue=s.get("visual_cue"),
                    message=s.get("message"),
                    transitions_to=s.get("transitions_to", []),
                )
                for s in p.get("states", [])
            ]
            
            pages.append(PageDefinition(
                id=p.get("id", ""),
                name=p.get("name", ""),
                route=p.get("route", "/"),
                description=p.get("description", ""),
                layout=p.get("layout", "default"),
                components=components,
                required_auth=p.get("required_auth", True),
                required_roles=p.get("required_roles", []),
                states=page_states,
                seo_title=p.get("seo_title"),
                breadcrumb=p.get("breadcrumb", []),
                linked_user_stories=p.get("linked_user_stories", []),
            ))
        
        # Build user flows
        user_flows = []
        for f in data.get("user_flows", []):
            steps = [UserFlowStep(**s) for s in f.get("steps", [])]
            user_flows.append(UserFlowDefinition(
                id=f.get("id", ""),
                name=f.get("name", ""),
                description=f.get("description", ""),
                actor=f.get("actor", "user"),
                preconditions=f.get("preconditions", []),
                steps=steps,
                postconditions=f.get("postconditions", []),
                linked_user_stories=f.get("linked_user_stories", []),
                happy_path=f.get("happy_path", True),
            ))
        
        # Build roles
        user_roles = [
            UserRoleDefinition(**r) for r in data.get("user_roles", [])
        ]
        
        # Build rules
        business_rules = [
            BusinessRule(**br) for br in data.get("business_rules", [])
        ]
        
        # Shared components
        shared_components = []
        for c in data.get("components", []):
            shared_components.append(ComponentDefinition(
                id=c.get("id", ""),
                name=c.get("name", ""),
                component_type=self._safe_component_type(c.get("component_type", "custom")),
                description=c.get("description", ""),
            ))
        
        return FunctionalDesignModel(
            description=data.get("description", ""),
            pages=pages,
            components=shared_components,
            user_flows=user_flows,
            user_roles=user_roles,
            business_rules=business_rules,
            feature_page_mapping=data.get("feature_page_mapping", {}),
            navigation_structure=data.get("navigation_structure", {}),
        )
    
    def _extract_json(self, text: str) -> str:
        """Extract JSON from LLM response that might include markdown fences."""
        # Try to find JSON in code fences
        patterns = [
            r'```json\s*\n(.*?)\n\s*```',
            r'```\s*\n(.*?)\n\s*```',
            r'\{.*\}',
        ]
        for pattern in patterns[:2]:
            match = re.search(pattern, text, re.DOTALL)
            if match:
                return match.group(1).strip()
        
        # Try to find raw JSON object
        start = text.find('{')
        end = text.rfind('}')
        if start != -1 and end != -1 and end > start:
            return text[start:end + 1]
        
        raise ValueError(f"Could not extract JSON from LLM response: {text[:200]}...")
    
    def _safe_component_type(self, val: str) -> ComponentType:
        """Safely convert string to ComponentType enum."""
        try:
            return ComponentType(val.lower().replace(" ", "_").replace("-", "_"))
        except (ValueError, KeyError):
            return ComponentType.CUSTOM
    
    def _safe_interaction_type(self, val: str) -> InteractionType:
        """Safely convert string to InteractionType enum."""
        try:
            return InteractionType(val.lower().replace(" ", "_").replace("-", "_"))
        except (ValueError, KeyError):
            return InteractionType.READ
    
    def _safe_state_type(self, val: str) -> StateType:
        """Safely convert string to StateType enum."""
        try:
            return StateType(val.lower().replace(" ", "_").replace("-", "_"))
        except (ValueError, KeyError):
            return StateType.LOADING
    
    def _generate_fallback(
        self, project_name: str, ctx: Dict[str, Any]
    ) -> FunctionalDesignModel:
        """Generate a minimal fallback model from requirements."""
        logger.warning("Using fallback functional design generation")
        
        # Create basic pages from requirements
        pages = [
            PageDefinition(
                id="page-home",
                name="Home / Dashboard",
                route="/",
                description=f"Main landing page for {project_name}",
                layout="dashboard",
                components=[
                    ComponentDefinition(
                        name="WelcomeCard",
                        component_type=ComponentType.CARD,
                        description="Welcome message and quick actions",
                    )
                ],
                states=[
                    StateDefinition(state_type=StateType.LOADING, description="Page loading"),
                    StateDefinition(state_type=StateType.SUCCESS, description="Page loaded"),
                    StateDefinition(state_type=StateType.ERROR, description="Load failed"),
                ],
            ),
            PageDefinition(
                id="page-login",
                name="Login",
                route="/login",
                description="User authentication",
                required_auth=False,
                components=[
                    ComponentDefinition(
                        name="LoginForm",
                        component_type=ComponentType.AUTH,
                        description="Email + password login form",
                    )
                ],
            ),
        ]
        
        return FunctionalDesignModel(
            description=f"Functional design for {project_name} [FALLBACK - LLM generation failed]",
            pages=pages,
            user_roles=[
                UserRoleDefinition(name="Admin", description="Full access"),
                UserRoleDefinition(name="User", description="Standard access"),
            ],
        )
