# High-Level Design Document

## 1. Executive Summary

### 1.1 Purpose & Scope
This High-Level Design (HLD) document outlines the architecture for the JK Manufacturing Corporate Website's Contact and Inquiry Management System. The scope encompasses a public-facing contact interface (web, mobile, tablet) featuring interactive location mapping, a secure customer inquiry form, and an internal CRM module for sales and support teams to track, manage, and respond to leads. 

### 1.2 Business Drivers & Objectives
- **Seamless Communication:** Provide an accessible, responsive, and intuitive channel for prospective customers, visiting clients, and delivery partners.
- **Operational Efficiency:** Enable internal teams to efficiently track and manage leads via centralized CRM logging and automated notifications.
- **Reliability & Speed:** Guarantee admin notification delivery within a 2-minute Service Level Agreement (SLA) under normal conditions.
- **Compliance & Accessibility:** Ensure strict adherence to WCAG 2.1 AA standards and data security best practices.

### 1.3 Key Stakeholders
- **Customers / Partners:** End-users interacting with the contact form and map.
- **Sales & Support Teams:** Internal users managing inquiries via the CRM interface.
- **Marketing & Analytics:** Teams utilizing inquiry reports for lead generation metrics.
- **IT Operations & Security:** Teams responsible for system uptime, deployment, and security monitoring.

### 1.4 Architecture Principles
1. **Serverless-First:** Utilize AWS managed serverless services (Lambda, API Gateway) to optimize costs, reduce operational overhead, and scale automatically.
2. **Event-Driven:** Decouple synchronous user-facing operations from asynchronous background tasks (e.g., email notifications) using event buses.
3. **Secure by Design:** Implement defense-in-depth, including strict input validation, WAF, reCAPTCHA v3, and principle of least privilege (PoLP) for IAM roles.
4. **Accessible & Responsive:** Mandate WCAG 2.1 AA compliance and mobile-first responsive design across all user interfaces.
5. **Resiliency:** Design for failure with fallback mechanisms (e.g., static map images if the Google Maps API fails) and Multi-AZ data deployments.

---

## 2. System Context

The System Context defines the boundaries of the Inquiry Management System, illustrating how external actors and third-party systems interact with the solution.

### 2.1 System Context Diagram

```mermaid
graph TD
    C[Prospective Customer] -->|Submits Inquiry / Views Map| WA[JK Web Application]
    A[Support Admin] -->|Manages Inquiries| WA
    
    WA -->|API Requests| AGW[AWS API Gateway]
    WA -->|Loads Map UI| GM[Google Maps API]
    
    AGW -->|Validates Token| RC[Google reCAPTCHA v3]
    AGW -->|Routes to Backend| SYS[Inquiry Management System]
    
    SYS -->|Persists Data| DB[(PostgreSQL CRM DB)]
    SYS -->|Dispatches Emails| SES[AWS SES]
```

### 2.2 Explanation of System Boundaries
- **JK Web Application:** The frontend interface built with Next.js, serving both public customers (Contacts tab) and internal admins (CRM dashboard).
- **Inquiry Management System:** The core backend boundary containing business logic for validation, routing, and data persistence.
- **External Integrations:** 
  - **Google Maps API:** Provides interactive mapping with a static image fallback.
  - **Google reCAPTCHA v3:** Provides invisible, score-based bot protection.
  - **AWS SES (Simple Email Service):** Handles high-deliverability transactional emails to meet the 2-minute SLA.

---

## 3. Application Architecture

### 3.1 Architecture Overview Diagram

```mermaid
graph TD
    UI[Next.js Frontend App] -->|REST / HTTPS| WAF[AWS WAF]
    WAF --> AGW[Amazon API Gateway]
    
    subgraph Serverless Backend
        AGW -->|POST /inquiries| IL[InquirySubmissionLambda]
        AGW -->|GET/PATCH /inquiries| CL[InquiryManagementLambda]
        AGW -->|GET /reports| RL[ReportingLambda]
        
        IL -->|Publishes Event| EB[Amazon EventBridge]
        EB -->|Triggers| NL[NotificationLambda]
    end
    
    subgraph Data Layer
        IL -->|Write| RDS[(Amazon RDS PostgreSQL)]
        CL -->|Read/Write| RDS
        RL -->|Read| RDS
    end
    
    NL -->|SMTP/API| SES[Amazon SES]
```

