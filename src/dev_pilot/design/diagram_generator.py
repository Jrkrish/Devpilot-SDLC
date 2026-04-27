"""
Diagram Generator

Generates all Mermaid-compatible diagrams from the design models:
1. System Context Diagram
2. Application Architecture Diagram
3. Data Model (ER Diagram)
4. Data Flow Diagram
5. Interaction / Sequence Flow
6. Deployment Architecture
7. User Journey Diagram
8. State Machine Diagram

All outputs are valid Mermaid syntax ready for rendering.
"""

from typing import Any, Dict, List, Optional
from loguru import logger

from src.dev_pilot.design.models import (
    FunctionalDesignModel,
    TechnicalDesignModel,
    DiagramSet,
    ServiceType,
)


class DiagramGenerator:
    """
    Generates Mermaid-compatible diagram definitions.
    
    Uses a hybrid approach:
    - Deterministic generation from structured models (preferred)
    - LLM-assisted generation for complex interaction flows
    """
    
    def __init__(self, llm: Any):
        self.llm = llm
    
    async def generate_all(
        self,
        project_name: str,
        functional_model: FunctionalDesignModel,
        technical_model: TechnicalDesignModel,
    ) -> DiagramSet:
        """Generate all diagrams."""
        arch = technical_model.architecture_model
        
        system_context = self._generate_system_context(project_name, arch)
        app_architecture = self._generate_app_architecture(project_name, arch)
        data_model = self._generate_er_diagram(arch)
        data_flow = self._generate_data_flow(arch)
        deployment = self._generate_deployment(arch)
        user_journey = self._generate_user_journey(functional_model)
        state_machine = self._generate_state_machine(functional_model)
        
        # Interaction flow uses LLM for richer sequence diagrams
        interaction_flow = await self._generate_interaction_flow(
            project_name, functional_model, technical_model
        )
        
        return DiagramSet(
            system_context=system_context,
            application_architecture=app_architecture,
            data_model=data_model,
            data_flow=data_flow,
            interaction_flow=interaction_flow,
            deployment_architecture=deployment,
            user_journey=user_journey,
            state_machine=state_machine,
        )
    
    # ────────────────────────────────────────────
    # 1. SYSTEM CONTEXT (C4-style)
    # ────────────────────────────────────────────
    def _generate_system_context(self, project_name: str, arch) -> str:
        """C4 System Context — shows external actors and the system boundary."""
        lines = ["graph TB"]
        
        # External actors
        lines.append(f'    User["👤 User"]')
        lines.append(f'    Admin["👑 Admin"]')
        
        # System boundary
        safe_name = project_name.replace('"', "'")
        lines.append(f'    subgraph System["{safe_name}"]')
        lines.append(f'        direction TB')
        
        for svc in arch.services:
            icon = self._service_icon(svc.service_type)
            safe_svc_name = svc.name.replace('"', "'")
            lines.append(f'        {svc.id}["{icon} {safe_svc_name}"]')
        
        lines.append('    end')
        
        # External integrations
        externals = [s for s in arch.services if s.service_type == ServiceType.EXTERNAL]
        for ext in externals:
            safe_ext = ext.name.replace('"', "'")
            lines.append(f'    {ext.id}_ext["🌐 {safe_ext}"]')
        
        # Connections
        api_gateways = [s for s in arch.services if s.service_type == ServiceType.API_GATEWAY]
        web_servers = [s for s in arch.services if s.service_type == ServiceType.WEB_SERVER]
        entry_points = api_gateways or web_servers or (arch.services[:1] if arch.services else [])
        
        for ep in entry_points:
            lines.append(f'    User -->|"HTTP/HTTPS"| {ep.id}')
            lines.append(f'    Admin -->|"HTTP/HTTPS"| {ep.id}')
        
        # Inter-service connections
        for conn in arch.connections:
            lines.append(f'    {conn.source_id} -->|"{conn.communication_type.value}"| {conn.target_id}')
        
        # Styling
        lines.append('')
        lines.append('    classDef userStyle fill:#4CAF50,stroke:#333,color:#fff')
        lines.append('    classDef systemStyle fill:#2196F3,stroke:#333,color:#fff')
        lines.append('    class User,Admin userStyle')
        for svc in arch.services:
            lines.append(f'    class {svc.id} systemStyle')
        
        return "\n".join(lines)
    
    # ────────────────────────────────────────────
    # 2. APPLICATION ARCHITECTURE
    # ────────────────────────────────────────────
    def _generate_app_architecture(self, project_name: str, arch) -> str:
        """Service architecture — layered view."""
        lines = ["graph LR"]
        
        # Group by type
        type_groups = {}
        for svc in arch.services:
            group = self._tier_label(svc.service_type)
            type_groups.setdefault(group, []).append(svc)
        
        tier_order = ["Presentation", "API Layer", "Application", "Data", "Infrastructure", "External"]
        
        for tier in tier_order:
            svcs = type_groups.get(tier, [])
            if not svcs:
                continue
            lines.append(f'    subgraph {tier.replace(" ", "_")}["{tier}"]')
            for svc in svcs:
                icon = self._service_icon(svc.service_type)
                safe_name = svc.name.replace('"', "'")
                tech = f"\\n{svc.technology}" if svc.technology else ""
                lines.append(f'        {svc.id}["{icon} {safe_name}{tech}"]')
            lines.append('    end')
        
        # Connections
        for conn in arch.connections:
            style = "-.->" if conn.is_async else "-->"
            label = conn.description or conn.communication_type.value
            safe_label = label.replace('"', "'")
            lines.append(f'    {conn.source_id} {style}|"{safe_label}"| {conn.target_id}')
        
        return "\n".join(lines)
    
    # ────────────────────────────────────────────
    # 3. DATA MODEL (ER Diagram)
    # ────────────────────────────────────────────
    def _generate_er_diagram(self, arch) -> str:
        """Entity-Relationship diagram."""
        if not arch.data_model:
            return "erDiagram\n    SYSTEM {\n        string note \"No data model defined\"\n    }"
        
        lines = ["erDiagram"]
        
        for entity in arch.data_model:
            safe_name = entity.name.replace(" ", "_").replace("-", "_")
            lines.append(f'    {safe_name} {{')
            for col in entity.columns:
                pk = "PK" if col.primary_key else ("FK" if col.foreign_key else "")
                dtype = col.data_type.replace("(", "_").replace(")", "").replace(",", "")
                safe_col = col.name.replace(" ", "_")
                comment = f' "{col.description}"' if col.description else ""
                lines.append(f'        {dtype} {safe_col} {pk}{comment}')
            lines.append('    }')
        
        # Relationships
        for entity in arch.data_model:
            safe_name = entity.name.replace(" ", "_").replace("-", "_")
            for rel in entity.relationships:
                target = rel.get("target", "").replace(" ", "_").replace("-", "_")
                rel_type = rel.get("type", "one-to-many")
                
                if not target:
                    continue
                
                if "many-to-many" in rel_type:
                    lines.append(f'    {safe_name} }}|--|{{ {target} : "{rel_type}"')
                elif "one-to-one" in rel_type:
                    lines.append(f'    {safe_name} ||--|| {target} : "{rel_type}"')
                else:  # one-to-many
                    lines.append(f'    {safe_name} ||--o{{ {target} : "{rel_type}"')
        
        return "\n".join(lines)
    
    # ────────────────────────────────────────────
    # 4. DATA FLOW
    # ────────────────────────────────────────────
    def _generate_data_flow(self, arch) -> str:
        """Data flow diagram showing how data moves through the system."""
        lines = ["graph LR"]
        
        lines.append('    Client["🌐 Client"]')
        
        for svc in arch.services:
            icon = self._service_icon(svc.service_type)
            safe_name = svc.name.replace('"', "'")
            lines.append(f'    {svc.id}(("{icon} {safe_name}"))')
        
        # Data flows via connections
        for conn in arch.connections:
            fmt = conn.data_format or "data"
            safe_fmt = fmt.replace('"', "'")
            arrow = "-.->|" if conn.is_async else "-->|"
            lines.append(f'    {conn.source_id} {arrow}"{safe_fmt}"| {conn.target_id}')
        
        # Client to entry points
        api_gateways = [s for s in arch.services if s.service_type in (ServiceType.API_GATEWAY, ServiceType.WEB_SERVER)]
        for gw in (api_gateways or arch.services[:1]):
            lines.append(f'    Client -->|"Request"| {gw.id}')
            lines.append(f'    {gw.id} -->|"Response"| Client')
        
        return "\n".join(lines)
    
    # ────────────────────────────────────────────
    # 5. INTERACTION FLOW (Sequence Diagram)
    # ────────────────────────────────────────────
    async def _generate_interaction_flow(
        self, project_name: str, func: FunctionalDesignModel, tech: TechnicalDesignModel
    ) -> str:
        """Generate sequence diagram for primary user flow."""
        if not func.user_flows:
            return "sequenceDiagram\n    Note over User: No user flows defined"
        
        # Pick the most important flow (first happy path)
        primary_flow = next((f for f in func.user_flows if f.happy_path), func.user_flows[0])
        
        services = tech.architecture_model.services
        service_names = [s.name for s in services[:5]]
        
        prompt = f"""Generate a Mermaid sequence diagram for the following user flow.

**Flow:** {primary_flow.name}
**Actor:** {primary_flow.actor}
**Steps:**
{chr(10).join(f"{s.step_number}. {s.description}" for s in primary_flow.steps)}

**Available services:** {', '.join(service_names)}

Rules:
- Use ONLY valid Mermaid sequenceDiagram syntax
- Include participants: {primary_flow.actor}, {', '.join(service_names[:3])}
- Show request and response arrows
- Include alt/opt blocks for error handling
- Do NOT include ```mermaid fences
- Start with 'sequenceDiagram' on the first line

Return ONLY the Mermaid diagram code."""
        
        try:
            response = self.llm.invoke(prompt)
            raw = response.content if hasattr(response, 'content') else str(response)
            # Clean up
            diagram = raw.strip()
            if diagram.startswith("```"):
                lines = diagram.split("\n")
                diagram = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
            if not diagram.startswith("sequenceDiagram"):
                diagram = "sequenceDiagram\n" + diagram
            return diagram
        except Exception as e:
            logger.error(f"Interaction flow diagram generation failed: {e}")
            return self._fallback_sequence(primary_flow, service_names)
    
    def _fallback_sequence(self, flow, service_names: List[str]) -> str:
        """Fallback sequence diagram."""
        lines = ["sequenceDiagram"]
        actor = flow.actor.replace(" ", "_")
        lines.append(f"    actor {actor} as {flow.actor}")
        
        for name in service_names[:3]:
            safe = name.replace(" ", "_")
            lines.append(f"    participant {safe} as {name}")
        
        target = service_names[0].replace(" ", "_") if service_names else "Server"
        for step in flow.steps:
            lines.append(f"    {actor}->>+{target}: {step.description}")
            lines.append(f"    {target}-->>-{actor}: {step.expected_result or 'OK'}")
        
        return "\n".join(lines)
    
    # ────────────────────────────────────────────
    # 6. DEPLOYMENT ARCHITECTURE
    # ────────────────────────────────────────────
    def _generate_deployment(self, arch) -> str:
        """Deployment topology diagram."""
        if not arch.deployment_nodes:
            # Infer from services
            lines = ["graph TB"]
            lines.append('    subgraph Cloud["☁️ Cloud Environment"]')
            for svc in arch.services:
                icon = self._service_icon(svc.service_type)
                safe_name = svc.name.replace('"', "'")
                lines.append(f'        {svc.id}["{icon} {safe_name}"]')
            lines.append('    end')
            for conn in arch.connections:
                lines.append(f'    {conn.source_id} --> {conn.target_id}')
            return "\n".join(lines)
        
        lines = ["graph TB"]
        
        for node in arch.deployment_nodes:
            safe_name = node.name.replace('"', "'")
            node_id = node.id.replace("-", "_")
            provider = f" ({node.cloud_provider})" if node.cloud_provider else ""
            region = f"\\n📍 {node.region}" if node.region else ""
            replicas = f"\\n×{node.replicas}" if node.replicas > 1 else ""
            
            lines.append(f'    subgraph {node_id}["{safe_name}{provider}{region}{replicas}"]')
            
            for svc_id in node.services:
                svc = next((s for s in arch.services if s.id == svc_id), None)
                if svc:
                    icon = self._service_icon(svc.service_type)
                    safe_svc = svc.name.replace('"', "'")
                    lines.append(f'        {svc_id}["{icon} {safe_svc}"]')
                else:
                    lines.append(f'        {svc_id}["{svc_id}"]')
            
            lines.append('    end')
        
        for conn in arch.connections:
            lines.append(f'    {conn.source_id} --> {conn.target_id}')
        
        return "\n".join(lines)
    
    # ────────────────────────────────────────────
    # 7. USER JOURNEY
    # ────────────────────────────────────────────
    def _generate_user_journey(self, func: FunctionalDesignModel) -> str:
        """User journey map."""
        if not func.user_flows:
            return "journey\n    title No User Flows Defined\n    section Placeholder\n        Todo: 5: User"
        
        flow = func.user_flows[0]  # Primary flow
        
        lines = [f"journey"]
        safe_name = flow.name.replace('"', "'")
        lines.append(f"    title {safe_name}")
        lines.append(f"    section {flow.actor}")
        
        for step in flow.steps[:10]:
            # Score: 5 for happy path steps, 3 for alternatives
            score = 5 if flow.happy_path else 3
            desc = step.description[:50].replace(":", "-")
            lines.append(f"        {desc}: {score}: {flow.actor}")
        
        return "\n".join(lines)
    
    # ────────────────────────────────────────────
    # 8. STATE MACHINE
    # ────────────────────────────────────────────
    def _generate_state_machine(self, func: FunctionalDesignModel) -> str:
        """State diagram for primary page states."""
        lines = ["stateDiagram-v2"]
        
        all_states = set()
        transitions = []
        
        for page in func.pages[:5]:
            for state in page.states:
                all_states.add(state.state_type.value)
                for target in state.transitions_to:
                    transitions.append((state.state_type.value, target))
        
        if not all_states:
            lines.append("    [*] --> idle")
            lines.append("    idle --> loading")
            lines.append("    loading --> success")
            lines.append("    loading --> error")
            lines.append("    error --> loading")
            return "\n".join(lines)
        
        lines.append("    [*] --> loading")
        
        for src, tgt in transitions:
            safe_src = src.replace(" ", "_")
            safe_tgt = tgt.replace(" ", "_")
            lines.append(f"    {safe_src} --> {safe_tgt}")
        
        lines.append("    success --> [*]")
        
        return "\n".join(lines)
    
    # ────────────────────────────────────────────
    # HELPERS
    # ────────────────────────────────────────────
    def _service_icon(self, stype: ServiceType) -> str:
        icons = {
            ServiceType.API_GATEWAY: "🚪",
            ServiceType.MICROSERVICE: "⚙️",
            ServiceType.DATABASE: "🗄️",
            ServiceType.CACHE: "⚡",
            ServiceType.MESSAGE_QUEUE: "📨",
            ServiceType.AUTH_SERVICE: "🔐",
            ServiceType.FILE_STORAGE: "📁",
            ServiceType.CDN: "🌍",
            ServiceType.SEARCH_ENGINE: "🔍",
            ServiceType.MONITORING: "📊",
            ServiceType.LOAD_BALANCER: "⚖️",
            ServiceType.WEB_SERVER: "🌐",
            ServiceType.WORKER: "👷",
            ServiceType.SCHEDULER: "⏰",
            ServiceType.NOTIFICATION: "🔔",
            ServiceType.EXTERNAL: "🔌",
        }
        return icons.get(stype, "📦")
    
    def _tier_label(self, stype: ServiceType) -> str:
        tiers = {
            ServiceType.CDN: "Presentation",
            ServiceType.LOAD_BALANCER: "Presentation",
            ServiceType.API_GATEWAY: "API Layer",
            ServiceType.WEB_SERVER: "API Layer",
            ServiceType.MICROSERVICE: "Application",
            ServiceType.AUTH_SERVICE: "Application",
            ServiceType.WORKER: "Application",
            ServiceType.SCHEDULER: "Application",
            ServiceType.NOTIFICATION: "Application",
            ServiceType.DATABASE: "Data",
            ServiceType.CACHE: "Data",
            ServiceType.FILE_STORAGE: "Data",
            ServiceType.SEARCH_ENGINE: "Data",
            ServiceType.MESSAGE_QUEUE: "Infrastructure",
            ServiceType.MONITORING: "Infrastructure",
            ServiceType.EXTERNAL: "External",
        }
        return tiers.get(stype, "Application")
