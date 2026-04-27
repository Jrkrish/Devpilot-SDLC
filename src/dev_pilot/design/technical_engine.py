"""
Technical Design Engine

Generates the complete Technical Design Model from input context.
This engine focuses on HOW THE SYSTEM IS STRUCTURED AND WORKS:
- System architecture & service topology
- Technology stack
- Data model (entities, columns, relationships)
- API specifications
- Security configuration
- Deployment topology
- Scaling & monitoring
"""

import json
import re
from typing import Any, Dict, List, Optional
from loguru import logger

from src.dev_pilot.design.models import (
    TechnicalDesignModel,
    ArchitectureModel,
    TechStackItem,
    ServiceDefinition,
    ServiceType,
    ServiceConnection,
    CommunicationType,
    DataModelEntity,
    ColumnDefinition,
    APIEndpoint,
    SecurityConfig,
    DeploymentNode,
    DiagramSet,
    FunctionalDesignModel,
)


class TechnicalDesignEngine:
    """
    Generates a structured Technical Design Model using LLM.
    
    Receives the functional model to ensure alignment between
    pages/components and services/APIs.
    """
    
    def __init__(self, llm: Any):
        self.llm = llm
    
    async def generate(
        self,
        project_name: str,
        input_context: Dict[str, Any],
        functional_model: FunctionalDesignModel,
        existing_model: Optional[TechnicalDesignModel] = None,
    ) -> TechnicalDesignModel:
        """
        Generate the complete technical design model.
        
        Args:
            project_name: Project name
            input_context: Unified input context
            functional_model: The functional design (for alignment)
            existing_model: Previous model for refinement
            
        Returns:
            TechnicalDesignModel with architecture, data model, APIs
        """
        prompt = self._build_prompt(project_name, input_context, functional_model, existing_model)
        
        try:
            response = self.llm.invoke(prompt)
            raw = response.content if hasattr(response, 'content') else str(response)
            model = self._parse_response(raw)
            logger.info(f"Technical design generated: {len(model.architecture_model.services)} services")
            return model
        except Exception as e:
            logger.error(f"Technical design generation failed: {e}")
            return self._generate_fallback(project_name, input_context, functional_model)
    
    def _build_prompt(
        self,
        project_name: str,
        ctx: Dict[str, Any],
        func: FunctionalDesignModel,
        existing: Optional[TechnicalDesignModel],
    ) -> str:
        """Build the LLM prompt for technical design extraction."""
        
        # Summarize functional model for alignment
        pages_summary = ", ".join(f"{p.name} ({p.route})" for p in func.pages[:15])
        data_sources = set()
        api_calls = set()
        for page in func.pages:
            for comp in page.components:
                if comp.data_source:
                    data_sources.add(comp.data_source)
                for action in comp.actions:
                    if action.api_endpoint:
                        api_calls.add(action.api_endpoint)
        
        feedback_section = ""
        if ctx.get("feedback"):
            feedback_section = f"\n**FEEDBACK TO INCORPORATE:**\n{ctx['feedback']}\n"
        if ctx.get("review_comments"):
            feedback_section += f"\n**REVIEW COMMENTS:**\n{ctx['review_comments']}\n"
        
        arch_section = ""
        if ctx.get("architecture_notes"):
            arch_section = f"\n**ARCHITECTURE CONSTRAINTS/DECISIONS:**\n{ctx['architecture_notes']}\n"
        
        hld_section = ""
        if ctx.get("hld_document"):
            hld_section = f"\n**HLD DOCUMENT:**\n{ctx['hld_document'][:3000]}\n"
        
        return f"""You are a Principal Software Architect. Generate a COMPLETE Technical Design Model as JSON.

**PROJECT:** {project_name}

**REQUIREMENTS:**
{ctx.get('requirements_text', 'No requirements provided')}

**USER STORIES:**
{ctx.get('user_stories_text', 'No user stories provided')}
{arch_section}{hld_section}{feedback_section}

**FUNCTIONAL DESIGN ALIGNMENT (your technical design MUST support these):**
Pages: {pages_summary}
Data Sources Referenced: {', '.join(data_sources) if data_sources else 'None detected'}
API Endpoints Referenced: {', '.join(api_calls) if api_calls else 'None detected'}

**CRITICAL RULES:**
1. EVERY API endpoint referenced by the functional design MUST exist
2. EVERY data source MUST have a corresponding data model entity
3. Do NOT invent services not needed by the requirements
4. Do NOT alter the technology stack if architecture notes specify one
5. Include proper security (auth, CORS, rate limiting)
6. Design for at least 3 environments (dev, staging, prod)
7. Each service must have a valid service_type from: api_gateway, microservice, database, cache, message_queue, auth_service, file_storage, cdn, search_engine, monitoring, load_balancer, web_server, worker, scheduler, notification_service, external_integration

**OUTPUT FORMAT — Return ONLY valid JSON:**
```json
{{
  "architecture_model": {{
    "style": "microservices",
    "tech_stack": [
      {{"name": "React", "category": "frontend", "version": "18.x", "justification": "Component-based UI library"}},
      {{"name": "FastAPI", "category": "backend", "version": "0.100+", "justification": "High-performance async API framework"}},
      {{"name": "PostgreSQL", "category": "database", "version": "15", "justification": "Robust relational database"}},
      {{"name": "Redis", "category": "cache", "version": "7.x", "justification": "In-memory caching and sessions"}}
    ],
    "services": [
      {{
        "id": "svc-api",
        "name": "API Gateway",
        "service_type": "api_gateway",
        "description": "Central entry point for all client requests",
        "technology": "Nginx / Kong",
        "port": 443,
        "responsibilities": ["Request routing", "Rate limiting", "SSL termination"],
        "dependencies": ["svc-backend"],
        "api_endpoints": [],
        "environment_vars": ["API_PORT", "UPSTREAM_URL"],
        "scaling_strategy": "Horizontal auto-scaling"
      }},
      {{
        "id": "svc-backend",
        "name": "Backend Service",
        "service_type": "microservice",
        "description": "Core application logic",
        "technology": "FastAPI",
        "port": 8000,
        "responsibilities": ["Business logic", "Data validation", "Auth"],
        "dependencies": ["svc-db", "svc-cache"],
        "api_endpoints": [{{"method": "GET", "path": "/api/health", "description": "Health check"}}],
        "environment_vars": ["DATABASE_URL", "REDIS_URL", "JWT_SECRET"],
        "scaling_strategy": "Horizontal with load balancer"
      }}
    ],
    "connections": [
      {{
        "source_id": "svc-api",
        "target_id": "svc-backend",
        "communication_type": "rest",
        "protocol": "HTTP/2",
        "description": "Proxy API requests",
        "is_async": false,
        "data_format": "JSON"
      }}
    ],
    "data_model": [
      {{
        "id": "entity-user",
        "name": "users",
        "description": "User accounts",
        "columns": [
          {{"name": "id", "data_type": "UUID", "nullable": false, "primary_key": true, "foreign_key": null, "unique": true, "default": "gen_random_uuid()", "indexed": true, "description": "Primary key"}},
          {{"name": "email", "data_type": "VARCHAR(255)", "nullable": false, "primary_key": false, "foreign_key": null, "unique": true, "default": null, "indexed": true, "description": "User email"}},
          {{"name": "password_hash", "data_type": "VARCHAR(255)", "nullable": false, "primary_key": false, "foreign_key": null, "unique": false, "default": null, "indexed": false, "description": "Bcrypt password hash"}},
          {{"name": "created_at", "data_type": "TIMESTAMP", "nullable": false, "primary_key": false, "foreign_key": null, "unique": false, "default": "NOW()", "indexed": false, "description": "Creation timestamp"}}
        ],
        "indexes": [{{"name": "idx_users_email", "columns": ["email"], "unique": true}}],
        "relationships": []
      }}
    ],
    "api_specifications": [
      {{
        "method": "POST",
        "path": "/api/v1/auth/login",
        "description": "Authenticate user and return JWT",
        "request_body": {{"email": "string", "password": "string"}},
        "response_body": {{"token": "string", "user": {{"id": "uuid", "email": "string"}}}},
        "status_codes": {{200: "Success", 401: "Invalid credentials", 422: "Validation error"}},
        "auth_required": false,
        "rate_limit": "10/minute",
        "tags": ["auth"]
      }}
    ],
    "security": {{
      "auth_method": "JWT",
      "encryption": "AES-256",
      "tls_version": "1.3",
      "cors_policy": {{"allowed_origins": ["*"], "allowed_methods": ["GET", "POST", "PUT", "DELETE"]}},
      "rate_limiting": {{"default": "100/minute", "auth": "10/minute"}},
      "data_protection": ["Password hashing with bcrypt", "PII encryption at rest"],
      "compliance": ["OWASP Top 10"]
    }},
    "deployment_nodes": [
      {{
        "id": "node-web",
        "name": "Web Tier",
        "node_type": "container",
        "cloud_provider": "AWS",
        "region": "us-east-1",
        "services": ["svc-api", "svc-backend"],
        "replicas": 2,
        "resources": {{"cpu": "1 vCPU", "memory": "2 GB", "storage": "20 GB"}}
      }}
    ],
    "environments": ["development", "staging", "production"],
    "scaling_policies": {{"cpu_threshold": "70%", "min_replicas": 1, "max_replicas": 10}},
    "monitoring": {{"apm": "Datadog", "logging": "ELK Stack", "alerting": "PagerDuty"}}
  }}
}}
```

**RETURN ONLY THE JSON. No explanation. No markdown fences. No commentary.**"""
    
    def _parse_response(self, raw: str) -> TechnicalDesignModel:
        """Parse LLM response into TechnicalDesignModel."""
        json_str = self._extract_json(raw)
        data = json.loads(json_str)
        
        arch_data = data.get("architecture_model", data)
        
        # Tech stack
        tech_stack = [TechStackItem(**ts) for ts in arch_data.get("tech_stack", [])]
        
        # Services
        services = []
        for s in arch_data.get("services", []):
            services.append(ServiceDefinition(
                id=s.get("id", ""),
                name=s.get("name", ""),
                service_type=self._safe_service_type(s.get("service_type", "microservice")),
                description=s.get("description", ""),
                technology=s.get("technology", ""),
                port=s.get("port"),
                responsibilities=s.get("responsibilities", []),
                dependencies=s.get("dependencies", []),
                api_endpoints=s.get("api_endpoints", []),
                environment_vars=s.get("environment_vars", []),
                scaling_strategy=s.get("scaling_strategy"),
            ))
        
        # Connections
        connections = []
        for c in arch_data.get("connections", []):
            connections.append(ServiceConnection(
                source_id=c.get("source_id", ""),
                target_id=c.get("target_id", ""),
                communication_type=self._safe_comm_type(c.get("communication_type", "rest")),
                protocol=c.get("protocol", ""),
                description=c.get("description", ""),
                is_async=c.get("is_async", False),
                data_format=c.get("data_format", "JSON"),
            ))
        
        # Data model
        data_model = []
        for e in arch_data.get("data_model", []):
            columns = [ColumnDefinition(**col) for col in e.get("columns", [])]
            data_model.append(DataModelEntity(
                id=e.get("id", ""),
                name=e.get("name", ""),
                description=e.get("description", ""),
                columns=columns,
                indexes=e.get("indexes", []),
                relationships=e.get("relationships", []),
            ))
        
        # API Specifications
        api_specs = []
        for a in arch_data.get("api_specifications", []):
            api_specs.append(APIEndpoint(
                method=a.get("method", "GET"),
                path=a.get("path", "/"),
                description=a.get("description", ""),
                request_body=a.get("request_body"),
                response_body=a.get("response_body"),
                status_codes={int(k): v for k, v in a.get("status_codes", {}).items()},
                auth_required=a.get("auth_required", True),
                rate_limit=a.get("rate_limit"),
                tags=a.get("tags", []),
            ))
        
        # Security
        sec = arch_data.get("security", {})
        security = SecurityConfig(
            auth_method=sec.get("auth_method", "JWT"),
            encryption=sec.get("encryption", "AES-256"),
            tls_version=sec.get("tls_version", "1.3"),
            cors_policy=sec.get("cors_policy", {}),
            rate_limiting=sec.get("rate_limiting", {}),
            data_protection=sec.get("data_protection", []),
            compliance=sec.get("compliance", []),
        )
        
        # Deployment
        deployment_nodes = []
        for d in arch_data.get("deployment_nodes", []):
            deployment_nodes.append(DeploymentNode(
                id=d.get("id", ""),
                name=d.get("name", ""),
                node_type=d.get("node_type", "container"),
                cloud_provider=d.get("cloud_provider"),
                region=d.get("region"),
                services=d.get("services", []),
                replicas=d.get("replicas", 1),
                resources=d.get("resources", {}),
            ))
        
        architecture = ArchitectureModel(
            style=arch_data.get("style", "microservices"),
            tech_stack=tech_stack,
            services=services,
            connections=connections,
            data_model=data_model,
            api_specifications=api_specs,
            security=security,
            deployment_nodes=deployment_nodes,
            environments=arch_data.get("environments", ["development", "staging", "production"]),
            scaling_policies=arch_data.get("scaling_policies", {}),
            monitoring=arch_data.get("monitoring", {}),
        )
        
        return TechnicalDesignModel(
            architecture_model=architecture,
            diagrams=DiagramSet(),  # Diagrams generated separately
        )
    
    def _extract_json(self, text: str) -> str:
        """Extract JSON from LLM response."""
        patterns = [
            r'```json\s*\n(.*?)\n\s*```',
            r'```\s*\n(.*?)\n\s*```',
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.DOTALL)
            if match:
                return match.group(1).strip()
        
        start = text.find('{')
        end = text.rfind('}')
        if start != -1 and end != -1 and end > start:
            return text[start:end + 1]
        
        raise ValueError(f"Could not extract JSON from response: {text[:200]}...")
    
    def _safe_service_type(self, val: str) -> ServiceType:
        try:
            return ServiceType(val.lower().replace(" ", "_").replace("-", "_"))
        except (ValueError, KeyError):
            return ServiceType.MICROSERVICE
    
    def _safe_comm_type(self, val: str) -> CommunicationType:
        try:
            return CommunicationType(val.lower().replace(" ", "_").replace("-", "_"))
        except (ValueError, KeyError):
            return CommunicationType.REST
    
    def _generate_fallback(
        self, project_name: str, ctx: Dict[str, Any], func: FunctionalDesignModel
    ) -> TechnicalDesignModel:
        """Generate minimal fallback technical design."""
        logger.warning("Using fallback technical design generation")
        
        architecture = ArchitectureModel(
            style="monolith",
            tech_stack=[
                TechStackItem(name="Python", category="backend", version="3.11+", justification="Primary language"),
                TechStackItem(name="FastAPI", category="backend", version="0.100+", justification="API framework"),
                TechStackItem(name="PostgreSQL", category="database", version="15", justification="Relational database"),
                TechStackItem(name="React", category="frontend", version="18.x", justification="UI framework"),
            ],
            services=[
                ServiceDefinition(
                    id="svc-main",
                    name="Main Application",
                    service_type=ServiceType.WEB_SERVER,
                    description=f"Main service for {project_name}",
                    technology="FastAPI",
                    port=8000,
                ),
                ServiceDefinition(
                    id="svc-db",
                    name="Database",
                    service_type=ServiceType.DATABASE,
                    description="PostgreSQL database",
                    technology="PostgreSQL",
                    port=5432,
                ),
            ],
        )
        
        return TechnicalDesignModel(
            architecture_model=architecture,
            diagrams=DiagramSet(),
        )
