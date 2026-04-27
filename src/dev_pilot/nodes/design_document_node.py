from src.dev_pilot.state.sdlc_state import SDLCState, DesignDocument
from src.dev_pilot.utils.Utility import Utility
from src.dev_pilot.design.compiler import DesignCompiler
from src.dev_pilot.graph.hld_graph_builder import HLDGraphBuilder, HLDGraphExecutor, DEFAULT_HLD_FORMAT
from loguru import logger
import asyncio
import uuid


class DesingDocumentNode:
    """
    Graph Node for the Design Documents.
    
    Now supports three modes:
    1. HLD Workflow (LangGraph) — multi-agent Seek Clarification → Generate → Review loop
    2. Design Compilation Engine — structured functional + technical design
    3. Legacy — direct LLM generation fallback
    """
    
    def __init__(self, model):
        self.llm = model
        self.utility = Utility()
        self.design_compiler = DesignCompiler(model)
        self.hld_executor = None  # Lazy initialization
    
    def create_design_documents(self, state: SDLCState):
        """
        Generates the Design document using the Design Compilation & Preview Engine.
        Produces structured functional + technical design with diagrams,
        consistency validation, and stakeholder-ready previews.
        """
        logger.info("----- Creating Design Documents (Compilation Engine) ----")
        requirements = state.get('requirements', '')
        user_stories = state.get('user_stories', '')
        project_name = state.get('project_name', '')
        design_feedback = None
        
        if 'design_documents' in state:
            design_feedback = state.get('design_documents_feedback', '')

        try:
            # Run the async design compiler in sync context
            loop = asyncio.new_event_loop()
            compilation = loop.run_until_complete(
                self.design_compiler.compile(
                    project_name=project_name,
                    requirements=requirements if isinstance(requirements, list) else [requirements],
                    user_stories=user_stories,
                    feedback=design_feedback,
                )
            )
            loop.close()
            
            # Build the DesignDocument from compilation output
            design_documents = DesignDocument(
                functional=compilation.functional_preview,
                technical=compilation.technical_preview,
            )
            
            logger.info(f"Design compilation successful: "
                        f"{len(compilation.functional_design.pages)} pages, "
                        f"{len(compilation.technical_design.architecture_model.services)} services")
            
            return {
                **state,
                "design_documents": design_documents,
                "technical_documents": compilation.technical_preview,
                "design_compilation": compilation.model_dump(mode="json"),
                "design_diagrams": compilation.diagram_preview,
            }
        except Exception as e:
            logger.warning(f"Design Compiler failed ({e}), falling back to legacy generation")
            return self._create_design_documents_legacy(state)
    
    def _create_design_documents_legacy(self, state: SDLCState):
        """Legacy fallback: generates design docs via direct LLM calls."""
        logger.info("----- Fallback: Creating Design Document (Legacy) ----")
        requirements = state.get('requirements', '')
        user_stories = state.get('user_stories', '')
        project_name = state.get('project_name', '')
        design_feedback = state.get('design_documents_feedback', '')

        functional_documents = self.generate_functional_design(
            project_name=project_name,
            requirements=requirements,
            user_stories=user_stories,
            design_feedback=design_feedback
        )

        technical_documents = self.generate_technical_design(
            project_name=project_name,
            requirements=requirements,
            user_stories=user_stories,
            design_feedback=design_feedback
        )

        design_documents = DesignDocument(
            functional=functional_documents,
            technical=technical_documents
        )

        return {
            **state,
            "design_documents": design_documents,
            "technical_documents": technical_documents
        }
    
    def generate_functional_design(self, project_name, requirements, user_stories, design_feedback):
        """
        Helper method to generate functional design document
        """
        logger.info("----- Creating Functional Design Document ----")
        prompt = f"""
            Create a comprehensive functional design document for {project_name} in Markdown format.
    
            The document should use proper Markdown syntax with headers (# for main titles, ## for sections, etc.), 
            bullet points, tables, and code blocks where appropriate.
            
            Requirements:
            {self.utility.format_list(requirements)}
            
            User Stories:
            {self.utility.format_user_stories(user_stories)}

             {f"When creating this functional design document, please incorporate the following feedback about the requirements: {design_feedback}" if design_feedback else ""}
            
            The functional design document should include the following sections, each with proper Markdown formatting:
            
            # Functional Design Document: {project_name}
            
            ## 1. Introduction and Purpose
            ## 2. Project Scope
            ## 3. User Roles and Permissions
            ## 4. Functional Requirements Breakdown
            ## 5. User Interface Design Guidelines
            ## 6. Business Process Flows
            ## 7. Data Entities and Relationships
            ## 8. Validation Rules
            ## 9. Reporting Requirements
            ## 10. Integration Points
            
            Make sure to maintain proper Markdown formatting throughout the document.
        """
        # invoke the llm
        response = self.llm.invoke(prompt)
        return response.content    
    
    def generate_technical_design(self, project_name, requirements, user_stories, design_feedback):
            """
                Helper method to generate technical design document in Markdown format
            """
            logger.info("----- Creating Technical Design Document ----")
            prompt = f"""
                Create a comprehensive technical design document for {project_name} in Markdown format.
                
                The document should use proper Markdown syntax with headers (# for main titles, ## for sections, etc.), 
                bullet points, tables, code blocks, and diagrams described in text form where appropriate.
                
                Requirements:
                {self.utility.format_list(requirements)}
            
                User Stories:
                {self.utility.format_user_stories(user_stories)}

                {f"When creating this technical design document, please incorporate the following feedback about the requirements: {design_feedback}" if design_feedback else ""}
                
                The technical design document should include the following sections, each with proper Markdown formatting:
                
                # Technical Design Document: {project_name}

                ## 1. System Architecture
                ## 2. Technology Stack and Justification
                ## 3. Database Schema
                ## 4. API Specifications
                ## 5. Security Considerations
                ## 6. Performance Considerations
                ## 7. Scalability Approach
                ## 8. Deployment Strategy
                ## 9. Third-party Integrations
                ## 10. Development, Testing, and Deployment Environments
                
                For any code examples, use ```language-name to specify the programming language.
                For database schemas, represent tables and relationships using Markdown tables.
                Make sure to maintain proper Markdown formatting throughout the document.
            """
            response = self.llm.invoke(prompt)
            return response.content
    
    def review_design_documents(self, state: SDLCState):
        return state
    
    def revise_design_documents(self, state: SDLCState):
        pass
    
    def review_design_documents_router(self, state: SDLCState):
        """
            Evaluates design review is required or not.
        """
        return state.get("design_documents_review_status", "approved")  # default to "approved" if not present
    
    # =====================================================
    # HLD WORKFLOW (LangGraph Multi-Agent Design Phase)
    # =====================================================
    
    def create_hld_workflow(self, state: SDLCState):
        """
        Generates the HLD using the LangGraph-based multi-agent workflow.
        
        Flow: Seek Clarification → Generate HLD → Review & Feedback → (loop)
        
        This runs the full automated HLD workflow (no human-in-the-loop interrupt)
        using the SRS from requirements and user stories as input.
        """
        logger.info("----- Creating HLD via LangGraph Workflow ----")
        
        requirements = state.get('requirements', '')
        user_stories = state.get('user_stories', '')
        project_name = state.get('project_name', '')
        design_feedback = state.get('design_documents_feedback', '')
        
        # Build SRS content from available state
        srs_parts = [f"# {project_name}\n"]
        if requirements:
            if isinstance(requirements, list):
                srs_parts.append("## Requirements\n" + "\n".join(f"- {r}" for r in requirements))
            else:
                srs_parts.append(f"## Requirements\n{requirements}")
        
        if user_stories:
            srs_parts.append(f"## User Stories\n{self.utility.format_user_stories(user_stories)}")
        
        srs_content = "\n\n".join(srs_parts)
        
        # Use stored SRS if available
        if state.get('srs_document'):
            srs_content = state['srs_document']
        
        try:
            # Build and run the HLD graph (fully automated, no interrupt)
            builder = HLDGraphBuilder(llm=self.llm)
            graph = builder.build()  # No interrupt — runs to completion
            executor = HLDGraphExecutor(llm=self.llm, graph=graph)
            
            session_id = f"sdlc-hld-{uuid.uuid4().hex[:8]}"
            
            result = executor.start_design_workflow(
                session_id=session_id,
                srs=srs_content,
                hld_format=DEFAULT_HLD_FORMAT,
                max_iterations=2,
                user_message=(
                    f"Analyze the SRS for '{project_name}' completely and generate HLD. "
                    f"Proceed without asking clarifications."
                    + (f"\nPrevious feedback to incorporate: {design_feedback}" if design_feedback else "")
                ),
            )
            
            hld_content = result.get("current_hld", "")
            gathered_reqs = result.get("gathered_requirements", "")
            review_feedback = result.get("review_feedback", "")
            
            if hld_content:
                # Also create a DesignDocument for backward compatibility
                design_documents = DesignDocument(
                    functional=hld_content,
                    technical=hld_content,  # HLD covers both
                )
                
                logger.info(f"HLD workflow completed: iteration={result.get('iteration', 0)}, status={result.get('status')}")
                
                return {
                    **state,
                    "design_documents": design_documents,
                    "technical_documents": hld_content,
                    "hld_document": hld_content,
                    "hld_gathered_requirements": gathered_reqs,
                    "hld_review_feedback": review_feedback,
                    "hld_iteration": result.get("iteration", 0),
                    "hld_phase": result.get("phase", "complete"),
                }
            else:
                logger.warning("HLD workflow produced no content, falling back to compilation engine")
                return self.create_design_documents(state)
                
        except Exception as e:
            logger.warning(f"HLD Workflow failed ({e}), falling back to compilation engine")
            return self.create_design_documents(state)
    