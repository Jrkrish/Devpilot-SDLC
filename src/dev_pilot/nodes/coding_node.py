from src.dev_pilot.state.sdlc_state import SDLCState, UserStoryList
from src.dev_pilot.utils.Utility import Utility
from loguru import logger
import re


class CodingNode:
    """
    Graph Node for the Coding Phase
    Handles code generation with integrated security review, and testing with integrated QA.
    Now with advanced language detection — generates code in the language specified
    by the requirements rather than always defaulting to Python.
    """
    
    # Explicit language patterns to detect from requirements text
    LANGUAGE_PATTERNS = {
        "python": [
            r'\bin\s+python\b', r'\busing\s+python\b', r'\bpython\s+(?:code|project|application|program|script|game|app)\b',
            r'\b(?:implement|design|create|build|develop|write|make)\b.*\bin\s+python\b',
            r'\bpython\b',
        ],
        "javascript": [
            r'\bin\s+javascript\b', r'\busing\s+javascript\b', r'\bnode\.?js\b', r'\bvanilla\s+js\b',
        ],
        "typescript": [
            r'\bin\s+typescript\b', r'\busing\s+typescript\b',
        ],
        "java": [
            r'\bin\s+java\b(?!\s*script)', r'\busing\s+java\b(?!\s*script)', r'\bjava\s+(?:code|project|application)\b',
        ],
        "go": [
            r'\bin\s+(?:go|golang)\b', r'\bgolang\b',
        ],
        "cpp": [
            r'\bin\s+c\+\+\b', r'\bc\+\+\b',
        ],
        "c": [
            r'\bin\s+c\b(?!\+\+)(?!\s*#)', r'\busing\s+c\b(?!\+\+)(?!\s*#)',
        ],
        "rust": [
            r'\bin\s+rust\b', r'\busing\s+rust\b',
        ],
    }
    
    FRAMEWORK_INDICATORS = {
        "python": ["pygame", "flask", "django", "fastapi", "tkinter", "kivy", "numpy", "pandas", "pip"],
        "javascript": ["express", "react", "vue", "npm", "yarn", "electron"],
        "typescript": ["angular", "nestjs", "deno"],
        "java": ["spring", "maven", "gradle", "hibernate", "servlet"],
        "go": ["gin", "echo", "gorilla"],
        "cpp": ["sfml", "sdl", "opengl", "cmake", "qt"],
        "rust": ["cargo", "tokio", "actix"],
    }
    
    # Max lines of code forwarded to manual/automation/bug steps (reduces context bloat)
    CODE_CONTEXT_LINES = 80
    # Number of test cases to generate (lower = faster, higher = more thorough)
    TEST_CASE_COUNT = 10

    def __init__(self, model, testing_llm=None, fast_testing: bool = False):
        self.llm = model
        self.testing_llm = testing_llm or model
        self.utility = Utility()
        # fast_testing=True → merges steps 1+2 and steps 3+4 (3 LLM calls instead of 5)
        self.fast_testing = fast_testing

    # Results longer than this get summarized before bug_reporting (saves ~40% tokens)
    RESULTS_SUMMARY_THRESHOLD = 1500  # chars

    def _summarize_results(self, text: str, label: str) -> str:
        """
        If testing results exceed the threshold, ask the LLM for a compact
        summary (pass/fail counts, key defects, blocked items).
        This cuts the token load on bug_reporting significantly.
        """
        if not text or len(text) <= self.RESULTS_SUMMARY_THRESHOLD:
            return text
        prompt = (
            f"Summarize the following {label} into 10-15 bullet points. "
            "Keep: PASS/FAIL status per TC, any FAIL/BLOCKED reasons, defect descriptions. "
            "Drop: repeated boilerplate, step-by-step narrative, passing test details.\n\n"
            f"{text[:6000]}"  # cap input to avoid runaway context
        )
        try:
            response = self.testing_llm.invoke(prompt)
            logger.info(f"[CodingNode] Summarized {label}: {len(text)} → {len(response.content)} chars")
            return response.content
        except Exception as exc:
            logger.warning(f"[CodingNode] Summary failed for {label}: {exc} — using original")
            return text

    def _trim_code(self, code: str) -> str:
        """
        Return a trimmed code snippet for use in later testing steps.
        Steps 3-5 only need enough context to understand structure —
        they don't need the full implementation repeated every time.
        """
        lines = code.splitlines()
        if len(lines) <= self.CODE_CONTEXT_LINES:
            return code
        trimmed = lines[:self.CODE_CONTEXT_LINES]
        trimmed.append(f"\n... [{len(lines) - self.CODE_CONTEXT_LINES} more lines — see full code in Step 2 context]")
        return "\n".join(trimmed)
    
    def _detect_language_from_requirements(self, requirements, user_stories) -> str:
        """
        Detect the target programming language from requirements and user stories.
        
        Priority:
        1. Explicit language mentions ("in python", "using java")
        2. Framework-based detection (pygame, flask, spring, etc.)
        3. Default to Python
        """
        # Build combined text for scanning
        req_text = ""
        if isinstance(requirements, str):
            req_text = requirements
        elif isinstance(requirements, list):
            req_text = " ".join(str(r) for r in requirements)
        
        stories_text = ""
        if user_stories:
            stories_text = self.utility.format_user_stories(user_stories) if not isinstance(user_stories, str) else user_stories
        
        combined = f"{req_text} {stories_text}".lower()
        
        # 1. Explicit language detection
        for lang, patterns in self.LANGUAGE_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, combined):
                    logger.info(f"[CodingNode] Language detected from requirements: {lang}")
                    return lang
        
        # 2. Framework-based detection
        scores = {}
        for lang, keywords in self.FRAMEWORK_INDICATORS.items():
            score = sum(1 for kw in keywords if kw in combined)
            if score > 0:
                scores[lang] = score
        
        if scores:
            best = max(scores, key=scores.get)
            logger.info(f"[CodingNode] Language detected from frameworks: {best}")
            return best
        
        # 3. Default
        logger.info("[CodingNode] No language detected, defaulting to Python")
        return "Python"
    
    ## ---- Code Generation with Security Review ----- ##
    def generate_code(self, state: SDLCState):
        """
            Generates the code for the given SDLC state in the language
            detected from requirements (defaults to Python).
            Includes security review as part of code generation.
        """
        logger.info("----- Generating the code ----")
        
        requirements = state.get('requirements', '')
        user_stories = state.get('user_stories', '')
        code_feedback = state.get('code_review_feedback', '') if 'code_generated' in state else ""
        
        # Detect the target language from requirements
        detected_language = self._detect_language_from_requirements(requirements, user_stories)
        logger.info(f"----- Detected language: {detected_language} ----")
        
        prompt = f"""
        Generate a complete {detected_language} project organized as multiple code files. 
        Based on the following SDLC state, generate only the {detected_language} code files with their complete implementations. 
        Do NOT include any explanations, requirements text, or design document details in the output—only code files with proper names and code content.

        SDLC State:
        ---------------
        Project Name: {state['project_name']}

        Requirements:
        {self.utility.format_list(requirements)}

        User Stories:
        {self.utility.format_user_stories(user_stories)}

        Functional Design Document:
        {state['design_documents']['functional']}

        Technical Design Document:
        {state['design_documents']['technical']}

        {"Note: Incorporate the following code review feedback: " + code_feedback if code_feedback else ""}

        Instructions:
        - The code MUST be written in {detected_language}. Do NOT generate HTML/web code unless the requirements explicitly ask for a website.
        - Structure the output as multiple code files (with appropriate file extensions for {detected_language}), each separated clearly.
        - Each file should contain only the code necessary for a modular, fully-functional project based on the input state.
        - Apply security best practices: prevent SQL injection, XSS, insecure data handling, and follow OWASP guidelines.
        - Do not output any additional text, explanations, or commentary outside the code files.
        - Ensure the code follows {detected_language} best practices, is syntactically correct, and is ready for development.
        - Use appropriate libraries/frameworks for {detected_language} based on the requirements.
        """
        response = self.llm.invoke(prompt)
        code_generated = response.content
        
        # Get combined code review with security analysis
        code_review_comments = self.get_code_review_with_security(code=code_generated)
        
        return {
                'code_generated': code_generated, 
                'code_review_comments': code_review_comments
            }
    
    def get_code_review_with_security(self, code: str):
        """
        Generate code review comments including security analysis
        """
        logger.info("----- Generating code review with security analysis ----")
        
        prompt = f"""
            You are a coding and security expert. Please review the following code and provide detailed feedback:
            ```
            {code}
            ```
            Focus on:
            1. Code quality and best practices
            2. Potential bugs or edge cases
            3. Performance considerations
            4. Security vulnerabilities (SQL injection, XSS, insecure data handling, OWASP Top 10)
            5. Security recommendations and fixes
            
            End your review with an explicit APPROVED or NEEDS_FEEDBACK status.
        """
        
        response = self.llm.invoke(prompt)
        return response.content
    
    def code_review(self, state: SDLCState):
        return state
    
    def fix_code(self, state: SDLCState):
        pass
    
    def code_review_router(self, state: SDLCState):
        """
            Evaluates Code review is required or not.
        """
        return state.get("code_review_status", "approved")  # default to "approved" if not present
    
    ## ---- Testing Phase: Real-World 5-Step Workflow ----- ##
    
    def requirement_analysis(self, state: SDLCState):
        """
        Step 1: Requirement Analysis.
        fast_testing=True → combined with write_test_cases in one call here,
                            so step 2 becomes a no-op pass-through.
        """
        if self.fast_testing:
            return self._fast_analysis_and_cases(state)

        logger.info("----- Step 1/5: Requirement Analysis for Testing ----")
        requirements    = state.get('requirements', [])
        user_stories    = state.get('user_stories', '')
        design_documents = state.get('design_documents', '')

        prompt = f"""You are a Senior QA Engineer performing Requirement Analysis before testing.

### Requirements:
{requirements}

### User Stories:
{user_stories}

### Design Documents:
{design_documents}

Provide:
1. **Testable Requirements** – TR-001, TR-002, … mapped to source.
2. **Risk Areas** – high-risk areas needing deeper testing.
3. **Test Strategy** – types, in-scope vs out-of-scope, entry/exit criteria.
4. **Test Environment Requirements** – setup needed.
5. **Coverage Goals** – target coverage and justification.
Be concise — bullet points preferred over long paragraphs.
"""
        response = self.testing_llm.invoke(prompt)
        state["requirement_analysis"] = response.content
        return state

    def _fast_analysis_and_cases(self, state: SDLCState):
        """
        Fast mode: combines requirement analysis + test case writing in one call.
        Result stored in both requirement_analysis and test_cases so step 2 is skipped.
        """
        logger.info("----- [FAST] Steps 1+2: Requirement Analysis + Test Cases ----")
        requirements  = state.get('requirements', [])
        user_stories  = state.get('user_stories', '')
        code_generated = state.get('code_generated', '')

        prompt = f"""You are a Senior QA Engineer. Do TWO things in ONE response:

## PART A — Requirement Analysis
List testable requirements (TR-001…), risk areas, test strategy (types, in/out-of-scope), and coverage goals.
Keep it concise — bullet points.

## PART B — Test Cases
Write exactly {self.TEST_CASE_COUNT} test cases covering happy paths, negative inputs, edge cases, and security.
For each: TC-ID | Title | Priority | Type | Steps | Expected Result

### Requirements:
{requirements}

### User Stories:
{user_stories}

### Code (first {self.CODE_CONTEXT_LINES} lines):
```
{self._trim_code(code_generated)}
```
"""
        response = self.testing_llm.invoke(prompt)
        content = response.content
        # Store in both fields so write_test_cases becomes a no-op
        state["requirement_analysis"] = content
        state["test_cases"] = content
        return state

    def write_test_cases(self, state: SDLCState):
        """
        Step 2: Test Case Writing.
        fast_testing=True → already done in step 1, skip.
        """
        if self.fast_testing:
            logger.info("----- [FAST] Step 2/5: Skipped (merged into Step 1) ----")
            return state

        logger.info("----- Step 2/5: Writing Test Cases ----")
        code_generated       = state.get('code_generated', '')
        user_stories         = state.get('user_stories', '')
        requirement_analysis = state.get('requirement_analysis', '')

        prompt = f"""You are a Senior QA Engineer writing test cases.

### Requirement Analysis:
{requirement_analysis}

### Code Under Test (first {self.CODE_CONTEXT_LINES} lines):
```
{self._trim_code(code_generated)}
```

### User Stories:
{user_stories}

Write exactly {self.TEST_CASE_COUNT} test cases. For each provide:
TC-ID | Title | Priority (P0-P3) | Type | Preconditions | Steps | Expected Result | Test Data

Cover: happy paths, negative inputs, boundary values, error handling, security scenarios.
"""
        response = self.testing_llm.invoke(prompt)
        state["test_cases"] = response.content
        return state

    def manual_testing(self, state: SDLCState):
        """
        Step 3: Manual Testing.
        fast_testing=True → combined with automation_testing in one call here,
                            so step 4 becomes a no-op pass-through.
        Code is NOT re-sent — manual execution only needs the test cases.
        """
        if self.fast_testing:
            return self._fast_manual_and_automation(state)

        logger.info("----- Step 3/5: Manual Testing Execution ----")
        test_cases = state.get('test_cases', '')

        # Code is intentionally NOT included here — manual execution
        # operates on test cases and expected behaviour, not source code.
        prompt = f"""You are a QA tester executing test cases. Walk through each one.

### Test Cases:
{test_cases}

For each TC, record:
- **TC-ID** | **Status** (PASS/FAIL/BLOCKED/SKIPPED) | **Actual Result** | **Notes**

Then provide:
### Manual Testing Summary
- Totals: executed / passed / failed / blocked / skipped / pass-rate %

### Defects Found
Brief list of any defects with TC-ID reference.
"""
        response = self.testing_llm.invoke(prompt)
        state["manual_testing_results"] = response.content
        return state

    def _fast_manual_and_automation(self, state: SDLCState):
        """
        Fast mode: manual execution + automation scripts in one call.
        Result stored in both fields so step 4 is skipped.
        """
        logger.info("----- [FAST] Steps 3+4: Manual Testing + Automation Scripts ----")
        test_cases    = state.get('test_cases', '')
        code_generated = state.get('code_generated', '')

        prompt = f"""You are a QA Engineer. Do TWO things in ONE response:

## PART A — Manual Test Execution
Execute each test case and record: TC-ID | Status (PASS/FAIL/BLOCKED) | Actual Result | Notes
Then give a summary table: total / passed / failed / blocked / pass-rate %.

## PART B — Automation Test Scripts
Write pytest scripts for the most important test cases.
Include: fixtures, parametrize where useful, mocks for external deps, assertions with messages.

### Test Cases:
{test_cases}

### Code (first {self.CODE_CONTEXT_LINES} lines — for automation context):
```
{self._trim_code(code_generated)}
```
"""
        response = self.testing_llm.invoke(prompt)
        content = response.content
        state["manual_testing_results"]     = content
        state["automation_testing_results"] = content
        return state

    def automation_testing(self, state: SDLCState):
        """
        Step 4: Automation Testing.
        fast_testing=True → already done in step 3, skip.
        Code is NOT re-sent — automation scripts work from test cases + manual results.
        """
        if self.fast_testing:
            logger.info("----- [FAST] Step 4/5: Skipped (merged into Step 3) ----")
            return state

        logger.info("----- Step 4/5: Automation Testing ----")
        test_cases            = state.get('test_cases', '')
        manual_testing_results = state.get('manual_testing_results', '')
        code_generated        = state.get('code_generated', '')

        # Code trimmed — automation engineer has the test cases and manual results;
        # full source is only needed for import paths and class names (first N lines).
        prompt = f"""You are a QA Automation Engineer. Write pytest automation scripts.

### Test Cases:
{test_cases}

### Manual Testing Results:
{manual_testing_results}

### Code structure reference (first {self.CODE_CONTEXT_LINES} lines):
```
{self._trim_code(code_generated)}
```

Include: fixtures, @pytest.mark.parametrize, mocks, edge case tests, negative tests.
After code: estimated coverage %, regression suite IDs, smoke suite IDs.
"""
        response = self.testing_llm.invoke(prompt)
        state["automation_testing_results"] = response.content
        return state

    def bug_reporting(self, state: SDLCState):
        """
        Step 5: Bug Reporting.
        Code is NOT re-sent — the bug report is derived from test results only.
        """
        logger.info("----- Step 5/5: Bug Reporting ----")
        test_cases                = state.get('test_cases', '')
        # Summarize large intermediate results to cut token load on this step
        manual_testing_results    = self._summarize_results(
            state.get('manual_testing_results', ''), 'manual testing results'
        )
        automation_testing_results = self._summarize_results(
            state.get('automation_testing_results', ''), 'automation testing results'
        )

        # Full code deliberately excluded — bugs are reported from test evidence,
        # not re-reading source. This is the biggest single context saving.
        prompt = f"""You are a Senior QA Engineer compiling the final Bug Report.

### Test Cases:
{test_cases}

### Manual Testing Results:
{manual_testing_results}

### Automation Testing Results:
{automation_testing_results}

For each bug: Bug-ID | Title | Severity (Critical/Major/Minor/Trivial) | Priority |
Found-In | Related TC | Steps to Reproduce | Expected vs Actual | Suggested Fix

### Bug Summary Table
| Severity | Count |
|----------|-------|
| Critical | X |
| Major    | X |
| Minor    | X |
| Trivial  | X |

### Overall Quality Verdict
State exactly ONE of:
- **APPROVED** – no critical/major bugs, ready for deployment
- **NEEDS_FIXES** – critical or major bugs exist

### Recommendations
"""
        response = self.testing_llm.invoke(prompt)
        state["qa_testing_comments"] = response.content
        state["bug_report"]          = response.content

        content_upper = response.content.upper()
        if "APPROVED" in content_upper and "NEEDS_FIXES" not in content_upper:
            state["qa_testing_status"] = "approved"
        else:
            state["qa_testing_status"] = "needs_feedback"

        return state
    
    def review_test_cases(self, state: SDLCState):
        return state
    
    def revise_test_cases(self, state: SDLCState):
        pass
    
    def review_test_cases_router(self, state: SDLCState):
        """
            Evaluates Test Cases review is required or not.
        """
        return state.get("test_case_review_status", "approved")  # default to "approved" if not present
    
    ## ---- Deployment ----- ##
    def deployment(self, state: SDLCState):
        """
            Performs the deployment
        """
        logger.info("----- Generating Deployment Simulation----")

        code_generated = state.get('code_generated', '')

        # Create a prompt for the LLM to simulate deployment
        prompt = f"""
            You are a DevOps expert. Based on the following Python code, simulate the deployment process and provide feedback:
            
            ### Code:
            ```
            {code_generated}
            ```

            Focus on:
            1. Identifying potential deployment issues (e.g., missing dependencies, configuration errors).
            2. Providing recommendations to resolve any issues.
            3. Confirming whether the deployment is successful or needs further action.

            Provide the results in the following format:
            - Deployment Status: [Success/Failed]
            - Feedback: [Detailed feedback on the deployment process]
        """

        # Invoke the LLM to simulate deployment
        response = self.llm.invoke(prompt)
        deployment_feedback = response.content

         # Determine the deployment status based on the feedback
        if "SUCCESS" in deployment_feedback.upper():
            deployment_status = "success"
        else:
            deployment_status = "failed"

        # Update the state with the deployment results
        return {
            **state,
            "deployment_status": deployment_status,
            "deployment_feedback": deployment_feedback
        }