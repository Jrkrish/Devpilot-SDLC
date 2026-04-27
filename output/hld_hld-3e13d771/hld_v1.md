# High-Level Design Document

## 1. Executive Summary

### 1.1 Purpose & Scope
This document outlines the High-Level Design (HLD) for a personal portfolio website. The scope includes a responsive multi-section frontend architecture and integration with a third-party form handler for contact requests.

### 1.2 Business Drivers & Objectives
- Establish a professional online presence.
- Showcase personal brand and technical skills to potential employers.
- Provide a secure, zero-maintenance contact channel.

### 1.3 Key Stakeholders
- Developer/Owner
- Target Audience (Recruiters, Clients, Collaborators)
- Hosting Provider (Vercel/GitHub Pages)

### 1.4 Architecture Principles
- **Simplicity First**: Pure static site over complex Single Page Applications (SPA).
- **Zero Server Maintenance**: Use managed Backend-as-a-Service (BaaS) for dynamic needs.
- **Mobile-First Design**: Ensure UX consistency across all devices.
- **Accessibility**: Strict compliance with WCAG standards.

## 2. System Context

### 2.1 System Context Diagram
```mermaid
graph LR
    User([Site Visitor]) --> Website[Personal Portfolio Website]
    Admin([Owner]) --> GitRepo[GitHub Repository]
    GitRepo --> CI_CD[CI/CD Pipeline]
    CI_CD --> Website
    Website --> FormProvider[Third-Party Form Provider API]
    FormProvider --> EmailSystem[Email Delivery Service]
```

### 2.2 Explanation
The internal boundary is the static portfolio website delivered via CDN. External systems include the internet-facing user device, the source control repository (GitHub), and a third-party serverless form processor (e.g., Formspree or Netlify Forms) to route contact messages to the owner's email.

## 3. Application Architecture

### 3.1 Architecture Overview Diagram
```mermaid
graph TD
    Client[Web / Mobile Browser] --> CDN[Hosting CDN Edge]
    CDN --> Index(index.html)
    Index --> CSS(styles.css)
    Index --> JS(main.js)
    JS --> Valid[Form Validation Module]
    Valid --> Submit[API Fetch Trigger]
    Submit --> Formspree[Formspree API]
```

### 3.2 Architecture Style Justification
A Static Website architecture is chosen to maximize performance, achieve 99.99% availability at near-zero cost, and remove the operational overhead of managing web servers, patching databases, or maintaining backend compute resources.

### 3.3 Service Catalog
- **Service Name**: Web Presentation Layer  
  - **Responsibility**: Delivers UI and static content.  
  - **Functionality**: Responsive navigation, hero section, about/skills, projects gallery, accessibility scaling.  
  - **Components**: HTML5, CSS3, Vanilla JS.  
  - **Ports & Adapters**: REST output to form provider.
- **Service Name**: Managed Form Handler (External)  
  - **Responsibility**: Processes contact form submissions.  
  - **Functionality**: Spam filtering, payload structuring, email forwarding.  

## 4. Data Architecture

### 4.1 Logical Data Model Diagram
```mermaid
erDiagram
    CONTACT_FORM ||--|| MESSAGE_PAYLOAD : generates
    MESSAGE_PAYLOAD {
        string name
        string email
        string message_body
        datetime submitted_at
    }
```

### 4.2 Data Ownership per service
The website retains no state or personal user data. Message payloads are owned and securely transmitted by the external Form Handler.

### 4.3 Data Flow Diagram
```mermaid
graph LR
    Input[User Input] --> DOM[DOM Capture]
    DOM --> Validate{{JS Validation}}
    Validate -- Valid --> JSON[Create JSON Payload]
    Validate -- Invalid --> Error[Show Error UI]
    JSON --> Post[POST to BaaS]
    Post --> Success[Show Success UI]
```

### 4.4 Data Storage Strategy
No local database is required. State is limited to ephemeral browser memory.

## 5. Integration Architecture

### 5.1 Integration Requirements
- Website to Form Handler (Outbound REST API call over HTTPS).

