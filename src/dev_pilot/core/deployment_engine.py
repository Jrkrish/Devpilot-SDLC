"""
Deployment Decision Engine
Determines if, where, and how a project should be deployed based on:
- Project type (frontend, backend, ML model, library, docs)
- Tech stack detected
- Jira labels/metadata
- Repository structure
"""

import os
import re
from enum import Enum
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class ProjectType(Enum):
    FRONTEND_APP = "frontend_app"
    BACKEND_API = "backend_api"
    ML_MODEL = "ml_model"
    LIBRARY = "library"
    SCRIPT = "script"
    DOCUMENTATION = "documentation"
    FULL_STACK = "full_stack"
    UNKNOWN = "unknown"


class DeploymentTarget(Enum):
    HUGGINGFACE_SPACES = "huggingface_spaces"
    HUGGINGFACE_MODEL_HUB = "huggingface_model_hub"
    GITHUB_PAGES = "github_pages"
    VERCEL = "vercel"
    DOCKER = "docker"
    NONE = "none"  # No deployment needed


class Environment(Enum):
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class DeploymentStatus(Enum):
    PENDING = "pending"
    BUILDING = "building"
    TESTING = "testing"
    DEPLOYING = "deploying"
    VALIDATING = "validating"
    SUCCESS = "success"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


@dataclass
class DeploymentDecision:
    """Result of the deployment decision engine"""
    should_deploy: bool
    project_type: ProjectType
    target: DeploymentTarget
    environment: Environment
    reason: str
    confidence: float  # 0.0 to 1.0
    requirements: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    estimated_time_seconds: int = 60


@dataclass
class DeploymentResult:
    """Result of a deployment attempt"""
    status: DeploymentStatus
    deployment_id: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    target: Optional[DeploymentTarget] = None
    environment: Optional[Environment] = None
    url: Optional[str] = None
    error: Optional[str] = None
    logs: List[str] = field(default_factory=list)
    health_check_passed: bool = False
    rollback_available: bool = False
    jira_updated: bool = False
    version: Optional[str] = None


