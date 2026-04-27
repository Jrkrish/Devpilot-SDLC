import base64
import urllib.request
import os

mermaid_code = """graph TD
    subgraph Input_Layer [Input Layer]
        A1[Web UI / Streamlit] -->|REST / WebSockets| A3[CommanderAgent \\n Intent Parsing]
        A2[File Watcher / Context] --> A3
    end

    Input_Layer --> Orchestration_Layer

    subgraph Orchestration_Layer [Orchestration Layer - Agentic Workflow]
        B1[ValidatorAgent \\n Context & Auth pre-checks] --> B2[Edge Router \\n Conditional branch]
        
        %% Branches
        B2 -->|query| C1[QA Response \\n summarize]
        C1 --> C2((END))
        
        B2 -->|code task| D1[Perception \\n read workspace]
        D1 --> D2[create_plan \\n file edits]
        D2 --> D3[execute \\n run execution_test_engine.py]
        D3 --> D4[validate_outcome \\n run tests]
        
        B2 -->|epic / complex| E1[decompose_goal \\n read Jira/MCP]
        E1 --> E2[Coordinator \\n Reactive loop]
        E2 --> E3[next_subgoal \\n advance]
        E3 --> E4[retry_router \\n auto-fix errors]
        E4 -.->|loop| E2
        
        D4 -.->|feedback| E4
    end

    Orchestration_Layer --> Execution_Layer

    subgraph Execution_Layer [Execution Layer]
        F1[PerceiverAgent \\n AST / Workspace Analysis] <--> F2[PlannerAgent \\n Epic/Task Decomposition]
        F1 --> F3[ActorAgent \\n Code Gen & File I/O]
        F2 --> F4[VerifierAgent \\n Syntax & Coverage Check]
        F3 --> F4
        
        F3 --> F5[Sandbox Environment \\n Docker / Piston]
        F5 --> F6[ResponderAgent \\n System Feedback]
        F4 --> F5
        
        F6 -.-> F7((Task Complete \\n deployed/tested))
    end
    
    style Input_Layer fill:#f9f9f9,stroke:#999,stroke-width:2px;
    style Orchestration_Layer fill:#f0f8ff,stroke:#0066cc,stroke-width:2px;
    style Execution_Layer fill:#f4fff4,stroke:#009933,stroke-width:2px;
"""

# Base64 encode the string
encoded_string = base64.b64encode(mermaid_code.encode("utf-8")).decode("ascii")
url = f"https://mermaid.ink/img/{encoded_string}?bgColor=white"

# Save the image
output_path = "ARCHITECTURE.png"
print(f"Downloading PNG from {url}...")
try:
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req) as response, open(output_path, 'wb') as out_file:
        out_file.write(response.read())
    print(f"Successfully saved to {os.path.abspath(output_path)}")
except Exception as e:
    print(f"Failed to generate PNG: {e}")
