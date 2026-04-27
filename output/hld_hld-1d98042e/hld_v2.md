# High-Level Design Document

## 1. Executive Summary

### 1.1 Purpose & Scope
This document outlines the High-Level Design (HLD) for a personal portfolio website. The scope is limited to a static, responsive, and highly performant web application serving as a centralized hub to showcase professional background, web development skills, and portfolio projects to external stakeholders.

### 1.2 Business Drivers & Objectives
- Showcase web development capabilities and technical skills.
- Attract recruiters, hiring managers, and prospective clients.
- Provide a seamless and professional contact mechanism.
- Establish a performant, accessible online presence.

### 1.3 Key Stakeholders
- **Site Owner (Developer):** Maintains content, adds projects, manages code.
- **Visitors (Recruiters, Clients, Peers):** View projects, assess skills, and initiate communication. 

### 1.4 Architecture Principles
- **Mobile-First & Responsive Design:** Guarantee seamless functionality across all device form factors.
- **Zero-Maintenance Backend:** Utilize Jamstack principles and Serverless integrations to eliminate backend operational overhead.
- **High Performance:** Standardize on vanilla HTML5/CSS3 without heavy JavaScript frameworks to optimize Core Web Vitals.
- **Secure & Cost-Effective:** Rely on free-tier global CDNs with forced HTTPS.

## 2. System Context

### 2.1 System Context Diagram
```mermaid
graph LR
    V[Site Visitor] -->|Views site & submits form| S[Personal Portfolio Website]
    O[Site Owner] -->|Pushes code| G[GitHub Repository]
    S -->|Delivers static assets| G
    S -->|Forwards form data| F[Third-Party Form API e.g., Formspree]
    F -->|Sends email notification| E[Owner Email Inbox]
```

### 2.2 Explanation
The system boundary encompasses the static HTML/CSS files hosted on a global CDN. Visitors interact directly with the client-side application. Standard web browsing does not require backend interaction; however, the contact form relies on a third-party Backend-as-a-Service (BaaS) provider (e.g., Formspree or Netlify Forms) to capture constraints, sanitize inputs, and forward correspondence to the owner via email.

## 3. Application Architecture

### 3.1 Architecture Overview Diagram
```mermaid
graph TD
    UI[Browser UI]
    UI --> Nav[Navigation Module]
    UI --> Hero[Hero Module]
    UI --> About[About Module]
    UI --> Proj[Projects Module]
    UI --> Contact[Contact Module]
    Contact --> API[Form API Gateway]
```

### 3.2 Architecture Style Justification
The **Jamstack / Static Site** architectural style was selected. Given the highly static nature of portfolio content and the requirement for near-zero cost and lightning-fast load times, a monolithic CRUD application or microservices architecture would introduce unnecessary complexity, cost, and latency. 

### 3.3 Service Catalog

#### Frontend UI (Static Site)
- **Responsibility:** Render the visual presentation and structure of the portfolio.
- **Detailed Functionality:** 
  - Responsive navigation with smooth scrolling.
  - Project display cards with asset thumbnails.
  - Form validation for user contact inputs.
- **Components:** HTML5, CSS3.
- **Key Design Patterns:** Component-based file structure (semantic HTML sections), Mobile-first CSS media queries.
- **Ports & Adapters:** Interacts with external Form API.

#### Form Integration (External Module)
- **Responsibility:** Process and route user inquiries.
- **Detailed Functionality:** Captures POST requests from the front end, handles spam protection (reCAPTCHA/Honeypot via provider), and dispatches emails.
- **Components:** Formspree / Netlify Forms.

## 4. Data Architecture

### 4.1 Logical Data Model Diagram
```mermaid
erDiagram
    CONTACT_MESSAGE {
        string name "Required"
        string email "Required, valid format"
        string message "Required, sanitized text"
        string timestamp "Auto-generated"
    }
    PROJECT_DATA {
        string title
        string description
        string thumbnailUrl
        string techStack
        string demoUrl
        string gitHubUrl
    }
```

### 4.2 Data Ownership per service
- **Frontend App:** Owns `PROJECT_DATA` (hardcoded securely in HTML).
- **External Form API:** Owns and processes `CONTACT_MESSAGE`.

### 4.3 Data Flow Diagram
```mermaid
graph LR
    C[Client Browser] -->|Input Data| V{{HTML5 Validation}}
    V -->|Valid Data| F[Form Submission]
    F -->|POST Payload| API[Formspree API]
    API -->|Sanitization/Routing| SMTP[Email Provider]
    SMTP -->|Delivery| Inbox[Owner Inbox]
```

### 4.4 Data Storage Strategy
- **Application Content Status:** Statically compiled into HTML; no dynamic database retrieval at runtime. Assets (images, icons) are optimized and served directly from a static CDN. 
- **Volatile Data:** Contact submissions are persistently stored externally by the form provider and emailed directly to the administrator.

## 5. Integration Architecture

### 5.1 Integration Requirements
- **Contact Form Provider:** External integration to safely process POST requests from the client domain without exposing SMTP credentials.

### 5.2 Interaction Diagram
```mermaid
sequenceDiagram
    participant U as Visitor User
    participant B as Web Browser
    participant F as Formspree API
    U->>B: Fills Form & Clicks Send
    B->>B: Client-side HTML5 Validation
    B->>F: HTTP POST (name, email, message)
    F-->>B: HTTP 200 OK / Success Redirect
    B-->>U: Displays Thank You Message
```

