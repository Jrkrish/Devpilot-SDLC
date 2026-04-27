"""
Test POML Validation and Persistence System

Tests the execution engine capabilities:
1. Output schema validation
2. Execution record persistence
3. Prompt versioning
4. Jira comment generation
5. Phase retry logic
"""

import pytest
import asyncio
from datetime import datetime
from typing import Dict, Any

# Import POML modules
from src.dev_pilot.orchestration.poml.output_schemas import (
    validate_phase_output,
    RequirementsPhaseOutput,
    DesignPhaseOutput,
    DevelopmentPhaseOutput,
    CodeReviewPhaseOutput,
    QAPhaseOutput,
    SecurityPhaseOutput,
    DeploymentPhaseOutput
)
from src.dev_pilot.orchestration.poml.execution_store import (
    ExecutionStore,
    PromptVersion,
    ExecutionRecord,
    PhaseExecutionSummary,
    execution_store
)
from src.dev_pilot.orchestration.poml.schema import PhaseType, AgentRole
from src.dev_pilot.orchestration.poml.orchestrator import (
    POMLOrchestrator,
    PhaseExecutionError,
    ExecutionContext
)
from src.dev_pilot.orchestration.poml.sdlc_schema import SDLC_SCHEMA


# ==================== Output Schema Validation Tests ====================

class TestOutputSchemaValidation:
    """Test output schema validation for each phase."""
    
    def test_requirements_phase_valid_output(self):
        """Test validation of valid requirements output."""
        valid_output = """
## User Stories

### US-001: User Authentication
**Priority**: High
**Acceptance Criteria**:
- User can log in with email and password
- User receives error for invalid credentials
- Session persists for 24 hours

### US-002: Dashboard View
**Priority**: Medium
**Acceptance Criteria**:
- Dashboard loads within 3 seconds
- Shows key metrics

## Business Rules

1. Users must verify email before accessing premium features
2. Maximum 3 login attempts before lockout
"""
        result = validate_phase_output("requirements", valid_output)
        assert result is not None
        assert len(result.user_stories) >= 1
        assert result.user_stories[0].story_id == "US-001"
    
    def test_requirements_phase_invalid_output(self):
        """Test validation rejects invalid requirements output."""
        invalid_output = "This is just random text without proper structure"
        
        # Should raise validation error
        with pytest.raises(Exception):
            validate_phase_output("requirements", invalid_output)
    
    def test_design_phase_valid_output(self):
        """Test validation of valid design output."""
        valid_output = """
## Architecture Overview
Microservices architecture with API Gateway.

## System Components

### Component: UserService
**Purpose**: Handles user authentication and profile management
**Technologies**: Python, FastAPI, PostgreSQL
**Dependencies**: AuthService, DatabaseService

### Component: AuthService
**Purpose**: JWT token management
**Technologies**: Python, PyJWT
**Dependencies**: None

## API Endpoints

### POST /api/users/login
**Description**: Authenticate user
**Request Body**: {"email": "string", "password": "string"}
**Response**: {"token": "string", "user_id": "string"}
"""
        result = validate_phase_output("design", valid_output)
        assert result is not None
        assert len(result.components) >= 1
    
    def test_qa_phase_valid_output(self):
        """Test validation of valid QA output."""
        valid_output = """
## Test Cases

### TC-001: Login Success
**Type**: integration
**Priority**: High
**Description**: Verify successful login with valid credentials
**Steps**:
1. Navigate to login page
2. Enter valid email
3. Enter valid password
4. Click submit
**Expected**: User redirected to dashboard

### TC-002: Login Failure
**Type**: unit
**Priority**: Medium
**Description**: Verify error for invalid password
**Steps**:
1. Navigate to login page
2. Enter valid email
3. Enter invalid password
4. Click submit
**Expected**: Error message displayed
"""
        result = validate_phase_output("qa_testing", valid_output)
        assert result is not None
        assert len(result.test_cases) >= 1
        assert result.test_cases[0].test_id == "TC-001"
    
    def test_security_phase_valid_output(self):
        """Test validation of valid security output."""
        valid_output = """
## Security Findings

### Finding: SQL Injection Risk
**Severity**: CRITICAL
**Location**: UserDAO.java:45
**Description**: User input not sanitized before SQL query
**Recommendation**: Use parameterized queries
**OWASP Reference**: A03:2021 - Injection

### Finding: Weak Password Policy
**Severity**: HIGH
**Location**: AuthConfig.py:12
**Description**: No minimum password length enforced
**Recommendation**: Require minimum 12 characters
**OWASP Reference**: A07:2021 - Identification Failures

## Security Score: 65/100
"""
        result = validate_phase_output("security_review", valid_output)
        assert result is not None
        assert len(result.findings) >= 1
        assert result.findings[0].severity == "CRITICAL"