### 5.2 Interaction Diagram
```mermaid
sequenceDiagram
    participant User
    participant Browser
    participant FormService as Formspree API
    participant MailServer
    User->>Browser: Fills Contact Form
    User->>Browser: Clicks Submit
    Browser->>Browser: Client-side Validation
    Browser->>FormService: POST /f/{id} (JSON)
    FormService-->>Browser: 200 OK
    Browser->>User: Displays Success Message
    FormService->>MailServer: Trigger Email Notification
```

### 5.3 Communication Patterns
Synchronous HTTPS POST request triggered asynchronously (AJAX/Fetch) from the frontend to avoid page reloads.

### 5.4 API Specification Table
| Method | Path | Service | Description | Auth |
|---|---|---|---|---|
| POST | /f/{form_id} | Formspree | Submits contact payload | None (Public endpoint with CORS origin restriction) |

## 6. Security Architecture

### 6.1 Authentication & Authorization strategy
No authentication required for read-only access. Repository commits are secured via SSH/MFA on GitHub.

### 6.2 Data protection
All transit occurs over TLS 1.3. PII (Name, Email) is processed fleetingly in memory and transmitted directly to the secure BaaS provider.

### 6.3 Network security
DDoS protection, rate limiting, and WAF are managed implicitly by the CDN (e.g., Vercel, Netlify) and the form API provider.

## 7. Technology Stack

### 7.1 Technology Decisions Table
| Layer | Technology | Version | Justification |
|---|---|---|---|
| Frontend Markup | HTML5 | 5.0 | Semantics and accessibility. |
| Frontend Shell | CSS3 / JS | ES6 | Vanilla technologies reduce payload size; no build step required. |
| Contact Backend | Formspree | API v3 | Removes need for custom backend compute. |
| CI/CD & Cloud | Vercel Edge | Latest | Automated global CDN distribution from GitHub. |

## 8. Deployment Architecture

### 8.1 Deployment Diagram
```mermaid
graph TD
    Dev[Developer Laptop] -->|git push| Git[GitHub Repo]
    Git -->|Webhook| VercelBuild[Vercel Build Environment]
    VercelBuild -->|Deploy| Edge[Vercel Edge Network]
    Edge --> Node1[CDN Node US]
    Edge --> Node2[CDN Node EU]
    Edge --> Node3[CDN Node AP]
```

### 8.2 Environment Strategy
Dev (Localhost), Production (Main branch mapped to primary domain).

### 8.3 Scalability & High Availability approach
Global CDN distribution ensures inherent scalability. Availability $A$ is modeled as the intersection of CDN availability and Form API availability: $A = A_{cdn} \times A_{api}$.

### 8.4 CI/CD Pipeline overview
Push to `main` branch triggers an automated deployment via Vercel GitHub App. Steps include code checkout, static asset minification (if configured), and edge deployment.

## 9. Non-Functional Requirements Mapping

### 9.1 Performance targets
- Load Time: < 1.0s (First Contentful Paint).
- Lighthouse Score: 95+ on Performance, Accessibility, Best Practices, and SEO.

### 9.2 Availability & Disaster Recovery
- SLA: 99.9%.
- RTO: < 5 minutes (redeploy from git).
- RPO: zero (stateless system).

### 9.3 Observability
Google Analytics or Plausible Analytics for traffic monitoring; generic browser console logging for JS errors.

## 10. Architecture Decision Records (ADRs)

### ADR 1: Use of Static HTML/JS vs. SPA Framework
- **Context**: Choosing the frontend technology for a simple portfolio.
- **Alternatives Considered**: React, Vue, Angular, Vanilla HTML/JS.
- **Decision**: Vanilla HTML/JS.
- **Consequences**: Decreased page size, faster initial load, simplified build process. Foregoes state management patterns, which are unnecessary for this scope.

### ADR 2: Third-Party Form Handling
- **Context**: Contact form requires backend processing to send emails.
- **Alternatives Considered**: Custom Node.js/Express server, AWS Lambda + SES, managed service (Formspree).
- **Decision**: Managed service (Formspree).
- **Consequences**: Avoids server maintenance and security patching, limits free tier submissions (usually 50/month), which is acceptable for a personal site.