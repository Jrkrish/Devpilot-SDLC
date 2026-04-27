# High-Level Design Document

## 1. Executive Summary

### 1.1 Purpose & Scope
This document outlines the High-Level Design (HLD) for a professional online portfolio website. The system is designed to provide a personal digital presence, showcasing professional background, technical skills, and past projects while maintaining a seamless user experience across all devices.

### 1.2 Business Drivers & Objectives
- Establish a professional, highly available online presence.
- Showcase a portfolio of work and technology stacks to potential employers, recruiters, and clients.
- Facilitate direct communication via an integrated, zero-maintenance contact form.

### 1.3 Key Stakeholders
- **System Owner:** The individual developer/professional.
- **End Users:** Recruiters, hiring managers, potential clients, and peer developers.
- **Hosting Provider:** Cloud infrastructure (e.g., Netlify, Vercel).

### 1.4 Architecture Principles
- **Keep It Simple:** Utilize a static site architecture (HTML5/CSS3) to minimize attack vectors and operational overhead.
- **Performance First:** Prioritize optimized asset delivery and localized Edge networking.
- **Accessibility by Design:** Strict adherence to WCAG guidelines.
- **Zero-Trust Backend:** Offload dynamic processing (e.g., email routing) to managed third-party services.

## 2. System Context

### 2.1 System Context Diagram
```mermaid
graph LR
    User([End User / Recruiter])
    Portfolio[Portfolio Static Website]
    FormAPI[Third-Party Form API e.g. Formspree]
    EmailProvider[Email Service Provider]
    VCS[GitHub Version Control]

    User -->|Views Site & Submits Form| Portfolio
    Portfolio -->|POST Form Data| FormAPI
    FormAPI -->|Triggers Notification| EmailProvider
    VCS -->|Triggers Deployment| Portfolio
```

### 2.2 Explanation
The Portfolio Website acts as the central interface served directly to the user's browser. It integrates with a third-party Form API (like Formspree or Netlify Forms) to handle "Contact Me" submissions asynchronously, pushing notifications to the owner's email without requiring a dedicated backend server. GitHub acts as the source of truth for all content.

## 3. Application Architecture

### 3.1 Architecture Overview Diagram
```mermaid
graph TD
    Browser[Client Browser]
    CDN[Edge CDN]
    Assets[Static Assets: HTML, CSS, Images]
    FormGateway[External Form Gateway]
    
    Browser -->|Requests Document| CDN
    CDN -->|Serves| Assets
    Browser -->|Submits Contact Form| FormGateway
```

### 3.2 Architecture Style Justification
A **Static Website Architecture** (Jamstack without the JavaScript framework) was chosen over a monolithic or microservices backend. This decision removes backend provisioning, scales infinitely via CDN edge nodes, minimizes hosting costs, and provides an inherently secure environment with no databases to patch or servers to manage.

### 3.3 Service Catalog
- **Service Name:** Portfolio Frontend
- **Responsibility:** Renders the user interface and content.
- **Detailed Functionality:** 
  - Responsive navigation (Home, About, Projects, Contact).
  - Project showcase with embedded metadata and links.
  - Client-side form validation.
- **Components:** HTML5, CSS3.
- **Key Design Patterns used:** Semantic HTML, Mobile-First CSS design.

## 4. Data Architecture

### 4.1 Logical Data Model Diagram
Although dynamically generated entities are minimal, the static schema for projects and the contact payload can be modeled as follows:

```mermaid
erDiagram
    PROJECT_CARD {
        string title
        string description
        string image_url
        string tech_stack
        string live_link
        string repo_link
    }
    CONTACT_MESSAGE {
        string name
        string email
        string message
        datetime submitted_at
    }
    PORTFOLIO_SITE ||--o{ PROJECT_CARD : displays
    PORTFOLIO_SITE ||--o{ CONTACT_MESSAGE : generates
```

### 4.2 Data Ownership
- **Project Data:** Statically owned and compiled directly into the HTML structure.
- **Contact Data:** Transitory; generated at the client side and immediately delegated to the external Form API. No PII is persisted in the application boundary.

### 4.3 Data Flow Diagram
```mermaid
graph LR
    Capture[User Fills Form] --> Validate[Client-Side HTML5 Validation]
    Validate --> Dispatch[POST to Formspree endpoint]
    Dispatch --> Store[Formspree Managed Storage]
    Store --> Notify[Email to Site Owner]
```

### 4.4 Data Storage Strategy
No dedicated SQL or NoSQL database is provisioned. Static content (Projects, About data) resides in the codebase, functioning as a read-only document store. 

## 5. Integration Architecture

### 5.1 Integration Requirements
- **Form Processing API:** Required to capture contact queries and forward them via email.

### 5.2 Interaction Diagram
```mermaid
sequenceDiagram
    participant U as User
    participant B as Browser
    participant F as Formspree API
    participant E as Dev's Email
    
    U->>B: Fills contact form and clicks 'Send'
    B->>B: Validate fields (HTML5)
    B->>F: POST /f/{endpoint_id}
    F-->>B: 200 OK (Success URL)
    B-->>U: Show Success Message
    F->>E: Forward Email Payload
```