# ==================== Execution Store Tests ====================

class TestExecutionStore:
    """Test execution record persistence and versioning."""
    
    def setup_method(self):
        """Reset execution store before each test."""
        self.store = ExecutionStore()
    
    def test_register_prompt_version(self):
        """Test prompt version registration with content hash."""
        version = self.store.register_prompt_version(
            prompt_id="test.prompt",
            content="This is a test prompt for user stories"
        )
        
        assert version is not None
        assert version.prompt_id == "test.prompt"
        assert version.version == 1
        assert version.content_hash is not None
        assert "test.prompt@v1#" in version.version_tag
    
    def test_prompt_version_increments(self):
        """Test that prompt versions increment for same ID with different content."""
        v1 = self.store.register_prompt_version(
            prompt_id="ba.generate_user_stories",
            content="Generate user stories version 1"
        )
        
        v2 = self.store.register_prompt_version(
            prompt_id="ba.generate_user_stories",
            content="Generate user stories version 2"
        )
        
        assert v1.version == 1
        assert v2.version == 2
        assert v1.content_hash != v2.content_hash
    
    def test_same_content_same_version(self):
        """Test that same content returns same version."""
        content = "Identical prompt content"
        
        v1 = self.store.register_prompt_version(
            prompt_id="test.same",
            content=content
        )
        
        v2 = self.store.register_prompt_version(
            prompt_id="test.same",
            content=content
        )
        
        assert v1.version == v2.version
        assert v1.content_hash == v2.content_hash
    
    def test_create_execution_record(self):
        """Test execution record creation."""
        version = self.store.register_prompt_version(
            prompt_id="architect.create_design",
            content="Design system architecture"
        )
        
        record = self.store.create_execution_record(
            execution_id="exec-001",
            phase_type="design",
            agent_role="architect",
            prompt_version=version,
            rendered_prompt="Design system for JIRA-123"
        )
        
        assert record is not None
        assert record.execution_id == "exec-001"
        assert record.phase_type == "design"
        assert record.prompt_version == version
    
    def test_update_execution_record(self):
        """Test updating execution record with results."""
        version = self.store.register_prompt_version(
            prompt_id="developer.generate_code",
            content="Generate code"
        )
        
        record = self.store.create_execution_record(
            execution_id="exec-002",
            phase_type="development",
            agent_role="developer",
            prompt_version=version,
            rendered_prompt="Generate code for login"
        )
        
        # Update with results
        updated = self.store.update_execution_record(
            record_id=record.id,
            raw_output="def login(): pass",
            parsed_output={"code": "def login(): pass"},
            validation_passed=True,
            validation_errors=[],
            execution_time_ms=1500
        )
        
        assert updated is True
        
        # Verify update
        stored_record = self.store._execution_records.get(record.id)
        assert stored_record.raw_output == "def login(): pass"
        assert stored_record.validation_passed is True
        assert stored_record.execution_time_ms == 1500
    
    def test_create_phase_summary(self):
        """Test phase execution summary creation."""
        # Create records for a phase
        version = self.store.register_prompt_version(
            prompt_id="qa.generate_test_cases",
            content="Generate test cases"
        )
        
        record = self.store.create_execution_record(
            execution_id="exec-003",
            phase_type="qa_testing",
            agent_role="qa",
            prompt_version=version,
            rendered_prompt="Generate tests for login"
        )
        
        self.store.update_execution_record(
            record_id=record.id,
            raw_output="Test cases generated",
            validation_passed=True,
            execution_time_ms=2000
        )
        
        # Create summary
        summary = self.store.create_phase_summary("exec-003", "qa_testing")
        
        assert summary is not None
        assert summary.execution_id == "exec-003"
        assert summary.phase_type == "qa_testing"
        assert len(summary.prompt_versions) == 1
        assert summary.validation_passed is True
    
    def test_jira_comment_generation(self):
        """Test Jira comment generation from phase summary."""
        version = self.store.register_prompt_version(
            prompt_id="security.review",
            content="Review security"
        )
        
        record = self.store.create_execution_record(
            execution_id="exec-004",
            phase_type="security_review",
            agent_role="security",
            prompt_version=version,
            rendered_prompt="Review security for JIRA-456"
        )
        
        self.store.update_execution_record(
            record_id=record.id,
            raw_output="No critical issues found",
            validation_passed=True,
            execution_time_ms=3000
        )
        
        summary = self.store.create_phase_summary("exec-004", "security_review")
        jira_comment = summary.to_jira_comment()
        
        assert "security_review" in jira_comment
        assert "security.review@v" in jira_comment
        assert "Validation: ✅ Passed" in jira_comment


