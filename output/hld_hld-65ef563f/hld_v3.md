## High-Level Design (Revised)

## 1. Executive Summary
- **1.1 Purpose & Scope:** Deliver a static, WCAG-compliant portfolio site with Home, About, Projects, Contact, and Footer.
- **1.2 Business Drivers & Objectives:** professional presence, quick comprehension, easy contact, polished delivery.
- **1.3 Key Stakeholders:** portfolio owner, visitors, reviewers.
- **1.4 Architecture Principles:** simplicity, accessibility-first, performance-first, maintainability, CDN-first, progressive enhancement.
- **1.5 Deliverables & Acceptance Criteria:**  
  - **HTML files:** complete HTML file(s) for all sections.  
  - **CSS stylesheets:** complete CSS file(s) for styling.  
  - **Assets:** optimized images/icons delivered with site.  
  - **Hosted link:** live public URL on CDN host.  
  - **Design decisions documentation:** ADRs included in repository docs.  
  - **Acceptance:** all SRS UI elements present (hero background image, footer social links, project cards with image/title/description/tech stack/link), responsive across breakpoints, accessible per WCAG techniques below.

## 2. System Context
### 2.1 System Context Diagram
```mermaid
graph LR
    U[Visitor] --> W[Portfolio Website]
    W --> CDN[Static Host CDN]
    W --> F[Formspree Service]
```

### 2.2 Boundaries
- Single static site hosted on GitHub Pages/Netlify.
- External contact form via Formspree.
- User channels: desktop/mobile browsers.

## 3. Application Architecture
### 3.1 Architecture Overview
```mermaid
graph TD
    B[Browser] --> H[HTML/CSS/JS]
    H --> A[Assets: Images/Icons/Fonts]
    H --> F[Formspree Endpoint]
```

### 3.2 Architecture Style Justification
- **Static monolith** for simplicity, performance, and low operational overhead.

### 3.3 Service Catalog (Modules)
- **UI Module**
  - **Responsibility:** render sections and navigation.
  - **Detailed Functionality:**
    - Responsive navigation bar (Home, About, Projects, Contact).
    - Hero section with **background image** and welcome message.
    - About section (personal info, skills, background).
    - Projects section with **project cards**: image, title, description, tech stack, link.
    - Contact form: name, email, message.
    - Footer with **social links** and copyright.
  - **Components:** HTML5, CSS3, minimal JS.
  - **Patterns:** semantic HTML, BEM naming, responsive grid.
  - **Ports & Adapters:** browser DOM input, Formspree POST.

## 4. Data Architecture
### 4.1 Logical Data Model
```mermaid
erDiagram
    PROJECT {
        string project_id
        string title
        string description
        string image_url
        string tech_stack
        string demo_url
        string repo_url
        int display_order
    }
    TAG {
        string tag_id
        string name
    }
    CONTACT_FORM {
        string form_id
        string endpoint_url
        string spam_token
    }
    SUBMISSION {
        string submission_id
        string name
        string email
        string message
        string created_at
        string status
        string client_ip
    }
    PROJECT ||--o{ TAG : uses
    CONTACT_FORM ||--o{ SUBMISSION : creates
```

### 4.2 Data Ownership
- **UI Module:** owns project metadata and static content.
- **Formspree:** owns submission records.

### 4.3 Data Flow
```mermaid
graph LR
    U[Visitor] --> Fm[Contact Form]
    Fm --> V[Client Validation]
    V --> S[Formspree]
    S --> R[Success/Error Response]
    R --> U
```

### 4.4 Data Storage Strategy
- Static assets in CDN.
- Form submissions stored by Formspree.

## 5. Integration Architecture
### 5.1 Integration Requirements
- Formspree API for contact submissions.
- Client-side validation and error handling before POST.
- Response handling for success and error states.
- Rate-limit handling: detect $429$ and guide user to retry after cooldown.
- Error UX: inline field errors, banner for service errors, preserve input on failure.

### 5.2 Interaction Diagram
```mermaid
sequenceDiagram
    participant U as Visitor
    participant W as Website
    participant F as Formspree
    U->>W: Submit form
    W->>W: Validate fields (required, email format)
    W->>F: POST /f/{formId}
    F-->>W: 200 OK (success)
    W-->>U: Show success message
    F-->>W: 4xx (validation/error)
    W-->>U: Show error message, keep inputs
    F-->>W: 429 Too Many Requests
    W-->>U: Show rate-limit notice and retry guidance
```

### 5.3 Communication Patterns
- Sync HTTPS POST for form submission.
- Client-side validation and retry guidance on error.
- Graceful degradation if external form service is unavailable.

