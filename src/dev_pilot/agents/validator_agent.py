"""
Validator Agent using LangGraph

This agent validates and checks:
1. Requirements fetched from Jira are valid and complete
2. No duplicate stories, designs, or tasks are created
3. Workflow flows are correct and sequential
4. Data integrity across phases
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, TypedDict, Annotated
from loguru import logger
import json
import hashlib

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver


class ValidationStatus(Enum):
    """Validation result status"""
    VALID = "valid"
    INVALID = "invalid"
    WARNING = "warning"
    DUPLICATE = "duplicate"
    SKIPPED = "skipped"


class ValidationCategory(Enum):
    """Categories of validation"""
    REQUIREMENTS = "requirements"
    USER_STORY = "user_story"
    DESIGN = "design"
    CODE = "code"
    TEST = "test"
    WORKFLOW = "workflow"


@dataclass
class ValidationResult:
    """Result of a validation check"""
    category: ValidationCategory
    status: ValidationStatus
    message: str
    item_id: Optional[str] = None
    details: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "category": self.category.value,
            "status": self.status.value,
            "message": self.message,
            "item_id": self.item_id,
            "details": self.details,
            "timestamp": self.timestamp.isoformat()
        }


class ValidatorState(TypedDict):
    """State for the validator graph"""
    # Input data
    epic_key: str
    execution_id: str
    phase: str
    items_to_validate: List[Dict[str, Any]]
    existing_items: List[Dict[str, Any]]
    requirements: str
    
    # Validation tracking
    validation_results: List[Dict[str, Any]]
    duplicates_found: List[Dict[str, Any]]
    valid_items: List[Dict[str, Any]]
    invalid_items: List[Dict[str, Any]]
    
    # Control flow
    current_step: str
    should_proceed: bool
    error_message: Optional[str]
    
    # Hash cache for duplicate detection
    item_hashes: Dict[str, str]


class ValidatorAgent:
    """
    LangGraph-based Validator Agent for SDLC workflow validation.
    
    Responsibilities:
    1. Validate requirements from Jira are complete
    2. Detect and prevent duplicate story/design/task creation
    3. Ensure workflow phases execute in correct order
    4. Validate data integrity and format
    """
    
    def __init__(self, jira_service: Any = None):
        self.jira = jira_service
        self.graph = self._build_graph()
        self._hash_cache: Dict[str, Dict[str, str]] = {}  # epic_key -> {hash: item_id}
        logger.info("ValidatorAgent initialized with LangGraph")
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph validation workflow"""
        graph_builder = StateGraph(ValidatorState)
        
        # Add nodes
        graph_builder.add_node("initialize", self._initialize_validation)
        graph_builder.add_node("validate_requirements", self._validate_requirements)
        graph_builder.add_node("check_duplicates", self._check_duplicates)
        graph_builder.add_node("validate_format", self._validate_format)
        graph_builder.add_node("validate_workflow", self._validate_workflow)
        graph_builder.add_node("finalize", self._finalize_validation)
        
        # Add edges
        graph_builder.add_edge(START, "initialize")
        graph_builder.add_edge("initialize", "validate_requirements")
        graph_builder.add_edge("validate_requirements", "check_duplicates")
        graph_builder.add_edge("check_duplicates", "validate_format")
        graph_builder.add_edge("validate_format", "validate_workflow")
        graph_builder.add_edge("validate_workflow", "finalize")
        graph_builder.add_edge("finalize", END)
        
        # Compile with memory for checkpointing
        memory = MemorySaver()
        return graph_builder.compile(checkpointer=memory)
    
    # ==================== Graph Nodes ====================
    
    def _initialize_validation(self, state: ValidatorState) -> Dict[str, Any]:
        """Initialize the validation process"""
        logger.info(f"Initializing validation for epic: {state.get('epic_key')}, phase: {state.get('phase')}")
        
        return {
            "current_step": "initialize",
            "validation_results": [],
            "duplicates_found": [],
            "valid_items": [],
            "invalid_items": [],
            "item_hashes": {},
            "should_proceed": True,
            "error_message": None
        }
    
    def _validate_requirements(self, state: ValidatorState) -> Dict[str, Any]:
        """Validate requirements from Jira"""
        results = list(state.get("validation_results", []))
        requirements = state.get("requirements", "")
        epic_key = state.get("epic_key", "")
        
        # Normalize requirements to string (may be ADF dict from Jira API)
        if isinstance(requirements, dict):
            try:
                parts = []
                for block in requirements.get("content", []):
                    for inline in block.get("content", []):
                        if inline.get("type") == "text":
                            parts.append(inline.get("text", ""))
                requirements = "\n".join(parts) if parts else ""
            except Exception:
                requirements = str(requirements)
        elif not isinstance(requirements, str):
            requirements = str(requirements) if requirements else ""
        
        # Check if requirements exist
        if not requirements or not requirements.strip():
            results.append(ValidationResult(
                category=ValidationCategory.REQUIREMENTS,
                status=ValidationStatus.INVALID,
                message="Requirements are empty or missing",
                item_id=epic_key,
                details={"epic_key": epic_key}
            ).to_dict())
            return {
                "current_step": "validate_requirements",
                "validation_results": results,
                "should_proceed": False,
                "error_message": "Requirements are empty"
            }
        
        # Check minimum length
        if len(requirements.strip()) < 50:
            results.append(ValidationResult(
                category=ValidationCategory.REQUIREMENTS,
                status=ValidationStatus.WARNING,
                message="Requirements are too short (< 50 chars), may lack detail",
                item_id=epic_key,
                details={"length": len(requirements)}
            ).to_dict())
        else:
            results.append(ValidationResult(
                category=ValidationCategory.REQUIREMENTS,
                status=ValidationStatus.VALID,
                message="Requirements validated successfully",
                item_id=epic_key,
                details={"length": len(requirements)}
            ).to_dict())
        
        logger.info(f"Requirements validation complete: {len(requirements)} chars")
        
        return {
            "current_step": "validate_requirements",
            "validation_results": results,
            "should_proceed": True
        }
    
    def _check_duplicates(self, state: ValidatorState) -> Dict[str, Any]:
        """Check for duplicate items using content hashing"""
        results = list(state.get("validation_results", []))
        items = state.get("items_to_validate", [])
        existing = state.get("existing_items", [])
        epic_key = state.get("epic_key", "")
        phase = state.get("phase", "")
        
        duplicates_found = []
        valid_items = []
        item_hashes = {}
        
        # Build hash map of existing items
        existing_hashes = {}
        for item in existing:
            item_hash = self._compute_item_hash(item, phase)
            existing_hashes[item_hash] = item.get("key") or item.get("id") or str(item)
        
        # Check new items for duplicates
        for item in items:
            item_hash = self._compute_item_hash(item, phase)
            item_id = item.get("id") or item.get("title", "")[:30]
            
            # Check against existing items
            if item_hash in existing_hashes:
                duplicates_found.append({
                    "new_item": item,
                    "existing_id": existing_hashes[item_hash],
                    "hash": item_hash
                })
                results.append(ValidationResult(
                    category=self._get_category_for_phase(phase),
                    status=ValidationStatus.DUPLICATE,
                    message=f"Duplicate detected: matches existing {existing_hashes[item_hash]}",
                    item_id=item_id,
                    details={"existing_id": existing_hashes[item_hash]}
                ).to_dict())
                logger.warning(f"Duplicate found: {item_id} matches {existing_hashes[item_hash]}")
            
            # Check against items in current batch
            elif item_hash in item_hashes:
                duplicates_found.append({
                    "new_item": item,
                    "existing_id": item_hashes[item_hash],
                    "hash": item_hash
                })
                results.append(ValidationResult(
                    category=self._get_category_for_phase(phase),
                    status=ValidationStatus.DUPLICATE,
                    message=f"Duplicate in batch: matches {item_hashes[item_hash]}",
                    item_id=item_id,
                    details={"duplicate_of": item_hashes[item_hash]}
                ).to_dict())
                logger.warning(f"Batch duplicate found: {item_id}")
            
            else:
                # New unique item
                item_hashes[item_hash] = item_id
                valid_items.append(item)
                results.append(ValidationResult(
                    category=self._get_category_for_phase(phase),
                    status=ValidationStatus.VALID,
                    message="Item is unique",
                    item_id=item_id,
                    details={"hash": item_hash[:16]}
                ).to_dict())
        
        logger.info(f"Duplicate check: {len(valid_items)} unique, {len(duplicates_found)} duplicates")
        
        return {
            "current_step": "check_duplicates",
            "validation_results": results,
            "duplicates_found": duplicates_found,
            "valid_items": valid_items,
            "item_hashes": item_hashes
        }
    
    def _validate_format(self, state: ValidatorState) -> Dict[str, Any]:
        """Validate item format and required fields"""
        results = list(state.get("validation_results", []))
        valid_items = list(state.get("valid_items", []))
        invalid_items = []
        phase = state.get("phase", "")
        
        validated_items = []
        
        for item in valid_items:
            validation_errors = self._check_item_format(item, phase)
            item_id = item.get("id") or item.get("title", "")[:30]
            
            if validation_errors:
                invalid_items.append({
                    "item": item,
                    "errors": validation_errors
                })
                results.append(ValidationResult(
                    category=self._get_category_for_phase(phase),
                    status=ValidationStatus.INVALID,
                    message=f"Format validation failed: {', '.join(validation_errors)}",
                    item_id=item_id,
                    details={"errors": validation_errors}
                ).to_dict())
                logger.warning(f"Format invalid for {item_id}: {validation_errors}")
            else:
                validated_items.append(item)
        
        logger.info(f"Format validation: {len(validated_items)} valid, {len(invalid_items)} invalid")
        
        return {
            "current_step": "validate_format",
            "validation_results": results,
            "valid_items": validated_items,
            "invalid_items": invalid_items
        }
    
    def _validate_workflow(self, state: ValidatorState) -> Dict[str, Any]:
        """Validate workflow sequencing and dependencies"""
        results = list(state.get("validation_results", []))
        phase = state.get("phase", "")
        existing = state.get("existing_items", [])
        
        # Define phase dependencies
        phase_dependencies = {
            "user_stories": ["requirements"],
            "design": ["user_stories"],
            "development": ["design"],
            "testing": ["development"],
            "security_review": ["development"],
            "deployment": ["testing", "security_review"]
        }
        
        dependencies = phase_dependencies.get(phase, [])
        
        # For phases that require previous outputs
        if dependencies and phase in ["design", "development", "testing"]:
            if not existing:
                results.append(ValidationResult(
                    category=ValidationCategory.WORKFLOW,
                    status=ValidationStatus.WARNING,
                    message=f"Phase '{phase}' running without data from previous phase",
                    details={"dependencies": dependencies}
                ).to_dict())
        else:
            results.append(ValidationResult(
                category=ValidationCategory.WORKFLOW,
                status=ValidationStatus.VALID,
                message=f"Workflow sequence valid for phase '{phase}'",
                details={"phase": phase}
            ).to_dict())
        
        return {
            "current_step": "validate_workflow",
            "validation_results": results
        }
    
    def _finalize_validation(self, state: ValidatorState) -> Dict[str, Any]:
        """Finalize validation and determine if workflow should proceed"""
        results = state.get("validation_results", [])
        duplicates = state.get("duplicates_found", [])
        valid_items = state.get("valid_items", [])
        invalid_items = state.get("invalid_items", [])
        
        # Count validation statuses
        status_counts = {}
        for result in results:
            status = result.get("status", "unknown")
            status_counts[status] = status_counts.get(status, 0) + 1
        
        # Determine if we should proceed
        should_proceed = True
        error_message = None
        
        if status_counts.get("invalid", 0) > 0:
            should_proceed = False
            error_message = f"Validation failed: {status_counts.get('invalid')} invalid items"
        
        if not valid_items and state.get("items_to_validate"):
            should_proceed = False
            error_message = "No valid items after validation"
        
        logger.info(f"Validation complete: proceed={should_proceed}, valid={len(valid_items)}, duplicates={len(duplicates)}")
        
        return {
            "current_step": "finalize",
            "should_proceed": should_proceed,
            "error_message": error_message
        }
    
    # ==================== Helper Methods ====================
    
    def _compute_item_hash(self, item: Dict[str, Any], phase: str) -> str:
        """Compute a hash for an item to detect duplicates"""
        # Select key fields based on phase
        if phase == "user_stories":
            content = f"{item.get('title', '')}{item.get('description', '')}"
        elif phase == "design":
            content = f"{item.get('title', '')}{item.get('content', '')[:500]}"
        elif phase == "development":
            content = f"{item.get('filename', '')}{item.get('code', '')[:500]}"
        else:
            content = json.dumps(item, sort_keys=True, default=str)
        
        # Normalize and hash
        normalized = content.lower().strip()
        return hashlib.sha256(normalized.encode()).hexdigest()
    
    def _get_category_for_phase(self, phase: str) -> ValidationCategory:
        """Map phase to validation category"""
        mapping = {
            "requirements": ValidationCategory.REQUIREMENTS,
            "user_stories": ValidationCategory.USER_STORY,
            "design": ValidationCategory.DESIGN,
            "development": ValidationCategory.CODE,
            "testing": ValidationCategory.TEST,
            "security_review": ValidationCategory.CODE,
            "deployment": ValidationCategory.WORKFLOW
        }
        return mapping.get(phase, ValidationCategory.WORKFLOW)
    
    def _check_item_format(self, item: Dict[str, Any], phase: str) -> List[str]:
        """Check if item has required fields for the phase"""
        errors = []
        
        if phase == "user_stories":
            if not item.get("title"):
                errors.append("Missing title")
            if not item.get("description"):
                errors.append("Missing description")
            if not item.get("acceptance_criteria"):
                errors.append("Missing acceptance_criteria")
        
        elif phase == "design":
            if not item.get("title"):
                errors.append("Missing title")
            if not item.get("content"):
                errors.append("Missing content")
        
        elif phase == "development":
            if not item.get("filename"):
                errors.append("Missing filename")
            if not item.get("code"):
                errors.append("Missing code")
        
        return errors
    
    # ==================== Public API ====================
    
    async def validate(
        self,
        epic_key: str,
        execution_id: str,
        phase: str,
        items_to_validate: List[Dict[str, Any]],
        existing_items: Optional[List[Dict[str, Any]]] = None,
        requirements: str = ""
    ) -> Dict[str, Any]:
        """
        Run full validation on items before creating in Jira.
        
        Args:
            epic_key: The Jira Epic key
            execution_id: Workflow execution ID
            phase: Current SDLC phase
            items_to_validate: New items to be created
            existing_items: Already existing items to check against
            requirements: Original requirements text
            
        Returns:
            Validation result with valid_items, duplicates, and should_proceed flag
        """
        initial_state: ValidatorState = {
            "epic_key": epic_key,
            "execution_id": execution_id,
            "phase": phase,
            "items_to_validate": items_to_validate,
            "existing_items": existing_items or [],
            "requirements": requirements,
            "validation_results": [],
            "duplicates_found": [],
            "valid_items": [],
            "invalid_items": [],
            "current_step": "",
            "should_proceed": True,
            "error_message": None,
            "item_hashes": {}
        }
        
        # Run the validation graph
        config = {"configurable": {"thread_id": f"{epic_key}_{execution_id}"}}
        
        try:
            final_state = await self._run_graph_async(initial_state, config)
            
            return {
                "success": True,
                "should_proceed": final_state.get("should_proceed", False),
                "valid_items": final_state.get("valid_items", []),
                "duplicates_found": final_state.get("duplicates_found", []),
                "invalid_items": final_state.get("invalid_items", []),
                "validation_results": final_state.get("validation_results", []),
                "error_message": final_state.get("error_message")
            }
        except Exception as e:
            logger.error(f"Validation failed: {e}")
            return {
                "success": False,
                "should_proceed": False,
                "error_message": str(e),
                "valid_items": [],
                "duplicates_found": [],
                "invalid_items": items_to_validate,
                "validation_results": []
            }
    
    async def _run_graph_async(self, state: ValidatorState, config: Dict) -> Dict[str, Any]:
        """Run the LangGraph synchronously (it's not async by default)"""
        # LangGraph runs synchronously, so we use invoke
        result = self.graph.invoke(state, config)
        return result
    
    async def check_story_duplicates(
        self,
        epic_key: str,
        stories: List[Dict[str, Any]],
        existing_story_keys: List[str] = None
    ) -> Dict[str, Any]:
        """
        Quick check for duplicate user stories.
        
        Args:
            epic_key: The Epic key
            stories: Stories to check
            existing_story_keys: Keys of already created stories
            
        Returns:
            Dict with unique_stories and duplicate_stories
        """
        existing_items = []
        
        # Fetch existing stories from Jira if we have keys
        if existing_story_keys and self.jira:
            for key in existing_story_keys:
                try:
                    result = await self.jira.get_issue(key)
                    if result.get("success"):
                        data = result.get("data", {})
                        existing_items.append({
                            "key": key,
                            "title": data.get("summary", ""),
                            "description": data.get("description", "")
                        })
                except Exception as e:
                    logger.warning(f"Could not fetch story {key}: {e}")
        
        result = await self.validate(
            epic_key=epic_key,
            execution_id="duplicate_check",
            phase="user_stories",
            items_to_validate=stories,
            existing_items=existing_items
        )
        
        return {
            "unique_stories": result.get("valid_items", []),
            "duplicate_stories": [d["new_item"] for d in result.get("duplicates_found", [])],
            "total_checked": len(stories),
            "validation_details": result.get("validation_results", [])
        }
    
    async def check_design_duplicates(
        self,
        epic_key: str,
        designs: List[Dict[str, Any]],
        existing_design_keys: List[str] = None
    ) -> Dict[str, Any]:
        """Quick check for duplicate design documents"""
        existing_items = []
        
        if existing_design_keys and self.jira:
            for key in existing_design_keys:
                try:
                    result = await self.jira.get_issue(key)
                    if result.get("success"):
                        data = result.get("data", {})
                        existing_items.append({
                            "key": key,
                            "title": data.get("summary", ""),
                            "content": data.get("description", "")
                        })
                except Exception as e:
                    logger.warning(f"Could not fetch design {key}: {e}")
        
        result = await self.validate(
            epic_key=epic_key,
            execution_id="duplicate_check",
            phase="design",
            items_to_validate=designs,
            existing_items=existing_items
        )
        
        return {
            "unique_designs": result.get("valid_items", []),
            "duplicate_designs": [d["new_item"] for d in result.get("duplicates_found", [])],
            "total_checked": len(designs)
        }
    
    async def validate_phase_transition(
        self,
        current_phase: str,
        target_phase: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Validate if a phase transition is allowed.
        
        Args:
            current_phase: Current workflow phase
            target_phase: Phase to transition to
            context: Execution context with phase data
            
        Returns:
            Dict with allowed flag and reason
        """
        # Phase order
        phase_order = [
            "requirements", "user_stories", "design", 
            "development", "testing", "security_review", "deployment"
        ]
        
        # Check if phases are valid
        if current_phase not in phase_order or target_phase not in phase_order:
            return {
                "allowed": False,
                "reason": f"Invalid phase: {current_phase} -> {target_phase}"
            }
        
        current_idx = phase_order.index(current_phase)
        target_idx = phase_order.index(target_phase)
        
        # Only allow forward progression or staying in same phase
        if target_idx < current_idx:
            return {
                "allowed": False,
                "reason": f"Cannot go back from {current_phase} to {target_phase}"
            }
        
        # Check if prerequisite data exists
        prerequisites = {
            "user_stories": ["requirements"],
            "design": ["user_stories"],
            "development": ["design"],
            "testing": ["code"],
            "deployment": ["testing"]
        }
        
        required = prerequisites.get(target_phase, [])
        for req in required:
            if req not in context or not context[req]:
                return {
                    "allowed": False,
                    "reason": f"Missing prerequisite: {req} for phase {target_phase}"
                }
        
        return {
            "allowed": True,
            "reason": f"Transition from {current_phase} to {target_phase} is valid"
        }