### 3.2 Architecture Style Justification
A **Serverless Microservices** architecture was selected over a Modular Monolith. 
- **Scalability:** The contact form may experience traffic spikes (e.g., after marketing campaigns). AWS Lambda scales automatically from zero to thousands of concurrent requests.
- **Cost Optimization:** Compute costs are incurred only when inquiries are submitted or managed, avoiding idle server costs.
- **Decoupling:** Using Amazon EventBridge allows the system to immediately return a success response to the user while handling the 2-minute SLA email notifications asynchronously.

### 3.3 Service Catalog

#### 1. Frontend Web Application
- **Responsibility:** Delivers the user interface for both public users and internal admins.
- **Functionality:** Renders contact details, interactive map, accessible form (ARIA labels, keyboard nav), client-side validation, and CRM dashboard.
- **Components:** Next.js (React), TailwindCSS, Google Maps SDK.
- **Patterns:** Server-Side Rendering (SSR) for SEO, Static Site Generation (SSG) for contact details.

#### 2. Inquiry Submission Service
- **Responsibility:** Handles incoming public contact form submissions.
- **Functionality:** Server-side validation, reCAPTCHA verification, character counting enforcement (20-1000 chars), timezone timestamp generation, and database insertion.
- **Components:** Node.js Lambda, API Gateway.
- **Patterns:** Event-Driven (publishes `InquiryCreated` event).

#### 3. Notification Service
- **Responsibility:** Manages all outbound transactional communications.
- **Functionality:** Listens for domain events, formats HTML/Text email templates, and dispatches admin alerts and customer confirmations via AWS SES.
- **Components:** Node.js Lambda, Amazon EventBridge.
- **Patterns:** Pub-Sub, Retry Pattern (Dead Letter Queue for failed emails).

#### 4. CRM Management Service
- **Responsibility:** Provides CRUD operations for internal support teams.
- **Functionality:** Retrieves paginated inquiries, updates statuses (New, In Progress, Resolved), and generates basic analytics.
- **Components:** Node.js Lambda.
- **Patterns:** Repository Pattern, CQRS (separating complex reporting queries from simple status updates).

---

## 4. Data Architecture

### 4.1 Logical Data Model Diagram

```mermaid
erDiagram
    INQUIRY ||--o{ INQUIRY_HISTORY : tracks
    INQUIRY {
        uuid id PK
        string full_name
        string company_name
        string email
        string phone
        string subject
        text message
        string status "New, In Progress, Resolved"
        timestamp created_at
        timestamp updated_at
    }
    INQUIRY_HISTORY {
        uuid id PK
        uuid inquiry_id FK
        string previous_status
        string new_status
        timestamp changed_at
        string changed_by
    }
```

### 4.2 Data Ownership
- The **Inquiry Submission Service** owns the creation of `INQUIRY` records.
- The **CRM Management Service** owns the mutation of `INQUIRY` status and the creation of `INQUIRY_HISTORY` audit logs.
- Services do not share direct database connections; they interact via their respective bounded contexts and APIs.

### 4.3 Data Flow Diagram

```mermaid
graph LR
    F[Web Form] -->|Raw JSON| V[Validation & Sanitization]
    V -->|Valid Payload| DB[(PostgreSQL RDS)]
    DB -->|CDC / Domain Event| EB[Event Bus]
    EB -->|Async Trigger| T[Template Engine]
    T -->|Formatted Email| SES[AWS SES]
```

### 4.4 Data Storage Strategy
- **Primary Database:** Amazon RDS for PostgreSQL. Chosen for its strong ACID compliance, relational integrity (crucial for status tracking and audit logs), and robust reporting capabilities.
- **Caching:** Given the low read-heavy nature of the public contact page, static details are cached at the CDN level (CloudFront). CRM queries are direct to the database.
- **Timezone Handling:** All timestamps are stored in UTC in PostgreSQL. The Frontend and Notification Service handle conversion to the company's local timezone for display and email purposes.

---

## 5. Integration Architecture

### 5.1 Integration Requirements
- **Synchronous:** Frontend to API Gateway (REST) for form submission and CRM management.
- **Asynchronous:** Inquiry Service to Notification Service via EventBridge to ensure fast UI response times.
- **External:** Google Maps API (UI integration), Google reCAPTCHA (Backend validation), AWS SES (Email delivery).

### 5.2 Interaction Diagram

```mermaid
sequenceDiagram
    participant U as Customer
    participant UI as Next.js App
    participant AGW as API Gateway
    participant IS as Inquiry Lambda
    participant DB as PostgreSQL
    participant EB as EventBridge
    participant NS as Notification Lambda
    participant SES as AWS SES

    U->>UI: Fill Form & Submit
    UI->>AGW: POST /api/v1/inquiries
    AGW->>IS: Invoke
    IS->>IS: Validate Payload & reCAPTCHA
    IS->>DB: INSERT Inquiry (Status: New)
    DB-->>IS: Return Inquiry ID
    IS->>EB: Publish 'InquiryCreated' Event
    IS-->>AGW: 201 Created
    AGW-->>UI: Success Response
    UI-->>U: Show Success Message & Reset Form
    
    EB->>NS: Route Event
    NS->>SES: Send Admin Alert & Customer Ack
    SES-->>NS: 200 OK (Delivery SLA < 2m)
```

