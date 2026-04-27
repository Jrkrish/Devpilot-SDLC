"""
Design Preview Renderer

Renders the structured design models into preview-ready Markdown/HTML
that can be displayed to stakeholders without code execution.

Produces three independent previews:
1. Functional Design Preview (pages, components, flows as visual descriptions)
2. Technical Design Preview (architecture, APIs, data model as specs)
3. Diagram Gallery Preview (all Mermaid diagrams with titles)
"""

from typing import Any, Dict, List
from loguru import logger

from src.dev_pilot.design.models import (
    FunctionalDesignModel,
    TechnicalDesignModel,
    DiagramSet,
    PageDefinition,
    ComponentDefinition,
    UserFlowDefinition,
    ArchitectureModel,
    DataModelEntity,
    APIEndpoint,
)


class DesignPreviewRenderer:
    """
    Converts structured design models into human-readable,
    Markdown-formatted preview artifacts optimized for
    stakeholder review and HITL approval.
    """
    
    def render_functional(
        self,
        project_name: str,
        functional_model: FunctionalDesignModel,
    ) -> str:
        """Render functional design into preview Markdown."""
        sections = []
        
        # ── Header ──
        sections.append(f"# 🎨 Functional Design Preview: {project_name}\n")
        sections.append(f"> {functional_model.description}\n")
        sections.append("---\n")
        
        # ── 1. Navigation Structure ──
        sections.append("## 📱 Navigation Structure\n")
        nav = functional_model.navigation_structure
        if nav and nav.get("main_nav"):
            sections.append("| Icon | Label | Route | Roles |")
            sections.append("|------|-------|-------|-------|")
            for item in nav["main_nav"]:
                icon = item.get("icon", "")
                label = item.get("label", "")
                route = item.get("route", "")
                roles = ", ".join(item.get("roles", []))
                sections.append(f"| {icon} | {label} | `{route}` | {roles} |")
            sections.append("")
        
        # ── 2. User Roles ──
        if functional_model.user_roles:
            sections.append("## 👥 User Roles\n")
            for role in functional_model.user_roles:
                sections.append(f"### 🔹 {role.name}")
                sections.append(f"_{role.description}_\n")
                if role.permissions:
                    sections.append("**Permissions:** " + ", ".join(f"`{p}`" for p in role.permissions))
                sections.append("")
        
        # ── 3. Pages / Screens ──
        sections.append("## 📄 Pages & Screens\n")
        for i, page in enumerate(functional_model.pages, 1):
            sections.append(f"### {i}. {page.name}")
            sections.append(f"- **Route:** `{page.route}`")
            sections.append(f"- **Layout:** {page.layout}")
            sections.append(f"- **Auth Required:** {'✅ Yes' if page.required_auth else '❌ No'}")
            if page.required_roles:
                sections.append(f"- **Required Roles:** {', '.join(page.required_roles)}")
            if page.breadcrumb:
                sections.append(f"- **Breadcrumb:** {' → '.join(page.breadcrumb)}")
            if page.linked_user_stories:
                sections.append(f"- **Linked Stories:** {', '.join(page.linked_user_stories)}")
            sections.append(f"\n_{page.description}_\n")
            
            # Page states
            if page.states:
                sections.append("**Page States:**")
                for s in page.states:
                    cue = f" _{s.visual_cue}_" if s.visual_cue else ""
                    msg = f" — \"{s.message}\"" if s.message else ""
                    sections.append(f"- `{s.state_type.value}`: {s.description}{cue}{msg}")
                sections.append("")
            
            # Components
            if page.components:
                sections.append("**Components:**\n")
                for comp in page.components:
                    sections.append(self._render_component(comp))
            
            sections.append("---\n")
        
        # ── 4. User Flows ──
        if functional_model.user_flows:
            sections.append("## 🔄 User Flows\n")
            for flow in functional_model.user_flows:
                sections.append(self._render_flow(flow))
        
        # ── 5. Business Rules ──
        if functional_model.business_rules:
            sections.append("## 📐 Business Rules\n")
            sections.append("| # | Rule | Entity | Condition | Action |")
            sections.append("|---|------|--------|-----------|--------|")
            for rule in functional_model.business_rules:
                sections.append(
                    f"| {rule.priority} | **{rule.name}** | {rule.entity or '-'} | "
                    f"{rule.condition} | {rule.action} |"
                )
            sections.append("")
        
        # ── 6. Feature → Page Mapping ──
        if functional_model.feature_page_mapping:
            sections.append("## 🗺️ Feature → Page Mapping\n")
            sections.append("| Feature / Story | Pages |")
            sections.append("|-----------------|-------|")
            for feature, page_ids in functional_model.feature_page_mapping.items():
                page_names = []
                for pid in page_ids:
                    p = next((pg for pg in functional_model.pages if pg.id == pid), None)
                    page_names.append(p.name if p else pid)
                sections.append(f"| {feature} | {', '.join(page_names)} |")
            sections.append("")
        
        return "\n".join(sections)
    
    def render_technical(
        self,
        project_name: str,
        technical_model: TechnicalDesignModel,
    ) -> str:
        """Render technical design into preview Markdown."""
        arch = technical_model.architecture_model
        sections = []
        
        # ── Header ──
        sections.append(f"# ⚙️ Technical Design Preview: {project_name}\n")
        sections.append(f"> Architecture Style: **{arch.style}**\n")
        sections.append("---\n")
        
        # ── 1. Technology Stack ──
        if arch.tech_stack:
            sections.append("## 🛠️ Technology Stack\n")
            sections.append("| Technology | Category | Version | Justification |")
            sections.append("|-----------|----------|---------|---------------|")
            for ts in arch.tech_stack:
                sections.append(
                    f"| **{ts.name}** | {ts.category} | {ts.version or '-'} | {ts.justification} |"
                )
            sections.append("")
        
        # ── 2. Services ──
        if arch.services:
            sections.append("## 🏗️ Services Architecture\n")
            for svc in arch.services:
                sections.append(f"### 📦 {svc.name}")
                sections.append(f"- **Type:** {svc.service_type.value}")
                sections.append(f"- **Technology:** {svc.technology}")
                if svc.port:
                    sections.append(f"- **Port:** {svc.port}")
                if svc.scaling_strategy:
                    sections.append(f"- **Scaling:** {svc.scaling_strategy}")
                if svc.responsibilities:
                    sections.append(f"- **Responsibilities:**")
                    for r in svc.responsibilities:
                        sections.append(f"  - {r}")
                if svc.dependencies:
                    sections.append(f"- **Depends on:** {', '.join(svc.dependencies)}")
                sections.append("")
        
        # ── 3. Service Connections ──
        if arch.connections:
            sections.append("## 🔗 Service Connections\n")
            sections.append("| Source | Target | Type | Protocol | Async | Format |")
            sections.append("|--------|--------|------|----------|-------|--------|")
            for conn in arch.connections:
                src_name = next((s.name for s in arch.services if s.id == conn.source_id), conn.source_id)
                tgt_name = next((s.name for s in arch.services if s.id == conn.target_id), conn.target_id)
                sections.append(
                    f"| {src_name} | {tgt_name} | {conn.communication_type.value} | "
                    f"{conn.protocol} | {'✅' if conn.is_async else '❌'} | {conn.data_format} |"
                )
            sections.append("")
        
        # ── 4. Data Model ──
        if arch.data_model:
            sections.append("## 🗄️ Data Model\n")
            for entity in arch.data_model:
                sections.append(f"### 📊 `{entity.name}`")
                if entity.description:
                    sections.append(f"_{entity.description}_\n")
                
                sections.append("| Column | Type | PK | FK | Nullable | Unique | Default | Description |")
                sections.append("|--------|------|----|----|----------|--------|---------|-------------|")
                for col in entity.columns:
                    pk = "🔑" if col.primary_key else ""
                    fk = f"→ {col.foreign_key}" if col.foreign_key else ""
                    nullable = "✅" if col.nullable else "❌"
                    unique = "✅" if col.unique else ""
                    default = col.default or "-"
                    sections.append(
                        f"| `{col.name}` | {col.data_type} | {pk} | {fk} | "
                        f"{nullable} | {unique} | {default} | {col.description} |"
                    )
                
                if entity.indexes:
                    sections.append(f"\n**Indexes:** " + ", ".join(
                        f"`{idx.get('name', 'idx')}`" for idx in entity.indexes
                    ))
                sections.append("")
        
        # ── 5. API Specifications ──
        if arch.api_specifications:
            sections.append("## 🌐 API Specifications\n")
            for api in arch.api_specifications:
                method_color = {"GET": "🟢", "POST": "🟡", "PUT": "🔵", "PATCH": "🟠", "DELETE": "🔴"
                                }.get(api.method, "⚪")
                sections.append(f"### {method_color} `{api.method} {api.path}`")
                sections.append(f"_{api.description}_\n")
                
                if api.tags:
                    sections.append(f"**Tags:** {', '.join(f'`{t}`' for t in api.tags)}")
                sections.append(f"**Auth Required:** {'✅' if api.auth_required else '❌'}")
                if api.rate_limit:
                    sections.append(f"**Rate Limit:** {api.rate_limit}")
                
                if api.request_body:
                    sections.append("\n**Request Body:**")
                    sections.append("```json")
                    import json
                    sections.append(json.dumps(api.request_body, indent=2))
                    sections.append("```")
                
                if api.response_body:
                    sections.append("\n**Response Body:**")
                    sections.append("```json")
                    sections.append(json.dumps(api.response_body, indent=2))
                    sections.append("```")
                
                if api.status_codes:
                    sections.append("\n**Status Codes:**")
                    for code, desc in api.status_codes.items():
                        sections.append(f"- `{code}`: {desc}")
                
                sections.append("")
        
        # ── 6. Security ──
        sections.append("## 🔐 Security Configuration\n")
        sec = arch.security
        sections.append(f"- **Authentication:** {sec.auth_method}")
        sections.append(f"- **Encryption:** {sec.encryption}")
        sections.append(f"- **TLS:** {sec.tls_version}")
        if sec.compliance:
            sections.append(f"- **Compliance:** {', '.join(sec.compliance)}")
        if sec.data_protection:
            sections.append(f"- **Data Protection:**")
            for dp in sec.data_protection:
                sections.append(f"  - {dp}")
        sections.append("")
        
        # ── 7. Deployment ──
        if arch.deployment_nodes:
            sections.append("## 🚀 Deployment Topology\n")
            for node in arch.deployment_nodes:
                sections.append(f"### 📍 {node.name}")
                sections.append(f"- **Type:** {node.node_type}")
                if node.cloud_provider:
                    sections.append(f"- **Provider:** {node.cloud_provider}")
                if node.region:
                    sections.append(f"- **Region:** {node.region}")
                sections.append(f"- **Replicas:** {node.replicas}")
                if node.resources:
                    sections.append(f"- **Resources:** {', '.join(f'{k}: {v}' for k, v in node.resources.items())}")
                sections.append("")
        
        # ── 8. Environments ──
        sections.append(f"## 🌍 Environments: {', '.join(arch.environments)}\n")
        
        return "\n".join(sections)
    
    def render_diagrams(self, diagrams: DiagramSet) -> str:
        """Render diagram gallery as Markdown with Mermaid blocks."""
        sections = []
        sections.append("# 📊 Design Diagrams Gallery\n")
        
        diagram_items = [
            ("System Context", diagrams.system_context, "Shows the system and its external interactions"),
            ("Application Architecture", diagrams.application_architecture, "Service topology and layers"),
            ("Data Model (ER)", diagrams.data_model, "Entity relationships and database structure"),
            ("Data Flow", diagrams.data_flow, "How data moves through the system"),
            ("Interaction Flow", diagrams.interaction_flow, "Sequence diagram of primary user flow"),
            ("Deployment Architecture", diagrams.deployment_architecture, "Infrastructure and deployment topology"),
            ("User Journey", diagrams.user_journey, "User experience journey map"),
            ("State Machine", diagrams.state_machine, "Application state transitions"),
        ]
        
        for title, content, desc in diagram_items:
            if content and content.strip():
                sections.append(f"## {title}")
                sections.append(f"_{desc}_\n")
                sections.append("```mermaid")
                sections.append(content)
                sections.append("```\n")
        
        return "\n".join(sections)
    
    # ── COMPONENT RENDERING ──
    
    def _render_component(self, comp: ComponentDefinition) -> str:
        """Render a single component as Markdown."""
        lines = []
        lines.append(f"#### 🧩 {comp.name} `[{comp.component_type.value}]`")
        if comp.description:
            lines.append(f"_{comp.description}_\n")
        
        # Fields
        if comp.fields:
            lines.append("| Field | Label | Type | Required | Validation |")
            lines.append("|-------|-------|------|----------|------------|")
            for f in comp.fields:
                req = "✅" if f.required else "❌"
                val = ", ".join(f.validation_rules) if f.validation_rules else "-"
                lines.append(f"| `{f.name}` | {f.label} | {f.field_type} | {req} | {val} |")
            lines.append("")
        
        # Actions
        if comp.actions:
            lines.append("**Actions:**")
            for a in comp.actions:
                target = f" → `{a.target_page}`" if a.target_page else ""
                api = f" | API: `{a.api_endpoint}`" if a.api_endpoint else ""
                confirm = " ⚠️ Confirmation required" if a.confirmation_required else ""
                lines.append(f"- 🔘 **{a.label}** [{a.action_type.value}]{target}{api}{confirm}")
            lines.append("")
        
        # States
        if comp.states:
            lines.append("**States:**")
            for s in comp.states:
                cue = f" ({s.visual_cue})" if s.visual_cue else ""
                lines.append(f"- `{s.state_type.value}`: {s.description}{cue}")
            lines.append("")
        
        return "\n".join(lines)
    
    def _render_flow(self, flow: UserFlowDefinition) -> str:
        """Render a user flow as Markdown."""
        lines = []
        path_badge = "✅ Happy Path" if flow.happy_path else "⚠️ Alternative Path"
        lines.append(f"### 🔀 {flow.name} `{path_badge}`")
        lines.append(f"**Actor:** {flow.actor}")
        if flow.description:
            lines.append(f"\n_{flow.description}_\n")
        
        if flow.preconditions:
            lines.append("**Preconditions:**")
            for pc in flow.preconditions:
                lines.append(f"- {pc}")
            lines.append("")
        
        if flow.steps:
            lines.append("**Steps:**")
            lines.append("| # | Page | Action | Expected Result | Alternatives |")
            lines.append("|---|------|--------|-----------------|--------------|")
            for step in flow.steps:
                alts = ", ".join(step.alternative_paths) if step.alternative_paths else "-"
                lines.append(
                    f"| {step.step_number} | {step.page_id} | "
                    f"{step.action or '-'} | {step.expected_result or '-'} | {alts} |"
                )
            lines.append("")
        
        if flow.postconditions:
            lines.append("**Postconditions:**")
            for pc in flow.postconditions:
                lines.append(f"- {pc}")
            lines.append("")
        
        if flow.linked_user_stories:
            lines.append(f"**Linked Stories:** {', '.join(flow.linked_user_stories)}\n")
        
        lines.append("---\n")
        return "\n".join(lines)