### 5.3 Communication Patterns
- **Synchronous POST:** Standard form-url-encoded or JSON payload submission over HTTPS to the third-party endpoint.

### 5.4 API Specification Table
| Method | Path | Service | Description | Auth |
|---|---|---|---|---|
| GET | `/` | Web Server/CDN | Serves the main `index.html` payload | None |
| GET | `/assets/css/main.css` | Web Server/CDN | Serves the primary compiled stylesheet | None |
| GET | `/assets/img/*` | Web Server/CDN | Serves static image assets (project thumbnails, hero background) | None |
| GET | `/assets/fonts/*` | Web Server/CDN | Serves typography assets | None |
| GET | `/404.html` | Web Server/CDN | Fallback error routing for missing pages | None |
| GET | `/thanks.html` | Web Server/CDN | Success state redirect page following form submission | None |
| GET | `/health` | Web Server/CDN | Internal synthetic ping endpoint to verify CDN edge availability | None |
| POST | `/f/{form_id}` | Formspree | Accepts contact form payload submissions | CORS/Domain allowlist |

## 6. Security Architecture

### 6.1 Authentication & Authorization strategy
- **No User Auth Required:** The site is fully public. 
- **Admin Auth:** Managed via GitHub (MFA enabled) for code commits and deployment authorizations.

### 6.2 Data protection
- **In Transit:** TLS 1.3 encryption forced on the CDN level (HTTPS).
- **PII Handling:** User data (Name, Email) passed transiently to external API; strict privacy policy enforced by the third-party provider. 

### 6.3 Network security
- **DDoS/WAF:** Inherited through GitHub Pages/Netlify's enterprise-grade edge network protection.

## 7. Technology Stack

### 7.1 Technology Decisions Table
| Layer | Technology | Version | Justification |
|---|---|---|---|
| Frontend / Views | HTML5 | N/A | Semantic, natively supported, zero JS overhead. |
| Styling | CSS3 | N/A | Native media queries for mobile-first approach, minimal footprint. |
| Backend Integration | Formspree | v3 | Serverless form handling with zero backend maintenance. |
| CI/CD Pipeline | GitHub Actions | v2 | Automated, GitOps-based declarative workflow. |
| Hosting/CDN | GitHub Pages | N/A | High-availability global edge delivery at $0 cost. |

## 8. Deployment Architecture

### 8.1 Deployment Diagram
```mermaid
graph LR
    Dev[Developer Workstation] -->|Git Push| Repo[GitHub Repository]
    Repo -->|Webhooks| CI[GitHub Actions CI/CD]
    CI -->|Build/Publish| CDN[GitHub Pages Edge CDN]
    CDN -->|HTTPS Delivery| EndUser[Visitor Devices]
```

### 8.2 Environment Strategy
- **Development:** Localhost mapped dynamically via local file server.
- **Production:** `main` branch deployed transparently to the global CDN on push.

### 8.3 Scalability & High Availability approach
Static assets distributed across a global Content Delivery Network (CDN) natively handling auto-scaling, fault-tolerance, and load balancing natively at the edge.

### 8.4 CI/CD Pipeline overview
A simple, Git-triggered pipeline validates HTML formatting, optimizes images/CSS, and publishes the static tree to the host's release branch (e.g., `gh-pages`).

## 9. Non-Functional Requirements Mapping

### 9.1 Performance targets
- **Load Time:** Largest Contentful Paint (LCP) < 1.5 seconds.
- **Asset Optimization:** WebP image formats, minified CSS structure.

### 9.2 Availability & Disaster Recovery
- **SLA:** 99.9% uptime (inherited from GitHub Pages Edge network).
- **RTO/RPO:** RTO < 5 minutes (re-deploy via Git); RPO = 0 (code sits in distributed Git VCS).

### 9.3 Observability
As a static application, server logs are unavailable. Client-side telemetry is omitted by design to maximize performance and strictly adhere to GDPR without requiring a cookie-consent banner. 

### 9.4 Accessibility & WCAG Compliance
- **Compliance Target:** The application is mandated to meet **WCAG 2.1 Level AA** standards.
- **Validation Strategy:** 
  - Automated testing integrating `axe-core` within the CI/CD pipeline.
  - Periodic Lighthouse Accessibility audits targeting a score of 100.
  - Manual verification for keyboard navigation (tab traversal) and screen-reader compatibility (semantic HTML tags and aria-labels).

## 10. Architecture Decision Records (ADRs)

**ADR 001: Selection of Vanilla HTML/CSS over a JavaScript Framework (React/Vue)**
- **Context:** Delivering a performant multi-section portfolio.
- **Alternatives Considered:** React/Next.js, Vue/Nuxt.
- **Decision:** Use strictly Vanilla HTML5 and CSS3.
- **Consequences & Trade-offs:** Dramatically faster load times, perfect lighthouse score out-of-the-box, zero hydration costs. Trade-off: Slightly lower dynamic interactivity (e.g., no complex SPA routing), but perfectly aligns with basic static portfolio needs.

**ADR 002: Delegation of Form Processing to Third-Party BaaS**
- **Context:** Web visitor needs a reliable way to communicate without the overhead of backend code.
- **Alternatives Considered:** Custom Node.js/Express server or AWS API Gateway + Lambda.
- **Decision:** Utilize Formspree (or Netlify Forms).
- **Consequences & Trade-offs:** Avoids server cost, vulnerability patching, and database maintenance. Trade-off: Reliance on a third-party service interface and potential free tier limits (usually ~50 monthly submits which is sufficient for personal scope).