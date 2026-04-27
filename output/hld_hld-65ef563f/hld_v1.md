## High-Level Design (Concise)

## 1. Executive Summary
- **Purpose & Scope:** Deliver a static, WCAG-compliant portfolio site with sections Home, About, Projects, Contact.  
- **Business Drivers:** professional presence, quick comprehension, easy contact, polished delivery.  
- **Stakeholders:** portfolio owner, visitors, reviewers.  
- **Architecture Principles:** simplicity, accessibility, performance, maintainability, CDN-first.

## 2. System Context
### 2.1 System Context Diagram
```mermaid
graph LR
    U[Visitor] --> W[Portfolio Website]
    W --> CDN[Static Host CDN]
    W --> F[Form Service]
```
### 2.2 Boundaries
- Single static site hosted on GitHub Pages/Netlify.
- External contact form via Formspree.

## 3. Application Architecture
### 3.1 Architecture Overview
```mermaid
graph TD
    B[Browser] --> H[HTML/CSS]
    H --> A[Assets: Images/Icons]
    H --> F[Form Endpoint]
```
### 3.2 Style Justification
- **Static monolith** maximizes simplicity and performance, no backend required.

### 3.3 Service Catalog (Modules)
- **UI Module**
  - **Responsibility:** render sections and navigation.
  - **Capabilities:** hero, about, project cards, contact form, footer.
  - **Components:** HTML5, CSS3.
  - **Patterns:** responsive grid, semantic HTML, BEM naming.
  - **Ports & Adapters:** browser DOM input, Formspree POST.

## 4. Data Architecture
### 4.1 Logical Data Model
```mermaid
erDiagram
    PROJECT ||--o{ TAG : uses
    CONTACT_FORM ||--|| SUBMISSION : creates
```
### 4.2 Data Ownership
- **UI Module:** owns project metadata and static content.
- **Form Service:** owns submissions.

### 4.3 Data Flow
```mermaid
graph LR
    U[Visitor] --> Fm[Form]
    Fm --> V[Client Validation]
    V --> S[Form Service]
```
### 4.4 Storage Strategy
- Static assets in CDN.
- Form submissions stored by Formspree.

## 5. Integration Architecture
### 5.1 Integration Requirements
- Formspree API for contact submissions.

### 5.2 Interaction Diagram
```mermaid
sequenceDiagram
    participant U as Visitor
    participant W as Website
    participant F as Formspree
    U->>W: Fill form
    W->>F: POST /f/{id}
    F-->>W: 200 OK
```
### 5.3 Communication Patterns
- Sync HTTPS POST for form submission.

### 5.4 API Specification
| Method | Path | Service | Description | Auth |
|---|---|---|---|---|
| GET | / | UI | Home page | None |
| GET | /#about | UI | About section | None |
| GET | /#projects | UI | Projects section | None |
| GET | /#contact | UI | Contact section | None |
| GET | /assets/css/styles.css | UI | Stylesheet | None |
| GET | /assets/img/hero.webp | UI | Hero image | None |
| GET | /assets/img/project-1.webp | UI | Project image | None |
| GET | /assets/img/project-2.webp | UI | Project image | None |
| POST | /f/{formId} | Formspree | Submit contact form | None |
| GET | /assets/icons/*.svg | UI | Social icons | None |

## 6. Security Architecture
- **Auth:** none; public site.  
- **Data Protection:** HTTPS enforced by host; no PII storage on site.  
- **Network:** CDN + host WAF/rate limiting.

## 7. Technology Stack
### 7.1 Decisions
| Layer | Technology | Version | Justification |
|---|---|---|---|
| Frontend | HTML5 | Latest | Semantic, accessible |
| Styling | CSS3 | Latest | Responsive, theming |
| Hosting | Netlify | Latest | CDN, SSL, CI |
| Form | Formspree | v3 | Simple form handling |
| CI/CD | GitHub Actions | Latest | Automated deploy |

### 7.2 Tech Diagram
```mermaid
graph LR
    C[GitHub] --> CI[GitHub Actions]
    CI --> H[Netlify CDN]
```

## 8. Deployment Architecture
### 8.1 Deployment Diagram
```mermaid
graph TD
    Dev[Developer] --> Git[GitHub Repo]
    Git --> CI[Actions]
    CI --> Net[Netlify CDN]
    Net --> U[Visitors]
```
### 8.2 Environments
- **Dev:** local VS Code.  
- **Prod:** Netlify.

### 8.3 Scalability/HA
- CDN-based global caching; auto-scaling by host.

### 8.4 CI/CD
- Push to main triggers build and deploy.

## 9. Non-Functional Requirements Mapping
- **Performance:** optimize images to WebP; target <2s LCP.  
- **Availability:** CDN uptime best-effort.  
- **Observability:** host analytics, basic logs.

## 10. ADRs (Concise)
1. **Static Hosting**
   - **Context:** simple portfolio.
   - **Alternatives:** dynamic backend.
   - **Decision:** static site.
   - **Trade-offs:** no server-side logic.
2. **Third-party Form**
   - **Context:** contact form handling.
   - **Alternatives:** custom API.
   - **Decision:** Formspree.
   - **Trade-offs:** external dependency.

If you want the full 2000–4000 word HLD, say which sections to expand.