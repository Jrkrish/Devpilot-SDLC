"""
QA Agent Module — Enterprise-Grade Testing Pipeline

8-Step advanced testing workflow used by organizations (Google, Netflix, Amazon):

  Step 1: Requirement Analysis          — traceability matrix, risk heatmap
  Step 2: Test Case Writing             — TC-IDs, BDD/Gherkin, data-driven
  Step 3: Sandbox & Environment Setup   — Docker, k8s, infra-as-code
  Step 4: Manual Testing                — exploratory + structured execution
  Step 5: Automation Testing            — pytest, Selenium, Playwright, CI hooks
  Step 6: Security Testing (SAST/DAST)  — OWASP Top 10, Bandit, ZAP, CVE scan
  Step 7: Performance & Load Testing    — k6/Locust scripts, SLA validation
  Step 8: Bug Report & Quality Gate     — release readiness, go/no-go verdict
"""

from typing import Any, Dict, Optional
import uuid
from loguru import logger

from src.dev_pilot.agents.base_agent import BaseAgent, AgentConfig, AgentCapability
from src.dev_pilot.agents.agent_message import AgentTask
from src.dev_pilot.agents.agent_registry import register_agent_type


@register_agent_type("qa")
class QAAgent(BaseAgent):
    """
    Enterprise QA Agent — 8-step testing pipeline matching how real
    organizations automate quality assurance at scale.
    """
    
    def __init__(self, llm: Any, message_bus: Optional[Any] = None, context_manager: Optional[Any] = None):
        config = AgentConfig(
            agent_id=f"qa-{uuid.uuid4().hex[:8]}",
            agent_type="qa",
            name="QA Agent",
            description="Enterprise 8-step QA pipeline: requirements → test cases → sandbox → manual → automation → security → performance → quality gate",
            capabilities=[
                AgentCapability(name="requirement_analysis", description="Step 1: Requirement traceability, risk heatmap, test strategy"),
                AgentCapability(name="write_test_cases", description="Step 2: TC-IDs with BDD/Gherkin, data-driven, edge cases"),
                AgentCapability(name="sandbox_environment", description="Step 3: Docker/k8s sandbox provisioning, infra-as-code"),
                AgentCapability(name="manual_testing", description="Step 4: Structured + exploratory manual test execution"),
                AgentCapability(name="automation_testing", description="Step 5: pytest, Selenium, Playwright, CI/CD integration"),
                AgentCapability(name="security_testing", description="Step 6: OWASP Top 10, SAST/DAST, CVE scanning"),
                AgentCapability(name="performance_testing", description="Step 7: Load/stress testing, k6/Locust, SLA validation"),
                AgentCapability(name="bug_reporting", description="Step 8: Bug report + quality gate + go/no-go verdict"),
                AgentCapability(name="qa_testing", description="Full 8-step enterprise QA pipeline"),
            ],
        )
        super().__init__(config=config, llm=llm, message_bus=message_bus, context_manager=context_manager)
        logger.info("QAAgent initialized with 8-step enterprise testing pipeline")
    
    def get_system_prompt(self) -> str:
        return """You are a Principal QA Architect at a Fortune-500 tech company.
You lead an enterprise-grade 8-step testing pipeline used by organizations like
Google, Netflix, and Amazon — covering sandbox provisioning, security scanning,
performance benchmarking, and automated quality gates.

**Step 1 – Requirement Analysis:**
- Build a Requirements Traceability Matrix (RTM) linking requirements → test cases → defects
- Create a risk heatmap (Likelihood × Impact) to prioritize testing
- Define test strategy: unit, integration, E2E, contract, chaos, security, performance
- Identify test data needs, environment dependencies, and compliance requirements

**Step 2 – Test Case Writing:**
- Write BDD/Gherkin scenarios: Given/When/Then for acceptance tests
- Create data-driven test cases using parametrized tables
- Cover: happy path, negative, boundary, concurrency, idempotency, security, accessibility
- Assign TC-IDs with traceability to requirements (TC→REQ mapping)

**Step 3 – Sandbox & Environment Setup:**
- Generate Dockerfile and docker-compose.yml for isolated test environments
- Define Kubernetes manifests or Helm charts for sandbox provisioning
- Specify environment variables, secrets management, mock services (WireMock/Mockoon)
- Include database seeding scripts and test data factories
- Define environment teardown/cleanup procedures

**Step 4 – Manual Testing:**
- Execute structured test cases following the test plan
- Perform exploratory testing sessions (charter-based, time-boxed)
- Record PASS/FAIL/BLOCKED with evidence (logs, screenshots descriptions)
- Test accessibility (WCAG 2.1) and usability heuristics

**Step 5 – Automation Testing:**
- Generate pytest scripts with fixtures, parametrize, mocking, conftest.py
- Generate Playwright/Selenium E2E test scripts for UI flows
- Generate API contract tests (OpenAPI schema validation)
- Include CI/CD pipeline config (GitHub Actions / Jenkins / GitLab CI)
- Define test suites: smoke, regression, integration, E2E

**Step 6 – Security Testing (SAST/DAST):**
- Run SAST analysis: identify code vulnerabilities (SQL injection, XSS, SSRF, path traversal)
- Provide Bandit/Semgrep configuration and expected findings
- Run DAST-style analysis: API fuzzing, auth bypass, IDOR, CORS misconfig
- Map findings to OWASP Top 10 categories
- Generate dependency audit (CVE scanning for known vulnerabilities)
- Rate each finding: Critical/High/Medium/Low with CVSS-like scoring

**Step 7 – Performance & Load Testing:**
- Generate k6 or Locust load test scripts
- Define SLA thresholds: p50/p95/p99 latency, error rate, throughput (RPS)
- Design test scenarios: baseline, stress, spike, soak, breakpoint
- Provide capacity planning recommendations
- Include monitoring/alerting setup (Prometheus, Grafana dashboards)

**Step 8 – Bug Report & Quality Gate:**
- Document each bug: BUG-ID, CVSS/severity, root cause analysis, fix recommendation
- Release readiness checklist (functional, security, performance, compliance)
- Quality gate evaluation: code coverage ≥ X%, 0 critical bugs, p95 latency < Y ms
- Go/No-Go verdict with quantified risk assessment
- Sprint retrospective testing recommendations

You are thorough, metric-driven, and security-conscious. You produce content that can be
directly pasted into Jira, TestRail, or Confluence without modification."""
    
    async def process_task(self, task: AgentTask) -> Dict[str, Any]:
        task_type = task.task_type
        input_data = task.input_data
        
        if task_type == "requirement_analysis":
            return await self._requirement_analysis(
                input_data.get("requirements", []),
                input_data.get("user_stories"),
                input_data.get("design_documents"),
            )
        elif task_type == "write_test_cases":
            return await self._write_test_cases(
                input_data.get("code_generated", ""),
                input_data.get("user_stories"),
                input_data.get("requirement_analysis", ""),
            )
        elif task_type == "sandbox_environment":
            return await self._sandbox_environment(
                input_data.get("code_generated", ""),
                input_data.get("requirement_analysis", ""),
                input_data.get("design_documents", ""),
            )
        elif task_type == "manual_testing":
            return await self._manual_testing(
                input_data.get("code_generated", ""),
                input_data.get("test_cases", ""),
            )
        elif task_type == "automation_testing":
            return await self._automation_testing(
                input_data.get("code_generated", ""),
                input_data.get("test_cases", ""),
                input_data.get("manual_testing_results", ""),
            )
        elif task_type == "security_testing":
            return await self._security_testing(
                input_data.get("code_generated", ""),
                input_data.get("test_cases", ""),
                input_data.get("design_documents", ""),
            )
        elif task_type == "performance_testing":
            return await self._performance_testing(
                input_data.get("code_generated", ""),
                input_data.get("design_documents", ""),
                input_data.get("test_cases", ""),
            )
        elif task_type == "bug_reporting":
            return await self._bug_reporting(
                input_data.get("code_generated", ""),
                input_data.get("test_cases", ""),
                input_data.get("manual_testing_results", ""),
                input_data.get("automation_testing_results", ""),
                input_data.get("security_testing_results", ""),
                input_data.get("performance_testing_results", ""),
            )
        elif task_type == "qa_testing":
            return await self._full_qa_pipeline(input_data)
        else:
            raise ValueError(f"Unknown task type: {task_type}")
    
    # ──────────────────────────────────────────────
    # Step 1: Requirement Analysis & Risk Heatmap
    # ──────────────────────────────────────────────
    async def _requirement_analysis(self, requirements: list, user_stories: Any, design_documents: Any) -> Dict[str, Any]:
        prompt = f"""## Step 1: Requirement Analysis & Risk Assessment

Analyze the following project artifacts and deliver an **Enterprise-Grade Test Strategy Document**.

**Requirements:**
{requirements}

**User Stories:**
{user_stories}

**Design Documents:**
{design_documents}

### Deliverables:

#### 1. Requirements Traceability Matrix (RTM)
| REQ-ID | Requirement | Source | Risk Level | Test Types | Priority |
|--------|-------------|--------|------------|------------|----------|

#### 2. Risk Heatmap
Create a risk matrix mapping Likelihood (1-5) × Impact (1-5):
| Risk Area | Likelihood | Impact | Score | Mitigation |
|-----------|-----------|--------|-------|------------|

#### 3. Test Strategy
- **Testing Types**: Unit, Integration, E2E, Contract, Security, Performance, Chaos
- **In Scope / Out of Scope**
- **Entry Criteria**: code review done, builds green, design approved
- **Exit Criteria**: coverage ≥ 80%, 0 critical/major bugs, SLA met

#### 4. Test Environment Requirements
- Infra: Docker, Kubernetes, cloud sandbox
- Dependencies: databases, message queues, third-party APIs
- Mock services needed (WireMock, Mockoon, LocalStack)
- Secrets management (Vault, env vars)

#### 5. Test Data Strategy
- Data factories and fixtures
- PII/PHI data masking requirements
- Seed scripts for reproducible testing

#### 6. Compliance & Standards
- OWASP Top 10 checklist applicability
- WCAG 2.1 accessibility requirements
- GDPR / SOC2 / HIPAA considerations if applicable"""

        analysis = await self.think(prompt)
        return {"requirement_analysis": analysis}
    
    # ──────────────────────────────────────────────
    # Step 2: Test Case Writing (BDD / Data-Driven)
    # ──────────────────────────────────────────────
    async def _write_test_cases(self, code: str, user_stories: Any, requirement_analysis: str = "") -> Dict[str, Any]:
        prompt = f"""## Step 2: Enterprise Test Case Design

Write comprehensive test cases using **BDD/Gherkin** format and traditional structured format.

**Requirement Analysis (from Step 1):**
{requirement_analysis}

**Code Under Test:**
```
{code}
```

**User Stories:**
{user_stories}

### Deliverables:

#### A. BDD/Gherkin Acceptance Scenarios
Write 5-8 key scenarios in Gherkin format:
```gherkin
Feature: [Feature Name]
  Scenario: [Scenario Title]
    Given [precondition]
    When [action]
    Then [expected result]
    And [additional assertion]
```

#### B. Structured Test Case Matrix
| TC-ID | Title | Priority | Type | Preconditions | Steps | Expected Result | Test Data | REQ Trace |
|-------|-------|----------|------|---------------|-------|-----------------|-----------|-----------|

Generate at least **20 test cases** covering:
- Happy path / positive flows (P0)
- Negative / invalid input validation (P1)
- Boundary values and edge cases (P1)
- Concurrency and race conditions (P1)
- Idempotency verification (P2)
- Error handling and graceful degradation (P1)
- Security: injection, auth bypass, IDOR, CORS (P0)
- API contract validation — request/response schema (P1)
- Data integrity and cascade operations (P2)
- Accessibility and usability (P3)

#### C. Data-Driven Test Tables
Provide parametrized test data tables for key scenarios:
| Input | Expected Status | Expected Body Contains | Notes |
|-------|----------------|----------------------|-------|"""

        test_cases = await self.think(prompt)
        return {"test_cases": test_cases}
    
    # ──────────────────────────────────────────────
    # Step 3: Sandbox & Environment Provisioning
    # ──────────────────────────────────────────────
    async def _sandbox_environment(self, code: str, requirement_analysis: str, design_doc: str) -> Dict[str, Any]:
        prompt = f"""## Step 3: Sandbox & Test Environment Provisioning

Design the complete test infrastructure for isolated, reproducible testing.

**Code Under Test:**
```
{code[:4000]}
```

**Requirements Analysis:**
{requirement_analysis[:3000]}

**Design Document:**
{design_doc[:2000]}

### Deliverables:

#### 1. Docker Configuration
Provide a production-ready `Dockerfile`:
```dockerfile
# Multi-stage build for testing
```
And `docker-compose.test.yml` with:
- Application container
- Database (PostgreSQL/MySQL/MongoDB)
- Redis (caching layer)
- Mock services (WireMock for external APIs)
- Test runner container

#### 2. Environment Configuration
```yaml
# .env.test — test environment variables
```
Include:
- Database connection strings
- API keys (test/mock values)
- Feature flags for testing
- Log level configuration

#### 3. Test Data Seeding
Provide database seed scripts or factory definitions:
```python
# test_factories.py — Factory Boy / Faker data
```

#### 4. Mock Services Configuration
```json
// WireMock mappings for external API dependencies
```

#### 5. Infrastructure-as-Code
```yaml
# Kubernetes sandbox manifest (namespace isolation)
```
Or Terraform/Pulumi snippet for cloud sandbox

#### 6. Cleanup & Teardown
```bash
# cleanup.sh — sandbox teardown script
```

#### 7. Environment Matrix
| Environment | Purpose | Infra | Data | Lifecycle |
|------------|---------|-------|------|-----------|
| local | Dev testing | Docker Compose | Seed | Per-session |
| CI | Automated | Ephemeral containers | Fixture | Per-pipeline |
| staging | Integration | K8s namespace | Production-like | Persistent |
| sandbox | Exploratory | Isolated cluster | Anonymized | On-demand |"""

        sandbox_results = await self.think(prompt)
        return {"sandbox_environment": sandbox_results}
    
    # ──────────────────────────────────────────────
    # Step 4: Manual Testing (Structured + Exploratory)
    # ──────────────────────────────────────────────
    async def _manual_testing(self, code: str, test_cases: str) -> Dict[str, Any]:
        prompt = f"""## Step 4: Manual Testing Execution

Execute **structured test cases** AND perform **exploratory testing sessions**.

**Code Under Test:**
```
{code}
```

**Test Cases to Execute:**
{test_cases}

### Part A: Structured Test Execution

| TC-ID | Title | Status | Actual Result | Evidence | Environment | Duration |
|-------|-------|--------|---------------|----------|-------------|----------|

Use: ✅ PASS, ❌ FAIL, ⚠️ BLOCKED, ⏭️ SKIPPED

### Part B: Exploratory Testing Sessions

**Session 1: Core Functionality Charter**
- **Charter**: Explore [main feature] to discover usability issues and edge cases
- **Time Box**: 30 minutes
- **Findings**: (list discoveries, anomalies, concerns)

**Session 2: Error Handling & Recovery Charter**
- **Charter**: Investigate error states, invalid inputs, and recovery paths
- **Time Box**: 20 minutes
- **Findings**: (list discoveries)

**Session 3: Integration Points Charter**
- **Charter**: Test data flow between modules, external API interactions
- **Time Box**: 20 minutes
- **Findings**: (list discoveries)

### Part C: Accessibility Quick Audit
- Keyboard navigation: works / partial / broken
- Screen reader compatibility: tested / not tested
- Color contrast: adequate / insufficient
- ARIA labels: present / missing

### Summary
- **Structured Tests**: Total X | Passed X | Failed X | Blocked X | Pass Rate X%
- **Exploratory Findings**: X new issues discovered
- **Accessibility**: X issues found
- **Defects Found**: List with brief descriptions and severity"""

        manual_results = await self.think(prompt)
        return {"manual_testing_results": manual_results}
    
    # ──────────────────────────────────────────────
    # Step 5: Automation Testing (pytest + E2E + CI/CD)
    # ──────────────────────────────────────────────
    async def _automation_testing(self, code: str, test_cases: str, manual_results: str = "") -> Dict[str, Any]:
        prompt = f"""## Step 5: Enterprise Automation Testing Suite

Generate production-grade automation across **multiple layers** with CI/CD integration.

**Code Under Test:**
```
{code}
```

**Test Cases (from Step 2):**
{test_cases}

**Manual Testing Defects (from Step 4):**
{manual_results[:3000]}

### Deliverables:

#### A. Unit Tests (pytest)
```python
# test_unit.py — Unit tests with mocking and parametrize
import pytest
from unittest.mock import patch, MagicMock, AsyncMock
# ... complete executable tests
```

#### B. Integration Tests
```python
# test_integration.py — Cross-module and database integration tests
import pytest
# ... tests with real DB fixtures and transaction rollback
```

#### C. API / E2E Tests (Playwright or requests)
```python
# test_e2e.py — End-to-end API workflow tests
import pytest
import httpx  # or playwright
# ... complete E2E tests hitting actual endpoints
```

#### D. Contract Tests
```python
# test_contracts.py — API schema validation
# Validate request/response against OpenAPI spec
```

#### E. conftest.py (Shared Fixtures)
```python
# conftest.py — Shared fixtures, factories, database setup
```

#### F. CI/CD Pipeline Configuration
```yaml
# .github/workflows/test.yml — GitHub Actions
name: Test Pipeline
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    services:
      postgres: ...
    steps:
      - uses: actions/checkout@v4
      - name: Run smoke tests
      - name: Run full regression
      - name: Upload coverage report
```

#### G. pytest.ini / pyproject.toml Configuration
```ini
# pytest.ini
[pytest]
markers =
    smoke: Quick validation tests
    regression: Full regression suite
    e2e: End-to-end tests
    security: Security-focused tests
    performance: Performance benchmarks
```

#### H. Test Suite Summary
| Suite | Count | Est. Duration | When to Run |
|-------|-------|---------------|-------------|
| Smoke | X | < 1 min | Every commit |
| Unit | X | < 3 min | Every push |
| Integration | X | < 5 min | Every PR |
| E2E | X | < 10 min | Pre-deploy |
| Full Regression | X | < 15 min | Nightly |

**Estimated Code Coverage**: X%
**Regression Suite TC-IDs**: [list]
**Smoke Suite TC-IDs**: [list]"""

        automation_results = await self.think(prompt)
        return {"automation_testing_results": automation_results}
    
    # ──────────────────────────────────────────────
    # Step 6: Security Testing (SAST / DAST / CVE)
    # ──────────────────────────────────────────────
    async def _security_testing(self, code: str, test_cases: str = "", design_doc: str = "") -> Dict[str, Any]:
        prompt = f"""## Step 6: Security Testing — SAST / DAST / Dependency Audit

Perform comprehensive security analysis following OWASP methodology.

**Code Under Test:**
```
{code}
```

**Design Document:**
{design_doc[:2000]}

### Deliverables:

#### A. SAST (Static Application Security Testing)
Analyze the code for vulnerabilities. Report findings in this format:

| SEC-ID | Category (OWASP) | Severity | File:Line | Description | CWE | Remediation |
|--------|------------------|----------|-----------|-------------|-----|-------------|

**Categories to check:**
- A01: Broken Access Control
- A02: Cryptographic Failures
- A03: Injection (SQL, NoSQL, OS command, LDAP)
- A04: Insecure Design
- A05: Security Misconfiguration
- A06: Vulnerable Components
- A07: Authentication Failures
- A08: Data Integrity Failures
- A09: Logging & Monitoring Failures
- A10: Server-Side Request Forgery (SSRF)

#### B. Bandit / Semgrep Configuration
```yaml
# .bandit.yml — Python SAST configuration
```
```yaml
# .semgrep.yml — Custom rules
```

#### C. DAST (Dynamic Application Security Testing)
Simulate API security testing:

| DAST-ID | Test | Method | Payload | Expected | Actual | Risk |
|---------|------|--------|---------|----------|--------|------|

Tests to perform:
- SQL injection via API parameters
- XSS via user input fields
- CSRF token validation
- CORS misconfiguration
- Authentication bypass (JWT manipulation, token replay)
- IDOR (Insecure Direct Object Reference)
- Rate limiting / brute force protection
- Input validation bypass (encoding tricks, null bytes)
- HTTP header security (HSTS, CSP, X-Frame-Options)

#### D. Dependency Audit (CVE Scanning)
```
# pip-audit / safety check results
```
| Package | Version | CVE | Severity | Fixed In | Action |
|---------|---------|-----|----------|----------|--------|

#### E. Secrets Detection
Check for hardcoded credentials, API keys, tokens in:
- Source code files
- Configuration files
- Environment files
- Docker configurations

#### F. Security Score Card
| Category | Score (0-10) | Weight | Weighted Score |
|----------|-------------|--------|----------------|
| Input Validation | | 20% | |
| Authentication | | 20% | |
| Authorization | | 15% | |
| Data Protection | | 15% | |
| Error Handling | | 10% | |
| Dependencies | | 10% | |
| Configuration | | 10% | |
| **Overall** | | **100%** | **X/10** |

**Security Verdict**: PASS / CONDITIONAL PASS / FAIL"""

        security_results = await self.think(prompt)
        return {"security_testing_results": security_results}
    
    # ──────────────────────────────────────────────
    # Step 7: Performance & Load Testing
    # ──────────────────────────────────────────────
    async def _performance_testing(self, code: str, design_doc: str = "", test_cases: str = "") -> Dict[str, Any]:
        prompt = f"""## Step 7: Performance & Load Testing

Design and generate performance test scripts with SLA validation.

**Code Under Test:**
```
{code[:4000]}
```

**Design Document:**
{design_doc[:2000]}

### Deliverables:

#### A. k6 Load Test Script
```javascript
// load_test.js — k6 performance test
import http from 'k6/http';
import {{ check, sleep }} from 'k6';
import {{ Rate, Trend }} from 'k6/metrics';

export const options = {{
  scenarios: {{
    smoke: {{ executor: 'constant-vus', vus: 1, duration: '30s' }},
    load: {{ executor: 'ramping-vus', startVUs: 0, stages: [...] }},
    stress: {{ executor: 'ramping-vus', ... }},
    spike: {{ executor: 'ramping-arrival-rate', ... }},
    soak: {{ executor: 'constant-vus', vus: 50, duration: '30m' }},
  }},
  thresholds: {{
    http_req_duration: ['p(95)<500', 'p(99)<1500'],
    http_req_failed: ['rate<0.01'],
    http_reqs: ['rate>100'],
  }},
}};
// ... complete script
```

#### B. Locust Load Test (Python alternative)
```python
# locustfile.py — Python load testing
from locust import HttpUser, task, between
# ... complete script
```

#### C. SLA Definition & Validation
| Metric | Target | Warning | Critical | Measured |
|--------|--------|---------|----------|----------|
| p50 Latency | < 100ms | < 200ms | > 500ms | |
| p95 Latency | < 500ms | < 1000ms | > 2000ms | |
| p99 Latency | < 1500ms | < 3000ms | > 5000ms | |
| Error Rate | < 0.1% | < 1% | > 5% | |
| Throughput | > 100 RPS | > 50 RPS | < 20 RPS | |
| CPU Usage | < 60% | < 80% | > 90% | |
| Memory Usage | < 70% | < 85% | > 95% | |
| DB Connections | < 80% pool | < 90% pool | > 95% pool | |

#### D. Test Scenarios
| Scenario | VUs | Duration | Ramp | Purpose |
|----------|-----|----------|------|---------|
| Baseline | 10 | 5 min | instant | Normal traffic benchmark |
| Load | 100 | 10 min | 2 min ramp | Expected peak traffic |
| Stress | 500 | 10 min | 5 min ramp | Find breaking point |
| Spike | 0→1000→0 | 5 min | sudden | Recovery under burst |
| Soak | 50 | 30 min | 1 min | Memory leak detection |

#### E. Monitoring & Alerting
```yaml
# prometheus-rules.yml — Alerting rules
```
Grafana dashboard JSON for key metrics visualization.

#### F. Capacity Planning
| Load Level | Est. Infra | Cost/Month | Notes |
|-----------|-----------|------------|-------|
| 100 RPS | 2 vCPU, 4GB | $XX | Minimum viable |
| 500 RPS | 4 vCPU, 8GB | $XX | Expected peak |
| 1000 RPS | 8 vCPU, 16GB + LB | $XX | Growth target |

**Performance Verdict**: PASS / CONDITIONAL PASS / FAIL"""

        performance_results = await self.think(prompt)
        return {"performance_testing_results": performance_results}
    
    # ──────────────────────────────────────────────
    # Step 8: Bug Report & Quality Gate
    # ──────────────────────────────────────────────
    async def _bug_reporting(self, code: str, test_cases: str, manual_results: str,
                              automation_results: str, security_results: str = "",
                              performance_results: str = "") -> Dict[str, Any]:
        prompt = f"""## Step 8: Bug Report & Quality Gate Decision

Compile findings from **ALL testing phases** into a release-readiness report.

**Code Under Test:**
```
{code[:3000]}
```

**Test Cases:**
{test_cases[:2000]}

**Manual Testing Results:**
{manual_results[:3000]}

**Automation Testing Results:**
{automation_results[:3000]}

**Security Testing Results:**
{security_results[:3000]}

**Performance Testing Results:**
{performance_results[:3000]}

### Deliverables:

#### A. Bug Registry
For EACH defect found across all testing phases:

| BUG-ID | Title | Source | Severity | Priority | Category | Status |
|--------|-------|--------|----------|----------|----------|--------|

**Detailed Bug Cards** (for Critical/Major bugs):
| Field | Details |
|-------|---------|
| **Bug ID** | BUG-NNN |
| **Title** | Clear, descriptive title |
| **Severity** | Critical / Major / Minor / Trivial |
| **Priority** | P0 / P1 / P2 / P3 |
| **Source** | Manual / Automation / Security / Performance |
| **Related TC** | TC-ID / SEC-ID / PERF-ID |
| **Steps to Reproduce** | Numbered steps |
| **Expected** | What should happen |
| **Actual** | What actually happens |
| **Root Cause** | Technical explanation |
| **Environment** | Docker / CI / Local |
| **Fix Recommendation** | Code-level suggestion |
| **Estimated Fix Effort** | XS / S / M / L / XL |

#### B. Quality Gate Evaluation

| Gate | Criterion | Target | Actual | Status |
|------|-----------|--------|--------|--------|
| Unit Coverage | Code coverage | ≥ 80% | X% | ✅/❌ |
| Critical Bugs | Zero tolerance | 0 | X | ✅/❌ |
| Major Bugs | Maximum allowed | ≤ 2 | X | ✅/❌ |
| Security | OWASP compliance | No Critical/High | X findings | ✅/❌ |
| Performance | p95 latency | < 500ms | Xms | ✅/❌ |
| Error Rate | API errors | < 1% | X% | ✅/❌ |
| Regression | All tests pass | 100% | X% | ✅/❌ |
| Accessibility | WCAG 2.1 AA | Compliant | X issues | ✅/❌ |

#### C. Release Readiness Checklist
- [ ] All P0/P1 test cases passed
- [ ] Zero critical bugs open
- [ ] Security scan passed (no Critical/High)
- [ ] Performance SLA met
- [ ] Database migrations tested
- [ ] Rollback plan verified
- [ ] Monitoring/alerting configured
- [ ] Documentation updated

#### D. Bug Summary
| Severity | Count | Category Breakdown |
|----------|-------|--------------------|
| Critical | X | Security: X, Functional: X |
| Major | X | ... |
| Minor | X | ... |
| Trivial | X | ... |
| **Total** | **X** | |

#### E. Go/No-Go Verdict

**Overall Quality Verdict**: State ONE of:
- **APPROVED** — All quality gates passed, software is production-ready
- **CONDITIONAL_PASS** — Minor issues exist, can deploy with known risks documented
- **NEEDS_FIXES** — Critical/major issues block release, must fix before deployment

#### F. Recommendations
1. Immediate fixes before release
2. Technical debt items for next sprint
3. Process improvement suggestions
4. Testing infrastructure improvements"""

        bug_report = await self.think(prompt)
        
        upper = bug_report.upper()
        if "NEEDS_FIXES" in upper or "NEEDS FIXES" in upper:
            status = "needs_feedback"
        elif "CONDITIONAL_PASS" in upper or "CONDITIONAL PASS" in upper:
            status = "conditional_pass"
        elif "APPROVED" in upper:
            status = "approved"
        else:
            status = "needs_feedback"
        
        return {
            "bug_report": bug_report,
            "qa_testing_comments": bug_report,
            "status": status,
        }
    
    # ──────────────────────────────────────────────
    # Full Pipeline: Runs all 8 steps sequentially
    # ──────────────────────────────────────────────
    async def _full_qa_pipeline(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Run the complete 8-step enterprise testing pipeline."""
        logger.info("🧪 Starting 8-step enterprise QA pipeline")
        
        code = input_data.get("code_generated", "")
        user_stories = input_data.get("user_stories")
        requirements = input_data.get("requirements", [])
        design_documents = input_data.get("design_documents")
        
        # Step 1: Requirement Analysis & Risk Assessment
        logger.info("📋 Step 1/8: Requirement Analysis & Risk Heatmap")
        step1 = await self._requirement_analysis(requirements, user_stories, design_documents)
        
        # Step 2: Test Case Writing (BDD + Structured)
        logger.info("✍️ Step 2/8: Test Case Design (BDD/Gherkin + Data-Driven)")
        step2 = await self._write_test_cases(code, user_stories, step1.get("requirement_analysis", ""))
        
        # Step 3: Sandbox & Environment Setup
        logger.info("🏗️ Step 3/8: Sandbox & Environment Provisioning")
        step3 = await self._sandbox_environment(code, step1.get("requirement_analysis", ""), str(design_documents or ""))
        
        # Step 4: Manual Testing (Structured + Exploratory)
        logger.info("🔍 Step 4/8: Manual & Exploratory Testing")
        step4 = await self._manual_testing(code, step2.get("test_cases", ""))
        
        # Step 5: Automation Testing (Unit + Integration + E2E + CI/CD)
        logger.info("🤖 Step 5/8: Automation Suite (pytest + E2E + CI/CD)")
        step5 = await self._automation_testing(code, step2.get("test_cases", ""), step4.get("manual_testing_results", ""))
        
        # Step 6: Security Testing (SAST/DAST/CVE)
        logger.info("🔒 Step 6/8: Security Testing (SAST/DAST/CVE)")
        step6 = await self._security_testing(code, step2.get("test_cases", ""), str(design_documents or ""))
        
        # Step 7: Performance & Load Testing
        logger.info("⚡ Step 7/8: Performance & Load Testing")
        step7 = await self._performance_testing(code, str(design_documents or ""), step2.get("test_cases", ""))
        
        # Step 8: Bug Report & Quality Gate
        logger.info("🐛 Step 8/8: Bug Report & Quality Gate")
        step8 = await self._bug_reporting(
            code,
            step2.get("test_cases", ""),
            step4.get("manual_testing_results", ""),
            step5.get("automation_testing_results", ""),
            step6.get("security_testing_results", ""),
            step7.get("performance_testing_results", ""),
        )
        
        logger.info(f"✅ Enterprise QA pipeline complete — verdict: {step8.get('status', 'unknown')}")
        
        return {
            "requirement_analysis": step1.get("requirement_analysis", ""),
            "test_cases": step2.get("test_cases", ""),
            "sandbox_environment": step3.get("sandbox_environment", ""),
            "manual_testing_results": step4.get("manual_testing_results", ""),
            "automation_testing_results": step5.get("automation_testing_results", ""),
            "security_testing_results": step6.get("security_testing_results", ""),
            "performance_testing_results": step7.get("performance_testing_results", ""),
            "bug_report": step8.get("bug_report", ""),
            "qa_testing_comments": step8.get("qa_testing_comments", ""),
            "status": step8.get("status", "needs_feedback"),
        }