class DeploymentDecisionEngine:
    """
    Intelligent deployment decision engine that analyzes project
    characteristics to determine deployment strategy.
    """
    
    # File patterns for project type detection
    PATTERNS = {
        ProjectType.FRONTEND_APP: [
            r"package\.json",  # Check for React/Vue/Angular
            r"next\.config\.(js|mjs|ts)",
            r"vite\.config\.(js|ts)",
            r"angular\.json",
            r"src/app/.*\.(tsx|jsx)$",
        ],
        ProjectType.BACKEND_API: [
            r"requirements\.txt",
            r"main\.py",
            r"app\.py",
            r"fastapi",
            r"flask",
            r"django",
            r"Dockerfile",
        ],
        ProjectType.ML_MODEL: [
            r"model.*\.py",
            r"train.*\.py",
            r"inference.*\.py",
            r"\.safetensors$",
            r"\.pt$",
            r"\.pth$",
            r"\.onnx$",
            r"transformers",
            r"torch",
            r"tensorflow",
            r"config\.json",  # HuggingFace model config
        ],
        ProjectType.LIBRARY: [
            r"setup\.py",
            r"pyproject\.toml",
            r"setup\.cfg",
            r"__init__\.py",
        ],
        ProjectType.DOCUMENTATION: [
            r"docs/",
            r"README\.md",
            r"mkdocs\.yml",
            r"\.rst$",
        ],
        ProjectType.SCRIPT: [
            r"^[a-z_]+\.py$",
            r"scripts/",
        ],
    }
    
    # Jira labels that influence deployment decisions
    JIRA_LABEL_MAPPINGS = {
        "ml-model": ProjectType.ML_MODEL,
        "machine-learning": ProjectType.ML_MODEL,
        "frontend": ProjectType.FRONTEND_APP,
        "ui": ProjectType.FRONTEND_APP,
        "api": ProjectType.BACKEND_API,
        "backend": ProjectType.BACKEND_API,
        "library": ProjectType.LIBRARY,
        "sdk": ProjectType.LIBRARY,
        "documentation": ProjectType.DOCUMENTATION,
        "docs": ProjectType.DOCUMENTATION,
        "script": ProjectType.SCRIPT,
        "utility": ProjectType.SCRIPT,
    }
    
    # Deployment target recommendations
    TARGET_RECOMMENDATIONS = {
        ProjectType.FRONTEND_APP: DeploymentTarget.HUGGINGFACE_SPACES,
        ProjectType.BACKEND_API: DeploymentTarget.HUGGINGFACE_SPACES,
        ProjectType.ML_MODEL: DeploymentTarget.HUGGINGFACE_MODEL_HUB,
        ProjectType.FULL_STACK: DeploymentTarget.HUGGINGFACE_SPACES,
        ProjectType.LIBRARY: DeploymentTarget.NONE,
        ProjectType.SCRIPT: DeploymentTarget.NONE,
        ProjectType.DOCUMENTATION: DeploymentTarget.GITHUB_PAGES,
        ProjectType.UNKNOWN: DeploymentTarget.NONE,
    }
    
    def __init__(self):
        self.decision_history: List[Dict[str, Any]] = []
    
    def analyze_project(
        self,
        files: List[str],
        file_contents: Optional[Dict[str, str]] = None,
        jira_labels: Optional[List[str]] = None,
        jira_issue_type: Optional[str] = None,
        explicit_type: Optional[str] = None,
    ) -> DeploymentDecision:
        """
        Analyze project and decide deployment strategy.
        
        Args:
            files: List of file paths in the project
            file_contents: Optional dict of {path: content} for deeper analysis
            jira_labels: Labels from Jira issue
            jira_issue_type: Jira issue type (Epic, Story, Task)
            explicit_type: User-specified project type override
        
        Returns:
            DeploymentDecision with full deployment strategy
        """
        logger.info(f"Analyzing project with {len(files)} files")
        
        # Step 1: Detect project type
        project_type = self._detect_project_type(
            files, file_contents, jira_labels, explicit_type
        )
        
        # Step 2: Determine if deployment is needed
        should_deploy = self._should_deploy(project_type, jira_labels)
        
        # Step 3: Select deployment target
        target = self._select_target(project_type, files, file_contents)
        
        # Step 4: Determine environment
        environment = self._determine_environment(jira_labels)
        
        # Step 5: Calculate confidence
        confidence = self._calculate_confidence(
            project_type, files, jira_labels
        )
        
        # Step 6: Identify requirements and warnings
        requirements, warnings = self._analyze_requirements(
            project_type, target, files, file_contents
        )
        
        # Build reason string
        reason = self._build_reason(
            project_type, should_deploy, target, jira_labels
        )
        
        decision = DeploymentDecision(
            should_deploy=should_deploy,
            project_type=project_type,
            target=target,
            environment=environment,
            reason=reason,
            confidence=confidence,
            requirements=requirements,
            warnings=warnings,
            estimated_time_seconds=self._estimate_time(target),
        )
        
        # Log decision for observability
        self._log_decision(decision, files, jira_labels)
        
        return decision
    
    def _detect_project_type(
        self,
        files: List[str],
        file_contents: Optional[Dict[str, str]],
        jira_labels: Optional[List[str]],
        explicit_type: Optional[str],
    ) -> ProjectType:
        """Detect project type from files, content, and Jira metadata"""
        
        # Priority 1: Explicit type override
        if explicit_type:
            try:
                return ProjectType(explicit_type)
            except ValueError:
                pass
        
        # Priority 2: Jira labels
        if jira_labels:
            for label in jira_labels:
                label_lower = label.lower()
                if label_lower in self.JIRA_LABEL_MAPPINGS:
                    return self.JIRA_LABEL_MAPPINGS[label_lower]
        
        # Priority 3: File pattern matching
        type_scores: Dict[ProjectType, int] = {t: 0 for t in ProjectType}
        
        files_str = "\n".join(files)
        
        for project_type, patterns in self.PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, files_str, re.IGNORECASE | re.MULTILINE):
                    type_scores[project_type] += 1
        
        # Priority 4: Content analysis for ambiguous cases
        if file_contents:
            type_scores = self._analyze_content(type_scores, file_contents)
        
        # Get highest scoring type
        max_score = max(type_scores.values())
        if max_score > 0:
            for ptype, score in type_scores.items():
                if score == max_score:
                    return ptype
        
        return ProjectType.UNKNOWN
    
    def _analyze_content(
        self,
        type_scores: Dict[ProjectType, int],
        file_contents: Dict[str, str],
    ) -> Dict[ProjectType, int]:
        """Analyze file contents for deeper type detection"""
        
        for path, content in file_contents.items():
            content_lower = content.lower()
            
            # ML indicators
            ml_keywords = ["torch", "tensorflow", "transformers", "model", "train", "predict"]
            if any(kw in content_lower for kw in ml_keywords):
                type_scores[ProjectType.ML_MODEL] += 2
            
            # Frontend indicators
            if "react" in content_lower or "vue" in content_lower:
                type_scores[ProjectType.FRONTEND_APP] += 2
            
            # API indicators
            api_keywords = ["fastapi", "flask", "django", "@app.route", "@router"]
            if any(kw in content_lower for kw in api_keywords):
                type_scores[ProjectType.BACKEND_API] += 2
            
            # Gradio/Streamlit (HF deployable)
            if "gradio" in content_lower or "streamlit" in content_lower:
                type_scores[ProjectType.FRONTEND_APP] += 3
        
        return type_scores
    
    def _should_deploy(
        self,
        project_type: ProjectType,
        jira_labels: Optional[List[str]],
    ) -> bool:
        """Determine if this project type needs deployment"""
        
        # Check for explicit no-deploy label
        if jira_labels:
            no_deploy_labels = ["no-deploy", "skip-deploy", "library-only"]
            if any(label.lower() in no_deploy_labels for label in jira_labels):
                return False
        
        # Types that don't need deployment
        no_deploy_types = [
            ProjectType.LIBRARY,
            ProjectType.SCRIPT,
            ProjectType.DOCUMENTATION,
            ProjectType.UNKNOWN,
        ]
        
        return project_type not in no_deploy_types
    
    def _select_target(
        self,
        project_type: ProjectType,
        files: List[str],
        file_contents: Optional[Dict[str, str]],
    ) -> DeploymentTarget:
        """Select the best deployment target"""
        
        # Use default recommendation
        target = self.TARGET_RECOMMENDATIONS.get(
            project_type, DeploymentTarget.NONE
        )
        
        # Override for special cases
        if file_contents:
            all_content = "\n".join(file_contents.values()).lower()
            
            # Gradio/Streamlit → HF Spaces
            if "gradio" in all_content or "streamlit" in all_content:
                return DeploymentTarget.HUGGINGFACE_SPACES
            
            # Model files present → Model Hub
            model_extensions = [".pt", ".pth", ".safetensors", ".onnx"]
            if any(f.endswith(ext) for f in files for ext in model_extensions):
                return DeploymentTarget.HUGGINGFACE_MODEL_HUB
        
        return target
    
    def _determine_environment(
        self,
        jira_labels: Optional[List[str]],
    ) -> Environment:
        """Determine target environment from Jira labels"""
        
        if jira_labels:
            labels_lower = [l.lower() for l in jira_labels]
            
            if "production" in labels_lower or "prod" in labels_lower:
                return Environment.PRODUCTION
            if "staging" in labels_lower or "stage" in labels_lower:
                return Environment.STAGING
        
        # Default to development for safety
        return Environment.DEVELOPMENT
    
    def _calculate_confidence(
        self,
        project_type: ProjectType,
        files: List[str],
        jira_labels: Optional[List[str]],
    ) -> float:
        """Calculate confidence score for the decision"""
        
        confidence = 0.5  # Base confidence
        
        # Boost for explicit Jira labels
        if jira_labels and len(jira_labels) > 0:
            confidence += 0.2
        
        # Boost for clear file patterns
        if project_type != ProjectType.UNKNOWN:
            confidence += 0.2
        
        # Boost for having multiple relevant files
        if len(files) >= 5:
            confidence += 0.1
        
        return min(confidence, 1.0)
    
    def _analyze_requirements(
        self,
        project_type: ProjectType,
        target: DeploymentTarget,
        files: List[str],
        file_contents: Optional[Dict[str, str]],
    ) -> tuple[List[str], List[str]]:
        """Analyze what's required and warn about potential issues"""
        
        requirements = []
        warnings = []
        
        # Check for requirements.txt
        if project_type in [ProjectType.BACKEND_API, ProjectType.ML_MODEL]:
            if "requirements.txt" not in files:
                warnings.append("Missing requirements.txt - dependencies may fail")
        
        # Check for Dockerfile if Docker target
        if target == DeploymentTarget.DOCKER:
            if "Dockerfile" not in files and "dockerfile" not in files:
                requirements.append("Dockerfile required for Docker deployment")
        
        # Check for app entry point
        if target == DeploymentTarget.HUGGINGFACE_SPACES:
            entry_points = ["app.py", "main.py", "streamlit_app.py"]
            if not any(ep in files for ep in entry_points):
                warnings.append("No standard entry point (app.py) found - may need configuration")
        
        # HuggingFace token required
        if target in [DeploymentTarget.HUGGINGFACE_SPACES, DeploymentTarget.HUGGINGFACE_MODEL_HUB]:
            requirements.append("HuggingFace access token with write permissions")
        
        return requirements, warnings
    
    def _build_reason(
        self,
        project_type: ProjectType,
        should_deploy: bool,
        target: DeploymentTarget,
        jira_labels: Optional[List[str]],
    ) -> str:
        """Build human-readable reason for the decision"""
        
        if not should_deploy:
            return f"Project type '{project_type.value}' does not require deployment"
        
        reason_parts = [
            f"Detected as {project_type.value.replace('_', ' ')}",
        ]
        
        if jira_labels:
            reason_parts.append(f"Jira labels: {', '.join(jira_labels)}")
        
        reason_parts.append(f"Recommended target: {target.value}")
        
        return ". ".join(reason_parts)
    
    def _estimate_time(self, target: DeploymentTarget) -> int:
        """Estimate deployment time in seconds"""
        
        estimates = {
            DeploymentTarget.HUGGINGFACE_SPACES: 120,
            DeploymentTarget.HUGGINGFACE_MODEL_HUB: 180,
            DeploymentTarget.GITHUB_PAGES: 60,
            DeploymentTarget.VERCEL: 90,
            DeploymentTarget.DOCKER: 150,
            DeploymentTarget.NONE: 0,
        }
        
        return estimates.get(target, 60)
    
    def _log_decision(
        self,
        decision: DeploymentDecision,
        files: List[str],
        jira_labels: Optional[List[str]],
    ):
        """Log decision for observability"""
        
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "decision": {
                "should_deploy": decision.should_deploy,
                "project_type": decision.project_type.value,
                "target": decision.target.value,
                "environment": decision.environment.value,
                "confidence": decision.confidence,
            },
            "inputs": {
                "file_count": len(files),
                "jira_labels": jira_labels or [],
            },
            "reason": decision.reason,
        }
        
        self.decision_history.append(log_entry)
        logger.info(f"Deployment decision: {decision.reason}")


# Singleton instance
deployment_engine = DeploymentDecisionEngine()