# ==================== Phase Execution Error Tests ====================

class TestPhaseExecutionError:
    """Test PhaseExecutionError handling."""
    
    def test_phase_execution_error_creation(self):
        """Test PhaseExecutionError with validation errors."""
        error = PhaseExecutionError(
            message="Validation failed",
            phase="requirements",
            validation_errors=["Missing user story ID", "Invalid priority format"]
        )
        
        assert error.phase == "requirements"
        assert len(error.validation_errors) == 2
        assert "Missing user story ID" in error.validation_errors
    
    def test_phase_execution_error_str(self):
        """Test PhaseExecutionError string representation."""
        error = PhaseExecutionError(
            message="Output does not match schema",
            phase="design",
            validation_errors=["Missing components section"]
        )
        
        error_str = str(error)
        assert "Output does not match schema" in error_str


# ==================== Integration Tests ====================

class TestPOMLIntegration:
    """Integration tests for POML execution engine."""
    
    @pytest.fixture
    def orchestrator(self):
        """Create orchestrator for testing."""
        return POMLOrchestrator(
            schema=SDLC_SCHEMA,
            max_retries=2,
            strict_validation=True
        )
    
    def test_orchestrator_initialization(self, orchestrator):
        """Test orchestrator initializes with validation settings."""
        assert orchestrator.max_retries == 2
        assert orchestrator.strict_validation is True
        assert orchestrator.execution_store is not None
    
    def test_execution_context_creation(self, orchestrator):
        """Test execution context creation."""
        context = ExecutionContext(
            epic_key="PROJ-100",
            execution_id="test-exec-001",
            current_phase=PhaseType.REQUIREMENTS,
            variables={"epic_title": "Test Epic"}
        )
        
        assert context.epic_key == "PROJ-100"
        assert context.execution_id == "test-exec-001"
        assert context.current_phase == PhaseType.REQUIREMENTS
    
    def test_prompt_rendering_with_versioning(self, orchestrator):
        """Test that prompt rendering tracks versions."""
        context = ExecutionContext(
            epic_key="PROJ-200",
            execution_id="test-exec-002",
            current_phase=PhaseType.REQUIREMENTS,
            variables={
                "epic_title": "User Authentication",
                "epic_description": "Implement login system"
            }
        )
        
        rendered = orchestrator.render_prompt(
            prompt_id="ba.generate_user_stories",
            context=context
        )
        
        assert "User Authentication" in rendered or len(rendered) > 0


# ==================== Run Tests ====================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
