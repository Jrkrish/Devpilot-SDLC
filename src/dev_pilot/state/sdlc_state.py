from pydantic import BaseModel, Field
from typing import TypedDict, Any, Dict, Literal, Optional
import json
import src.dev_pilot.utils.constants as const

    
class UserStories(BaseModel):
    id: int = Field(...,description="The unique identifier of the user story")
    title: str = Field(...,description="The title of the user story")
    description: str = Field(...,description="The description of the user story")
    priority: int = Field(...,description="The priority of the user story")
    acceptance_criteria: str = Field(...,description="The acceptance criteria of the user story")

class UserStoryList(BaseModel):
    user_stories: list[UserStories]

class DesignDocument(BaseModel):
    functional: str = Field(..., description="Holds the functional design Document")
    technical: str = Field(..., description="Holds the technical design Document")
   
class SDLCState(TypedDict):
    """
    Represents the structure of the state used in the SDLC graph

    """    
    next_node: str = const.PROJECT_INITILIZATION
    project_name: str
    requirements: list[str]
    user_stories: UserStoryList
    user_stories_feedback: str
    user_stories_review_status: str
    design_documents: DesignDocument
    design_documents_feedback: str
    design_documents_review_status: str
    # HLD Workflow fields (LangGraph-based design phase)
    hld_gathered_requirements: str    # JSON of gathered requirements from Lead Architect
    hld_document: str                 # Generated HLD markdown content
    hld_review_feedback: str          # Review feedback from Design Authority
    hld_iteration: int                # HLD review iteration count
    hld_phase: str                    # Current HLD workflow phase
    srs_document: str                 # Full SRS document content
    code_generated: str
    code_review_comments: str
    code_review_feedback: str
    code_review_status: str
    security_recommendations: str
    security_review_comments: str
    security_review_status: str
    test_cases: str
    test_case_review_status: str
    test_case_review_feedback: str
    requirement_analysis: str
    manual_testing_results: str
    automation_testing_results: str
    bug_report: str
    qa_testing_comments: str
    qa_testing_status: str
    qa_testing_feedback: str
    deployment_plan: str
    deployment_scripts: str
    deployment_review_feedback: str
    deployment_iteration: int
    deployment_status: str
    deployment_feedback: str          # review summary only (not scripts)
    deployment_scripts_final: str     # scripts blob for UI/downstream use
    execution_preview: dict[str, Any]
    artifacts: dict[str, str]
    
    
    
class CustomEncoder(json.JSONEncoder):
    def default(self, obj):
        # Check if the object is any kind of Pydantic model
        if isinstance(obj, BaseModel):
            return obj.model_dump()
        # Or check for specific classes if needed
        # if isinstance(obj, UserStories) or isinstance(obj, DesignDocument):
        #     return obj.model_dump()
        return super().default(obj)
    

    