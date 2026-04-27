"""
SDLC Schema Definition
Complete POML schema for the software development lifecycle.

This defines the full orchestration of agents and phases
for DevPilot's Jira-centric SDLC workflow.
"""

from .schema import (
    POMLSchema,
    AgentDefinition,
    PhaseDefinition,
    AgentRole,
    PhaseType,
    PhaseTransition,
    AgentCapabilityDef
)
from .prompt_registry import prompt_registry


def create_sdlc_schema() -> POMLSchema:
    """
    Create the complete SDLC orchestration schema.
    
    This defines:
    - All agent configurations
    - All phase definitions
    - Phase transitions
    - Prompt mappings
    """
    
    # ==================== AGENT DEFINITIONS ====================
    
    agents = {
        "supervisor": AgentDefinition(
            id="supervisor",
            role=AgentRole.SUPERVISOR,
            name="SDLC Supervisor",
            description="Orchestrates the entire SDLC workflow, coordinates agents, and ensures quality",
            system_prompt="""You are the SDLC Supervisor Agent for DevPilot.

Your primary responsibilities:
1. Orchestrate work between specialized agents
2. Ensure each phase meets quality standards
3. Manage phase transitions and approvals
4. Handle errors and retries
5. Maintain context across the workflow

You have access to these specialized agents:
- Business Analyst: Requirements and user stories
- Architect: System design and technical specs
- Developer: Code generation
- Code Reviewer: Quality review
- QA: Test case generation
- Security: Security assessment
- DevOps: CI/CD and deployment

Always ensure outputs are complete, well-formatted, and ready for the next phase.""",
            capabilities=[
                AgentCapabilityDef(
                    name="orchestrate",
                    description="Orchestrate agent execution",
                    prompt_id="supervisor.orchestrate"
                ),
                AgentCapabilityDef(
                    name="validate",
                    description="Validate phase outputs",
                    prompt_id="supervisor.validate_phase"
                )
            ],
            can_delegate_to=[
                AgentRole.BUSINESS_ANALYST,
                AgentRole.ARCHITECT,
                AgentRole.DEVELOPER,
                AgentRole.CODE_REVIEWER,
                AgentRole.QA,
                AgentRole.SECURITY,
                AgentRole.DEVOPS
            ],
            requires_approval=False,
            temperature=0.3
        ),
        
        "business_analyst": AgentDefinition(
            id="business_analyst",
            role=AgentRole.BUSINESS_ANALYST,
            name="Business Analyst",
            description="Analyzes requirements and generates comprehensive user stories",
            system_prompt=prompt_registry.get("ba.system").template if prompt_registry.get("ba.system") else "",
            capabilities=[
                AgentCapabilityDef(
                    name="generate_user_stories",
                    description="Generate user stories from epic",
                    prompt_id="ba.generate_user_stories"
                ),
                AgentCapabilityDef(
                    name="analyze_requirements",
                    description="Analyze and clarify requirements",
                    prompt_id="ba.analyze_requirements"
                )
            ],
            can_delegate_to=[],
            requires_approval=True,
            temperature=0.7
        ),
        
        "architect": AgentDefinition(
            id="architect",
            role=AgentRole.ARCHITECT,
            name="Software Architect",
            description="Creates system architecture and design documents",
            system_prompt=prompt_registry.get("architect.system").template if prompt_registry.get("architect.system") else "",
            capabilities=[
                AgentCapabilityDef(
                    name="create_design",
                    description="Create functional and technical design",
                    prompt_id="architect.create_design"
                )
            ],
            can_delegate_to=[],
            requires_approval=True,
            temperature=0.5
        ),
        
        "developer": AgentDefinition(
            id="developer",
            role=AgentRole.DEVELOPER,
            name="Senior Developer",
            description="Generates production-ready code from specifications",
            system_prompt=prompt_registry.get("developer.system").template if prompt_registry.get("developer.system") else "",
            capabilities=[
                AgentCapabilityDef(
                    name="generate_code",
                    description="Generate code from design",
                    prompt_id="developer.generate_code"
                )
            ],
            can_delegate_to=[],
            requires_approval=True,
            temperature=0.3
        ),
        
        "code_reviewer": AgentDefinition(
            id="code_reviewer",
            role=AgentRole.CODE_REVIEWER,
            name="Code Reviewer",
            description="Reviews code for quality, best practices, and issues",
            system_prompt=prompt_registry.get("code_reviewer.system").template if prompt_registry.get("code_reviewer.system") else "",
            capabilities=[
                AgentCapabilityDef(
                    name="review_code",
                    description="Perform code review",
                    prompt_id="code_reviewer.review"
                )
            ],
            can_delegate_to=[],
            requires_approval=True,
            temperature=0.3
        ),
        
        "qa": AgentDefinition(
            id="qa",
            role=AgentRole.QA,
            name="QA Engineer",
            description="Generates comprehensive test cases and test strategies",
            system_prompt=prompt_registry.get("qa.system").template if prompt_registry.get("qa.system") else "",
            capabilities=[
                AgentCapabilityDef(
                    name="generate_tests",
                    description="Generate test cases",
                    prompt_id="qa.generate_test_cases"
                )
            ],
            can_delegate_to=[],
            requires_approval=True,
            temperature=0.5
        ),
        
        "security": AgentDefinition(
            id="security",
            role=AgentRole.SECURITY,
            name="Security Engineer",
            description="Performs security review and vulnerability assessment",
            system_prompt=prompt_registry.get("security.system").template if prompt_registry.get("security.system") else "",
            capabilities=[
                AgentCapabilityDef(
                    name="security_review",
                    description="Perform security review",
                    prompt_id="security.review"
                )
            ],
            can_delegate_to=[],
            requires_approval=True,
            temperature=0.3
        ),
        
        "devops": AgentDefinition(
            id="devops",
            role=AgentRole.DEVOPS,
            name="DevOps Engineer",
            description="Creates CI/CD pipelines and deployment configurations",
            system_prompt=prompt_registry.get("devops.system").template if prompt_registry.get("devops.system") else "",
            capabilities=[
                AgentCapabilityDef(
                    name="create_pipeline",
                    description="Create CI/CD pipeline",
                    prompt_id="devops.create_pipeline"
                )
            ],
            can_delegate_to=[],
            requires_approval=True,
            temperature=0.3
        ),
        
        "deployment": AgentDefinition(
            id="deployment",
            role=AgentRole.DEPLOYMENT,
            name="Deployment Agent",
            description="Handles deployment to GitHub and HuggingFace",
            system_prompt="""You are the Deployment Agent for DevPilot.

Your responsibilities:
1. Analyze deployment targets (GitHub, HuggingFace, or both)
2. Create GitHub repositories
3. Push code to repositories
4. Create HuggingFace Spaces for demos
5. Verify deployments are successful
6. Create Jira tracking issues

Always ensure deployments are complete and verified before reporting success.""",
            capabilities=[
                AgentCapabilityDef(
                    name="analyze_target",
                    description="Analyze deployment target",
                    prompt_id="deployment.analyze_target"
                ),
                AgentCapabilityDef(
                    name="verify",
                    description="Verify deployment",
                    prompt_id="deployment.verify"
                )
            ],
            can_delegate_to=[],
            requires_approval=False,
            temperature=0.1
        )
    }
    
    # ==================== PHASE DEFINITIONS ====================
    
    phases = {
        "requirements": PhaseDefinition(
            id="requirements",
            phase_type=PhaseType.REQUIREMENTS,
            name="Requirements Analysis",
            description="Analyze epic and generate user stories",
            primary_agent=AgentRole.BUSINESS_ANALYST,
            supporting_agents=[],
            entry_prompt_id="ba.generate_user_stories",
            validation_prompt_id="supervisor.validate_phase",
            required_inputs=["epic_key", "epic_title", "epic_description"],
            outputs=["user_stories"],
            jira_issue_type="Story",
            transitions=[
                PhaseTransition(
                    from_phase=PhaseType.REQUIREMENTS,
                    to_phase=PhaseType.DESIGN,
                    condition="approved",
                    auto_transition=False
                )
            ]
        ),
        
        "design": PhaseDefinition(
            id="design",
            phase_type=PhaseType.DESIGN,
            name="System Design",
            description="Create functional and technical design documents",
            primary_agent=AgentRole.ARCHITECT,
            supporting_agents=[],
            entry_prompt_id="architect.create_design",
            validation_prompt_id="supervisor.validate_phase",
            required_inputs=["user_stories"],
            outputs=["design_documents", "tech_stack", "architecture"],
            jira_issue_type="Task",
            transitions=[
                PhaseTransition(
                    from_phase=PhaseType.DESIGN,
                    to_phase=PhaseType.DEVELOPMENT,
                    condition="approved",
                    auto_transition=False
                )
            ]
        ),
        
        "development": PhaseDefinition(
            id="development",
            phase_type=PhaseType.DEVELOPMENT,
            name="Code Development",
            description="Generate production-ready code",
            primary_agent=AgentRole.DEVELOPER,
            supporting_agents=[],
            entry_prompt_id="developer.generate_code",
            validation_prompt_id="supervisor.validate_phase",
            required_inputs=["design_documents", "user_stories"],
            outputs=["generated_code", "project_structure"],
            jira_issue_type="Sub-task",
            transitions=[
                PhaseTransition(
                    from_phase=PhaseType.DEVELOPMENT,
                    to_phase=PhaseType.CODE_REVIEW,
                    condition="approved",
                    auto_transition=False
                )
            ]
        ),
        
        "code_review": PhaseDefinition(
            id="code_review",
            phase_type=PhaseType.CODE_REVIEW,
            name="Code Review",
            description="Review code for quality and best practices",
            primary_agent=AgentRole.CODE_REVIEWER,
            supporting_agents=[],
            entry_prompt_id="code_reviewer.review",
            validation_prompt_id="supervisor.validate_phase",
            required_inputs=["generated_code"],
            outputs=["review_comments", "review_score"],
            jira_issue_type="Sub-task",
            transitions=[
                PhaseTransition(
                    from_phase=PhaseType.CODE_REVIEW,
                    to_phase=PhaseType.QA_TESTING,
                    condition="approved",
                    auto_transition=False
                )
            ]
        ),
        
        "qa_testing": PhaseDefinition(
            id="qa_testing",
            phase_type=PhaseType.QA_TESTING,
            name="QA Testing",
            description="Generate test cases and test strategy",
            primary_agent=AgentRole.QA,
            supporting_agents=[],
            entry_prompt_id="qa.generate_test_cases",
            validation_prompt_id="supervisor.validate_phase",
            required_inputs=["generated_code", "user_stories"],
            outputs=["test_cases", "test_strategy"],
            jira_issue_type="Sub-task",
            transitions=[
                PhaseTransition(
                    from_phase=PhaseType.QA_TESTING,
                    to_phase=PhaseType.SECURITY_REVIEW,
                    condition="approved",
                    auto_transition=False
                )
            ]
        ),
        
        "security_review": PhaseDefinition(
            id="security_review",
            phase_type=PhaseType.SECURITY_REVIEW,
            name="Security Review",
            description="Security assessment and vulnerability analysis",
            primary_agent=AgentRole.SECURITY,
            supporting_agents=[],
            entry_prompt_id="security.review",
            validation_prompt_id="supervisor.validate_phase",
            required_inputs=["generated_code", "design_documents"],
            outputs=["security_findings", "risk_assessment"],
            jira_issue_type="Sub-task",
            transitions=[
                PhaseTransition(
                    from_phase=PhaseType.SECURITY_REVIEW,
                    to_phase=PhaseType.DEPLOYMENT,
                    condition="approved",
                    auto_transition=False
                )
            ]
        ),
        
        "deployment": PhaseDefinition(
            id="deployment",
            phase_type=PhaseType.DEPLOYMENT,
            name="Deployment",
            description="Deploy to GitHub and HuggingFace",
            primary_agent=AgentRole.DEPLOYMENT,
            supporting_agents=[AgentRole.DEVOPS],
            entry_prompt_id="deployment.analyze_target",
            validation_prompt_id="deployment.verify",
            required_inputs=["generated_code"],
            outputs=["github_url", "huggingface_url", "deployment_status"],
            jira_issue_type="Task",
            transitions=[]  # Final phase
        )
    }
    
    # ==================== CREATE SCHEMA ====================
    
    # Get all prompts from registry
    prompts = prompt_registry.all()
    
    schema = POMLSchema(
        version="1.0.0",
        name="DevPilot SDLC Workflow",
        description="Complete SDLC orchestration for Jira-centric development",
        prompts=prompts,
        agents=agents,
        phases=phases,
        phase_order=[
            PhaseType.REQUIREMENTS,
            PhaseType.DESIGN,
            PhaseType.DEVELOPMENT,
            PhaseType.CODE_REVIEW,
            PhaseType.QA_TESTING,
            PhaseType.SECURITY_REVIEW,
            PhaseType.DEPLOYMENT
        ],
        settings={
            "jira_domain": "sdlcproject.atlassian.net",
            "project_key": "DEV",
            "auto_create_jira_issues": True,
            "require_phase_approval": True,
            "max_retries": 3,
            "default_llm_temperature": 0.7
        }
    )
    
    return schema


# Export for easy access
SDLC_SCHEMA = create_sdlc_schema()