### 5.4 API Specification
| Method | Path | Service | Description | Auth |
|---|---|---|---|---|
| GET | / | UI | Home page with hero background image | None |
| GET | /#about | UI | About section | None |
| GET | /#projects | UI | Projects section with cards | None |
| GET | /#contact | UI | Contact section | None |
| GET | /assets/css/styles.min.css | UI | Minified stylesheet | None |
| GET | /assets/img/hero@1x.webp | UI | Hero background image (1x) | None |
| GET | /assets/img/hero@2x.webp | UI | Hero background image (2x) | None |
| GET | /assets/img/project-*.webp | UI | Project card images | None |
| GET | /assets/icons/*.svg | UI | Social icons | None |
| POST | /f/{formId} | Formspree | Submit contact form; handle 200/4xx/429 | None |

## 6. Security Architecture
- **Auth:** none; public site.
- **Data Protection:** HTTPS enforced by host; no PII storage on site.
- **Network:** CDN + host WAF/rate limiting.
- **CSP:** strict `Content-Security-Policy` allowing self, CDN assets, and Formspree endpoint only.
- **Anti-spam:** honeypot field, client-side rate limiting, and Formspree spam protection.
- **Referrer Policy:** `Referrer-Policy: strict-origin-when-cross-origin`.

## 7. Technology Stack
### 7.1 Technology Decisions
| Layer | Technology | Version | Justification |
|---|---|---|---|
| Frontend | HTML5 | Latest | Semantic, accessible |
| Styling | CSS3 | Latest | Responsive, theming |
| JS | Vanilla JS | Latest | Minimal validation/UX |
| Hosting | Netlify or GitHub Pages | Latest | CDN, SSL, CI |
| Form | Formspree | v3 | Simple form handling |
| CI/CD | GitHub Actions | Latest | Automated deploy |

### 7.2 Technology Architecture Diagram
```mermaid
graph LR
    C[GitHub Repo] --> CI[GitHub Actions]
    CI --> H[CDN Hosting]
    H --> U[Visitors]
```

## 8. Deployment Architecture
### 8.1 Deployment Diagram
```mermaid
graph TD
    Dev[Developer] --> Git[GitHub Repo]
    Git --> CI[Actions]
    CI --> Net[CDN Hosting]
    Net --> U[Visitors]
```

### 8.2 Environment Strategy
- **Dev:** local VS Code with live preview.
- **Staging (optional):** preview deploy.
- **Prod:** CDN hosting.

### 8.3 Scalability & High Availability
- CDN caching, multi-region edge delivery.

### 8.4 CI/CD Pipeline
- Push to main triggers build, minification, and deploy.

## 9. Non-Functional Requirements Mapping
- **Performance:**  
  - Image optimization: WebP, `srcset` for 1x/2x, `sizes`, `loading="lazy"` for project images, hero preloaded.  
  - CSS/HTML minification and gzip/brotli via CDN.  
  - Target $LCP < 2s$.
- **Accessibility:**  
  - Semantic landmarks: `<header> <nav> <main> <section> <footer>`.  
  - Contrast ratio $\ge 4.5:1$.  
  - Keyboard navigation with visible focus states.  
  - Alt text for all images, `aria-label` for icon links.  
  - Labeled form inputs and validation messages.
- **Responsive Design:**  
  - Breakpoints at 480px, 768px, 1024px.  
  - Fluid grid with `max-width` containers and `clamp()` typography.  
  - Mobile-first nav collapse.
- **Availability:** CDN uptime best-effort.  
- **Observability:** host analytics, basic logs.

## 10. Architecture Decision Records (ADRs)
1. **Static Hosting**
   - **Context:** simple portfolio.
   - **Alternatives:** dynamic backend.
   - **Decision:** static site.
   - **Consequences & Trade-offs:** no server-side logic; simplicity and performance.
2. **Third-party Form**
   - **Context:** contact form handling.
   - **Alternatives:** custom API.
   - **Decision:** Formspree.
   - **Consequences & Trade-offs:** external dependency, fast delivery.
3. **Accessibility Techniques**
   - **Context:** WCAG compliance requirement.
   - **Alternatives:** minimal semantic markup.
   - **Decision:** semantic landmarks, contrast targets, keyboard navigation, alt text.
   - **Consequences & Trade-offs:** more upfront effort, improved usability.

## 11. Design Decisions Documentation
- **Format:** Markdown ADRs, one decision per file.
- **Location:** `/docs/adr/` in repository root.
- **Naming:** `ADR-0001-static-hosting.md`, `ADR-0002-formspree.md`, etc.
- **Contents:** context, alternatives, decision, consequences.