### 5.3 Communication Patterns
- **RESTful APIs:** Used for all client-to-server communication.
- **Choreography (Event-Driven):** Used for post-submission workflows. The Inquiry Service does not know about the Notification Service; it simply emits an event.
- **Circuit Breaker / Fallback:** Implemented on the frontend for the Google Maps API. If the script fails to load, a static map image is rendered.

### 5.4 API Specification Table

| Method | Path | Service | Description | Auth |
| :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/inquiries` | InquirySubmission | Submits a new customer inquiry | reCAPTCHA |
| `GET` | `/api/v1/inquiries` | CRMManagement | Lists inquiries (paginated, filterable) | JWT (Admin) |
| `GET` | `/api/v1/inquiries/{id}` | CRMManagement | Retrieves details of a specific inquiry | JWT (Admin) |
| `PATCH` | `/api/v1/inquiries/{id}/status` | CRMManagement | Updates inquiry status (e.g., to Resolved) | JWT (Admin) |
| `DELETE` | `/api/v1/inquiries/{id}` | CRMManagement | Soft deletes an inquiry (compliance/GDPR) | JWT (Admin) |
| `GET` | `/api/v1/reports/summary` | Reporting | Aggregates inquiry counts by status/date | JWT (Admin) |
| `POST` | `/api/v1/captcha/verify` | InquirySubmission | Internal endpoint to verify reCAPTCHA token | None |
| `GET` | `/api/v1/config/contact-info` | Frontend | Fetches dynamic contact details (phone, email) | None |

---

## 6. Security Architecture

### 6.1 Authentication & Authorization
- **Public Users:** No authentication required to view the Contacts tab or submit the form. Bot protection is enforced via Google reCAPTCHA v3.
- **Internal Admins:** Authenticated via AWS Cognito using OAuth2/JWT. Role-Based Access Control (RBAC) ensures only authorized support staff can access the CRM endpoints.

### 6.2 Data Protection
- **In Transit:** All communications are encrypted using TLS 1.3 (HTTPS).
- **At Rest:** Amazon RDS is encrypted at rest using AWS KMS (AES-256).
- **Input Validation:** Strict server-side validation using libraries like `Zod` or `Joi` to prevent SQL Injection and XSS. HTML tags in the message field are stripped/sanitized.

### 6.3 Network Security
- **AWS WAF:** Deployed in front of the API Gateway to block common web exploits, malicious IPs, and enforce rate limiting (e.g., max 5 submissions per IP per minute).
- **VPC Isolation:** RDS databases and internal Lambdas are deployed in private subnets with no direct internet access.

---

## 7. Technology Stack

### 7.1 Technology Decisions Table

| Layer | Technology | Version | Justification |
| :--- | :--- | :--- | :--- |
| **Frontend** | Next.js (React) | 14.x | Provides SSR for fast mobile loading, excellent accessibility support, and seamless API route integration. |
| **Styling** | TailwindCSS | 3.x | Utility-first CSS framework ensuring responsive design and WCAG 2.1 AA color contrast compliance. |
| **Backend** | Node.js (AWS Lambda) | 20.x | Lightweight, fast cold starts, native JSON handling, perfect for serverless API endpoints. |
| **Database** | PostgreSQL (Amazon RDS) | 15.x | Relational structure ideal for tracking inquiry statuses, audit logs, and generating reports. |
| **Email Provider** | Amazon SES | N/A | High deliverability, native AWS integration, easily meets the 2-minute delivery SLA. |
| **Security** | Google reCAPTCHA | v3 | Invisible bot protection that doesn't degrade user experience or accessibility. |
| **Mapping** | Google Maps API | JS API | Industry standard for interactive maps; supports street view and routing. |
| **Infrastructure** | Terraform | 1.x | Infrastructure as Code (IaC) for reproducible, version-controlled cloud deployments. |

---

## 8. Deployment Architecture

### 8.1 Deployment Diagram

```mermaid
graph TD
    Internet[Internet] -->|HTTPS| CF[AWS CloudFront]
    CF -->|Static Assets| S3[Amazon S3]
    CF -->|Dynamic API| WAF[AWS WAF]
    
    WAF --> AGW[API Gateway]
    
    subgraph AWS Cloud - Production Region
        AGW -->|VPC Link| VPC[Virtual Private Cloud]
        
        subgraph Private Subnet - Compute
            L1[Inquiry Lambda]
            L2[CRM Lambda]
            L3[Notification Lambda]
        end
        
        subgraph Private Subnet - Data
            RDS[(RDS PostgreSQL Multi-AZ)]
        end
        
        L1 --> RDS
        L2 --> RDS
        L1 -->|Events| EB[EventBridge]
        EB --> L3
    end
