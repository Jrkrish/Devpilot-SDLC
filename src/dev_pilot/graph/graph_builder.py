from langgraph.graph import StateGraph,START, END
from src.dev_pilot.state.sdlc_state import SDLCState
from src.dev_pilot.nodes.project_requirement_node import ProjectRequirementNode
from src.dev_pilot.nodes.design_document_node import DesingDocumentNode
from src.dev_pilot.nodes.coding_node import CodingNode
from src.dev_pilot.nodes.deployment_node import DeploymentNode
from src.dev_pilot.nodes.markdown_node import MarkdownArtifactsNode
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.runnables.graph import MermaidDrawMethod

class GraphBuilder:
    
    def __init__(self, llm, design_llm=None, testing_llm=None, use_hld_workflow=False, fast_testing=False):
        self.llm = llm
        self.design_llm = design_llm or llm  # Use design-specific LLM if provided
        self.testing_llm = testing_llm or llm  # Use testing-specific LLM if provided
        self.use_hld_workflow = use_hld_workflow  # Use LangGraph HLD workflow for design phase
        self.fast_testing = fast_testing  # Merge testing steps 1+2 and 3+4 to reduce latency
        self.graph_builder = StateGraph(SDLCState)
        self.memory = MemorySaver()
                
    
    def build_sdlc_graph(self):
        """
            Configure the graph by adding nodes, edges.
            
            If use_hld_workflow=True, the design phase uses the LangGraph-based
            multi-agent HLD workflow (Seek Clarification → Generate HLD → Review).
        """
        
        self.project_requirement_node = ProjectRequirementNode(self.llm)
        self.design_document_node = DesingDocumentNode(self.design_llm)
        self.coding_node = CodingNode(self.llm, testing_llm=self.testing_llm, fast_testing=self.fast_testing)
        self.deployment_node = DeploymentNode(self.llm)
        self.markdown_node = MarkdownArtifactsNode()
        
        ## Nodes
        self.graph_builder.add_node("initialize_project", self.project_requirement_node.initialize_project)
        self.graph_builder.add_node("get_user_requirements", self.project_requirement_node.get_user_requirements)
        
        self.graph_builder.add_node("generate_user_stories", self.project_requirement_node.generate_user_stories)
        self.graph_builder.add_node("review_user_stories", self.project_requirement_node.review_user_stories)
        self.graph_builder.add_node("revise_user_stories", self.project_requirement_node.revise_user_stories)
        
        # Design Phase: use HLD workflow or compilation engine
        if self.use_hld_workflow:
            self.graph_builder.add_node("create_design_documents", self.design_document_node.create_hld_workflow)
        else:
            self.graph_builder.add_node("create_design_documents", self.design_document_node.create_design_documents)
        self.graph_builder.add_node("review_design_documents", self.design_document_node.review_design_documents)
        self.graph_builder.add_node("revise_design_documents", self.design_document_node.revise_design_documents)
        
        # Coding Phase (includes security review in code review)
        self.graph_builder.add_node("generate_code", self.coding_node.generate_code)
        self.graph_builder.add_node("code_review", self.coding_node.code_review)
        self.graph_builder.add_node("fix_code", self.coding_node.fix_code)
       
        # Testing Phase – Real-world 5-step workflow
        self.graph_builder.add_node("requirement_analysis", self.coding_node.requirement_analysis)
        self.graph_builder.add_node("write_test_cases", self.coding_node.write_test_cases)
        self.graph_builder.add_node("manual_testing", self.coding_node.manual_testing)
        self.graph_builder.add_node("automation_testing", self.coding_node.automation_testing)
        self.graph_builder.add_node("bug_reporting", self.coding_node.bug_reporting)
        self.graph_builder.add_node("review_test_cases", self.coding_node.review_test_cases)
        self.graph_builder.add_node("revise_test_cases", self.coding_node.revise_test_cases)
        
        # Deployment Phase – Multi-Agent IaC Workflow
        self.graph_builder.add_node("gather_deployment_info", self.deployment_node.gather_deployment_info)
        self.graph_builder.add_node("generate_iac_scripts", self.deployment_node.generate_iac_scripts)
        self.graph_builder.add_node("review_iac_scripts", self.deployment_node.review_iac_scripts)
        self.graph_builder.add_node("finalize_deployment", self.deployment_node.finalize_deployment)
        self.graph_builder.add_node("download_artifacts", self.markdown_node.generate_markdown_artifacts)
        
        
        ## Edges
        self.graph_builder.add_edge(START,"initialize_project")
        self.graph_builder.add_edge("initialize_project","get_user_requirements")
        self.graph_builder.add_edge("get_user_requirements","generate_user_stories")
        self.graph_builder.add_edge("generate_user_stories","review_user_stories") 
        self.graph_builder.add_conditional_edges(
            "review_user_stories",
            self.project_requirement_node.review_user_stories_router,
            {
                "approved": "create_design_documents",
                "feedback": "revise_user_stories"
            }
        )
        self.graph_builder.add_edge("revise_user_stories","generate_user_stories")
        self.graph_builder.add_edge("create_design_documents","review_design_documents")
        self.graph_builder.add_conditional_edges(
            "review_design_documents",
            self.design_document_node.review_design_documents_router,
            {
                "approved": "generate_code",
                "feedback": "revise_design_documents"
            }
        )
        self.graph_builder.add_edge("revise_design_documents","create_design_documents")
        
        # Coding Phase - code review includes security review
        self.graph_builder.add_edge("generate_code","code_review")
        self.graph_builder.add_conditional_edges(
            "code_review",
            self.coding_node.code_review_router,
            {
                "approved": "requirement_analysis",
                "feedback": "fix_code"
            }
        )
        self.graph_builder.add_edge("fix_code","generate_code")
        
        # Testing Phase – 5-step real-world workflow
        # Step 1: Requirement Analysis → Step 2: Write Test Cases → Step 3: Manual Testing
        # → Step 4: Automation Testing → Step 5: Bug Reporting → Human Review
        self.graph_builder.add_edge("requirement_analysis", "write_test_cases")
        self.graph_builder.add_edge("write_test_cases", "manual_testing")
        self.graph_builder.add_edge("manual_testing", "automation_testing")
        self.graph_builder.add_edge("automation_testing", "bug_reporting")
        self.graph_builder.add_edge("bug_reporting", "review_test_cases")
        self.graph_builder.add_conditional_edges(
            "review_test_cases",
            self.coding_node.review_test_cases_router,
            {
                "approved": "gather_deployment_info",
                "feedback": "revise_test_cases"
            }
        )
        self.graph_builder.add_edge("revise_test_cases", "write_test_cases")
        
        # Deployment Phase – Multi-Agent IaC Workflow
        # DevOps Consultant → DevOps Engineer → DevOps Lead → (loop or finalize)
        self.graph_builder.add_edge("gather_deployment_info", "generate_iac_scripts")
        self.graph_builder.add_edge("generate_iac_scripts", "review_iac_scripts")
        self.graph_builder.add_conditional_edges(
            "review_iac_scripts",
            self.deployment_node.review_router,
            {
                "approved": "finalize_deployment",
                "enhance": "generate_iac_scripts"
            }
        )
        self.graph_builder.add_edge("finalize_deployment", "download_artifacts")
        self.graph_builder.add_edge("download_artifacts", END)
         
        
    def setup_graph(self):
        """
        Sets up the graph
        """
        self.build_sdlc_graph()
        return self.graph_builder.compile(
            interrupt_before=[
                'get_user_requirements',
                'review_user_stories',
                'review_design_documents',
                'code_review',
                'review_test_cases'
            ],checkpointer=self.memory
        )
        
             
    # def setup_graph(self):
    #     """
    #     Sets up the graph
    #     """
    #     self.build_sdlc_graph()
    #     graph =self.graph_builder.compile(
    #         interrupt_before=[
    #             'get_user_requirements',
    #             'review_user_stories',
    #             'review_design_documents',
    #             'code_review',
    #             'security_review',
    #             'review_test_cases',
    #             'qa_review'
    #         ],checkpointer=self.memory
    #     )
    #     self.save_graph_image(graph)         
    #     return graph
    
    
    def save_graph_image(self,graph):
        # Generate the PNG image
        img_data = graph.get_graph().draw_mermaid_png(
            draw_method=MermaidDrawMethod.API
            )

        # Save the image to a file
        graph_path = "workflow_graph.png"
        with open(graph_path, "wb") as f:
            f.write(img_data)        
            
        