### 5.3 Communication Patterns
- **Synchronous Resource Loading:** Standard HTTP/2 GET requests for HTML, CSS, and optimized WebP/JPEG images.
- **Asynchronous Form Submission:** XMLHttpRequest (XHR) or Fetch API HTTP POST request over TLS to the external form processor.

### 5.4 API Specification Table
| Method | Path | Service | Description | Auth |
|---|---|---|---|---|
| GET | `/index.html` | CDN | Retrieves main portfolio page | None |
| GET | `/css/styles.css` | CDN | Retrieves global stylesheet | None |
| GET | `/assets/images/` | CDN | Retrieves optimized raster vectors | None |
| POST | `https://formspree.io/f/{id}` | Formspree | Submit user contact request | None (CORS restricted) |

## 6. Security Architecture

### 6.1 Authentication & Authorization
Since the site is read-only for public consumers, no typical RBAC/OAuth2 flows are required.

### 6.2 Data protection
- **In Transit:** Forced HTTPS/TLS 1.3 encryption across all edge nodes.
- **PII Handling:** Contact form data (Name, Email) is processed via a GDPR-compliant third-party processor. No local logging of payload data.

### 6.3 Network security
- Security headers implemented at the CDN level via `_headers` or `netlify.toml` (Strict-Transport-Security, Content-Security-Policy, X-Frame-Options).

## 7. Technology Stack

### 7.1 Technology Decisions Table
| Layer | Technology | Version | Justification |
|---|---|---|---|
| Frontend | HTML5 / CSS3 | Latest | Standardized, highly performant, accessible web standard without bloat. |
| Contact API | Formspree / Netlify Forms | v1 | Reliable serverless form processor to negate custom backend needs. |
| Version Control | Git / GitHub | Latest | Source of truth and integration point for continuous delivery. |
| Hosting / CDN | Netlify | Platform | Automated Edge deployment, free SSL, HTTP/2 asset delivery. |

## 8. Deployment Architecture

### 8.1 Deployment Diagram
```mermaid
graph TD
    Dev[Local Development] -->|Git Push| Repo[GitHub Repository]
    Repo -->|Webhook Trigger| CICD[Netlify Build Pipeline]
    CICD -->|Optimize & Publish| EdgeNode1[CDN Edge - US]
    CICD -->|Optimize & Publish| EdgeNode2[CDN Edge - EU]
    CICD -->|Optimize & Publish| EdgeNode3[CDN Edge - AP]
```

### 8.2 Environment Strategy
- **Production Branches:** Only the `main` branch deployed to the primary domain.
- **Deploy Previews:** Automatically generated isolated URLs for pull requests to validate visual changes.

### 8.3 Scalability & High Availability
Reliance on global Anycast CDN networks ensures 99.99% multi-region availability and traffic load balancing.

### 8.4 CI/CD Pipeline overview
Code pushes trigger an automated build step that Minifies CSS files, compresses image sizes, and deploys the static document object model to global edge servers in seconds.

## 9. Non-Functional Requirements Mapping

### 9.1 Performance
- **Target:** Lighthouse score of 95+ across Performance, Accessibility, Best Practices, and SEO.
- **Strategy:** Image optimization (`<picture>` tags, modern formats), minified CSS, critical rendering paths.

### 9.2 Availability & Disaster Recovery
- **SLA:** 99.9% uptime backed by platform-as-a-service availability SLAs.
- **RTO/RPO:** Recovery Time Objective of < 2 minutes (via automated CI/CD rollback). Recovery Point Objective of 0 (code stored in Git).

### 9.3 Observability
- **Metrics:** Basic web analytics (e.g., Netlify Analytics or Google Analytics) for page views, bounce rate, and referrer tracking, deployed without invasive cookie banners where possible.

## 10. Architecture Decision Records (ADRs)

### ADR-01: Frameworkless Frontend Choice
- **Context:** The portfolio requires simple structural layouts, mostly text and images.
- **Alternatives Considered:** React/Next.js, Vue/Nuxt.
- **Decision:** Use raw HTML5 and CSS3 without Javascript frameworks.
- **Consequences & Trade-offs:** Drastically improves load times and avoids dependency rot. Trade-off: Lacks component reuse features natively, which is acceptable for a single-page small-scale portfolio site.

### ADR-02: External Form Processing
- **Context:** Contact inquiries need processing, but the architecture does not have a backend server.
- **Alternatives Considered:** Building an AWS API Gateway + Lambda backend; provisioning a small Node server.
- **Decision:** Utilize Formspree (or Netlify Forms).
- **Consequences & Trade-offs:** Eliminates backend security maintenance and hosting costs. Trade-off: Reliance on a third-party vendor and their uptime/rate-limiting constraints. Validated as low-risk due to expected traffic volume.