```

### 8.2 Environment Strategy
- **Development (Dev):** Used by engineers for feature testing. Uses smaller RDS instances and mock email services.
- **Staging (Stg):** Exact replica of Production. Used for UAT, accessibility audits (Axe/Lighthouse), and performance testing.
- **Production (Prod):** Highly available, Multi-AZ deployment with strict access controls and real customer data.

### 8.3 Scalability & High Availability
- **Compute:** AWS Lambda scales concurrently based on incoming API Gateway requests.
- **Database:** Amazon RDS is configured in a Multi-AZ deployment. In the event of an availability zone failure, RDS automatically fails over to the standby replica.
- **Frontend:** Hosted globally on Amazon S3 and distributed via CloudFront CDN for sub-100ms latency worldwide.

### 8.4 CI/CD Pipeline
- **Source Control:** GitHub Enterprise.
- **CI/CD Tool:** GitHub Actions.
- **Pipeline Steps:** Linting $\rightarrow$ Unit Tests $\rightarrow$ Automated Accessibility Checks (Lighthouse CI) $\rightarrow$ SAST Scanning $\rightarrow$ Terraform Apply $\rightarrow$ Deployment.

---

## 9. Non-Functional Requirements Mapping

### 9.1 Performance
- **Email SLA:** EventBridge triggers the Notification Lambda instantly. AWS SES guarantees delivery well within the $2$-minute SLA.
- **Mobile Loading:** Next.js SSG and CloudFront CDN ensure Core Web Vitals (LCP, FID, CLS) are optimized for 3G/4G mobile networks.

### 9.2 Accessibility (WCAG 2.1 AA)
- **Keyboard Navigation:** All form fields, map controls, and buttons support `Tab`, `Shift+Tab`, and `Enter`.
- **Screen Readers:** Form fields utilize `<label>` and `aria-label`. Validation errors are dynamically linked via `aria-describedby`.
- **Visuals:** CSS enforces a minimum $4.5:1$ color contrast ratio. Focus rings are explicitly styled for visibility.

### 9.3 Observability
- **Logging:** All Lambda functions push structured JSON logs to Amazon CloudWatch.
- **Tracing:** AWS X-Ray is enabled on API Gateway and Lambda to trace request latency and identify bottlenecks.
- **Alerting:** CloudWatch Alarms trigger PagerDuty notifications if Lambda error rates exceed $1\%$ or if SES bounce rates spike.

---

## 10. Architecture Decision Records (ADRs)

### ADR 001: Serverless Compute vs. Containerized Microservices
- **Context:** The system requires backend logic for form processing and CRM management.
- **Alternatives Considered:** Amazon EKS (Kubernetes), Amazon ECS (Fargate), AWS Lambda.
- **Decision:** Use AWS Lambda (Serverless).
- **Consequences & Trade-offs:** Reduces operational overhead and infrastructure costs. Trade-off includes potential "cold start" latency, which is mitigated by using Node.js and provisioned concurrency if necessary.

### ADR 002: Asynchronous Email Notifications
- **Context:** Admin and customer emails must be sent upon form submission, with a 2-minute SLA.
- **Alternatives Considered:** Send emails synchronously during the API request; Send asynchronously via SQS or EventBridge.
- **Decision:** Use Amazon EventBridge to trigger a Notification Lambda asynchronously.
- **Consequences & Trade-offs:** Ensures the user receives an immediate UI response (sub-500ms) without waiting for the SMTP handshake. Trade-off is eventual consistency in email delivery, which is acceptable given the 2-minute SLA.

### ADR 003: Relational Database for Inquiry Logging
- **Context:** Inquiries need to be stored, tracked by status, and reported on.
- **Alternatives Considered:** Amazon DynamoDB (NoSQL), Amazon RDS PostgreSQL (SQL).
- **Decision:** Use Amazon RDS PostgreSQL.
- **Consequences & Trade-offs:** SQL provides robust querying, sorting, and relational integrity for audit logs (`INQUIRY_HISTORY`). Trade-off is higher baseline cost compared to DynamoDB, but it significantly simplifies the CRM reporting requirements.