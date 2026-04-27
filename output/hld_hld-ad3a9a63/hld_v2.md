# High-Level Design Document

## 1. Executive Summary

### 1.1 Purpose & Scope
This High-Level Design (HLD) document outlines the architecture for a highly optimized, accessible, and responsive Personal Portfolio website. The scope encompasses the design, deployment, and operational architecture of a static frontend application capable of showcasing a professional background, portfolio projects, and facilitating user communication via a serverless contact integration.

### 1.2 Business Drivers & Objectives
- **Professional Presence:** Establish a robust online identity to showcase technical abilities.
- **Global Reach & Speed:** Ensure fast load times globally to minimize bounce rates.
- **Minimal Operational Overhead:** Leverage serverless and static hosting paradigms to reduce maintenance and hosting costs effectively to zero.
- **Accessibility:** Ensure compliance with WCAG guidelines for universal inclusivity.

### 1.3 Key Stakeholders
- **Site Owner (Developer):** Maintains content, deploys updates, and receives contact messages.
- **Site Visitors (Employers/Clients):** Consume the portfolio content and trigger contact events.

### 1.4 Architecture Principles
1. **Serverless First:** Rely on managed, serverless, or third-party SaaS for backend capabilities (form processing) to eliminate server patching and maintenance.
2. **Static by Default:** Generate and serve static assets (HTML/CSS) via a CDN to maximize performance and security.
3. **Mobile-First Design:** Core layouts must prioritize mobile viewports using fluid grids and flexible media.
4. **Zero-Trust Client:** Assume all client-side inputs (contact form) are malicious; rely on backend APIs for sanitization and anti-spam (e.g., reCAPTCHA).

## 2. System Context

### 2.1 System Context Diagram

```mermaid
graph LR
    User[Web Visitor] -->|Accesses via HTTPS| CDN[GitHub Pages CDN]
    CDN -->|Serves Static Assets| UI[Frontend Portfolio Assets]
    User -->|Submits Contact Form| FormAPI[Formspree API]
    FormAPI -->|Delivers Email| SMTP[Email Provider]
    SMTP -->|Receives Email| Owner[Site Owner]
```

### 2.2 Explanation of System Boundaries
The solution boundary is strictly defined around the static frontend assets and the Continuous Integration/Continuous Deployment (CI/CD) pipelines required to build and deploy them. External integrations include the Content Delivery Network (GitHub Pages Edge), an external Contact API (Formspree) acting as a serverless backend proxy, and the Site Owner's email infrastructure. The web browser serves as the thick client rendering the Monolithic UI.

## 3. Application Architecture

### 3.1 Architecture Overview Diagram

```mermaid
graph TD
    subgraph Client [Browser / Client Edge]
        DOM[HTML Document]
        Styles[CSS Object Model]
        DOM --- Styles
    end
    
    subgraph GitHost [GitHub Repository]
        Source[Source Code Main Branch]
    end
    
    subgraph CI_CD [GitHub Actions]
        Linter[HTML/CSS Linter]
        Minifier[Asset Minifier]
        Deploy[Pages Deploy Action]
        Source --> Linter
        Linter --> Minifier
        Minifier --> Deploy
    end
    
    subgraph Infrastructure [Target Environment]
        GHPages[GitHub Pages Environment]
        Deploy --> GHPages
    end
    
    subgraph External [External Services]
        Formspree[Formspree Serverless Handler]
    end
    
    DOM -->|POST via HTML Form| Formspree
    GHPages -->|Serves on Request| Client
```

### 3.2 Architecture Style Justification
The **Static Website (Client-side Monolith)** paired with a **Serverless Action Handler** architecture style was chosen. A Single Page Application (SPA) using React/Angular is explicitly rejected (ADR-001) because the application is completely stateless, content-heavy rather than interaction-heavy, and minimizing Total Blocking Time (TBT) is paramount. Serving raw, semantic HTML5/CSS3 directly from an Edge CDN yields a lower Time to First Byte (TTFB) and superior SEO performance compared to client-side bootstrapped environments.

### 3.3 Service Catalog

**1. Portfolio Web UI (Frontend)**
- **Responsibility:** Render the visual interface and handle user interactions locally.
- **Detailed Functionality:** 
  - Responsive navigation (Home, About, Projects, Contact).
  - Projects grid displaying images, tech stacks, and links.
  - Semantic tagging for WCAG compliance.
- **Components:** HTML5, CSS3 Grid/Flexbox, localized image assets.
- **Key Design Patterns:** Mobile-First Responsive Web Design, BEM (Block Element Modifier) for CSS styling.
- **Ports & Adapters:** Outputs standard HTTP `POST` requests to external APIs.

**2. Form Notification Service (Backend/API)**
- **Responsibility:** Ingest, sanitize, and forward visitor contact queries asynchronously.
- **Detailed Functionality:**
  - Receive web form payloads securely.
  - Execute spam filtering and bot mitigation mechanisms.
  - Forward validated messages to the Site Owner's secure mailbox.
- **Components:** Formspree API (or Netlify Forms).
- **Key Design Patterns:** Webhook integration, asynchronous event dispatching.
- **Ports & Adapters:** Exposes a public REST-like `POST` endpoint receiving `application/x-www-form-urlencoded` data.

## 4. Data Architecture

### 4.1 Logical Data Model Diagram

```mermaid
erDiagram
    PORTFOLIO_OWNER ||--o{ PROJECT : "has"
    PORTFOLIO_OWNER ||--o{ SKILL : "possesses"
    PORTFOLIO_OWNER ||--o{ SOCIAL_LINK : "displays in footer"
    PORTFOLIO_OWNER {
        string name
        string role
        string bio
        string email
    }
    PROJECT {
        string title
        string description
        string thumbnailUrl
        string liveDemoUrl
        string gitHubUrl
        string techStack
    }
    SKILL {
        string category
        string skillName
    }
    SOCIAL_LINK {
        string platform
        string targetUrl
        string iconClass
    }
    CONTACT_MESSAGE {
        string senderName
        string senderEmail
        string messageBody
        datetime timestamp
    }
    VISITOR ||--o{ CONTACT_MESSAGE : "submits"
```

### 4.2 Data Ownership per Service
- **Portfolio Web UI:** Owns `PORTFOLIO_OWNER`, `PROJECT`, `SKILL`, and `SOCIAL_LINK` entities. These are hardcoded as static markup, effectively acting as an immutable data store compiled at build time.
- **Form Notification Service:** Owns the `CONTACT_MESSAGE` entity as transient data in motion, dropping the payload once delivered downstream via SMTP.

### 4.3 Data Flow Diagram
```mermaid
graph LR
    Input[Visitor fills Contact Form] -->|Form Submit| Browser[Browser Web API]
    Browser -->|HTTP POST| FormAPI[Formspree Form Handler]
    FormAPI --> Validation{{Is Spam?}}
    Validation -- Yes --> Drop[Discard Payload]
    Validation -- No --> Store[Log Transient Metadata]
    Store --> Dispatch[SMTP Dispatch]
    Dispatch --> Delivery[Owner Inbox]
```

### 4.4 Data Storage Strategy
- **Static Artifacts:** Stored in a Git version control system (GitHub) serving as the single source of truth.
- **Caching Layer:** Aggressive Edge caching via GitHub Pages CDN for `.html`, `.css`, and `.jpg`/`.png` files.
- **Transient Form Data:** Leveraging the third-party provider's ephemeral storage just long enough to process and route the payload (Stateless transition). No direct database requires deployment or management.

## 5. Integration Architecture

### 5.1 Integration Requirements
1. **GitHub to GitHub Pages:** Automated synchronization via Git pushes.
2. **Frontend to Formspree:** Unauthenticated external webhook trigger for the contact form functionality.

### 5.2 Interaction Diagram

```mermaid
sequenceDiagram
    participant User as Site Visitor
    participant Browser
    participant CDN as GitHub Pages
    participant API as Formspree API
    participant Mail as Developer Mailbox

    User->>Browser: Navigate to /index.html#contact
    Browser->>CDN: GET /index.html
    CDN-->>Browser: 200 OK (HTML Payload)
    
    User->>Browser: Fill Name, Email, Msg
    User->>Browser: Click 'Send'
    Browser->>API: POST /f/{UUID} (Form Data)
    API-->>Browser: 302 Redirect (Success Page) or 200 OK
    Browser-->>User: Show Success Notification
    
    API->>Mail: Trigger SMTP Delivery
    Mail-->>API: 250 OK Message Accepted
```

### 5.3 Communication Patterns
- **Synchronous Resource Fetching:** Standard HTTP GET requests for static assets, leveraging browser-level caching.
- **Synchronous Form Submission:** HTTP POST request to Formspree, utilizing `application/x-www-form-urlencoded`. Modern approaches may intercept this with fetch/XHR, but raw native HTML form submission is the baseline fallback for zero-JS constraints.

### 5.4 API Specification Table

| Method | Path | Service | Description | Auth |
|---|---|---|---|---|
| `GET` | `/` | WebUI | Root page entry / Home | None |
| `GET` | `/index.html` | WebUI | Explicit index resolution | None |
| `GET` | `/styles.css` | WebUI | Main stylesheet rendering | None |
| `GET` | `/assets/img/*` | WebUI | Optimized image assets mapping | None |
| `GET` | `/manifest.json` | WebUI | Web App Manifest for accessibility/PWA | None |
| `GET` | `/robots.txt` | WebUI | Search engine crawler instructions | None |
| `GET` | `/sitemap.xml` | WebUI | XML sitemap for SEO | None |
| `GET` | `/redirect/resume.pdf` | WebUI | Static routing to resume download | None |
| `POST` | `/f/{form-id}` | Formspree | Endpoint to ingest form fields (`name`,`email`,`message`) | Unauthenticated/CORS |

## 6. Security Architecture

### 6.1 Authentication & Authorization Strategy
- No user accounts exist on the system (Public accessibility).
- **Service Identity:** Deployment authorization is constrained via GitHub Actions leveraging OIDC tokens to deploy to GitHub Pages.

### 6.2 Data Protection
- **In Transit:** Mandatory Enforced HTTPS (TLS 1.2/1.3) utilizing automatic Let's Encrypt certificates provisioned via the hosting provider.
- **PII Handling:** The contact form collects PII (Name, Email). To comply with GDPR/CCPA, the site does not track cookies or store user data in `localStorage`. Formspree processes PII transiently according to their own DPA and SOC2 compliance.

### 6.3 Network Security
- **WAF & Rate Limiting:** Formspree implements invisible rate limiting on form submissions (e.g., 50 submissions per month for free tiers).
- **Security Headers:** Implementation of CSP (Content Security Policy), `X-Content-Type-Options: nosniff`, and `X-Frame-Options: DENY` via `<meta>` tags or deployment config (subject to GitHub Pages constraints).

## 7. Technology Stack

### 7.1 Technology Decisions Table

| Layer | Technology | Version | Justification |
|---|---|---|---|
| Frontend Markup | Semantic HTML | HTML5.3 | Standardized, accessible, zero-dependency. |
| Styling | CSS (Flexbox/Grid) | CSS Snapshot 2023 | Built-in device responsiveness without bulky frameworks. |
| Image Optimization | WebP/SVG | WebP v1.3.2 / SVG 1.1 | Highly compressed formats directly embedded or referenced to ensure performance NFRs. |
| Hosting / CDN | GitHub Pages | Current Edge | Free for public repos, offers automatic SSL and global CDN distribution edge. |
| Form Backend | Formspree | API v1 | Enables backend form capabilities strictly through HTML attributes, zero server needed. |
| CI/CD | GitHub Actions | `v3.x` / `v4.x` | Deep integration with repo, simple YAML configuration for linters and automated deployments. |

### 7.2 Technology Architecture Diagram

```mermaid
graph TD
    subgraph Presentation
        H5[HTML5.3]
        C3[CSS Snapshot 2023]
        VD[Vanilla DOM]
    end
    
    subgraph DevOps
        GA[GitHub Actions v3.x]
        GH[GitHub Source Control]
    end
    
    subgraph Infrastructure
        CDN[Edge Caching Nodes]
        TLS[Let's Encrypt SSL/TLS]
    end
    
    subgraph External Dependencies
        FS[Formspree API v1]
    end
    
    GH --> GA
    GA --> CDN
    CDN --> TLS
    TLS --> H5
    H5 --> C3
    VD -.-> FS
```

## 8. Deployment Architecture

### 8.1 Deployment Diagram

```mermaid
graph TD
    subgraph GitHub_Cloud [GitHub Enterprise Cloud]
        Repo[(Git Repository)]
        Action[Deploy Workflow Action]
        Repo -->|Triggers| Action
    end
    
    subgraph Production_Environment [GitHub Pages Global CDN]
        DNS[Custom/Subdomain DNS]
        EdgeEU[EU Edge Node]
        EdgeUS[US Edge Node]
        EdgeAP[AP Edge Node]
        
        Action -->|Publishes Built Artifacts| DNS
        DNS --> EdgeEU
        DNS --> EdgeUS
        DNS --> EdgeAP
    end
    
    User1[User in Europe] --> EdgeEU
    User2[User in Americas] --> EdgeUS
    User3[User in Asia] --> EdgeAP
```

### 8.2 Environment Strategy
- **Dev:** Localhost. Managed fully offline through native file viewing (`file:///.../index.html`) or lightweight local server (e.g., VS Code Live Server).
- **Production:** `main` branch deployed transparently to the GitHub Pages environment. Due to the simplicity, no staging environment is provisioned; rollback is achieved via `git revert`.

### 8.3 Scalability & High Availability Approach
The static files are globally distributed across the CDN. Assuming infinite scalability, the throughput is bound strictly by the external API limits (Formspree). If the API limit is hit or the service goes down:
- **Graceful Degradation & Resiliency:** If the Formspree API returns a `429 Too Many Requests` or `500 Internal Server Error`, the frontend will display a visually cohesive inline error message within the `<form>` DOM node advising the user to use the alternative contact methods listed in the footer (e.g., LinkedIn, direct email via `mailto:` link), ensuring the user experience state remains unbroken.

### 8.4 CI/CD Pipeline Overview
1. Code committed to `main`.
2. `actions/checkout@v3` pulls the source.
3. Super-linter validates HTML and CSS syntax.
4. `actions/upload-pages-artifact@v3` bundles the `./src` directory.
5. `actions/deploy-pages@v4` publishes to the final environment.

## 9. Non-Functional Requirements Mapping

### 9.1 Performance
- **Target Metrics:** Largest Contentful Paint (LCP) $ < 2.5s $; First Input Delay (FID) $ < 100ms $; Cumulative Layout Shift (CLS) $ < 0.1 $.
- **Implementation:** Deferring non-critical CSS, utilizing `picture` tags with `loading="lazy"` on project thumbnails below the fold. To guarantee CLS $ < 0.1 $, the architectural mechanism requires explicitly defining `width` and `height` attributes on all HTML `<img>` tags to ensure the browser strictly allocates semantic space before layout rendering.

### 9.2 Availability & Disaster Recovery
- **SLA:** 99.9% availability matching GitHub Pages underlying SLA.
- **RTO/RPO:** Zero minutes RPO (data stored in Git), ~2 minutes RTO (re-deploying action pipeline manually if required).

### 9.3 Observability
As a static website, full APM tooling (like Datadog/New Relic) is oversized.
- **Uptime Monitoring:** External free tool (e.g., UptimeRobot) pinging the site.
- **Analytics:** Minimal privacy-focused analytic scripts (e.g., Plausible) if traffic logging is desired without violating zero-cookie rules.

## 10. Architecture Decision Records (ADRs)

### ADR-001: Use Static HTML/CSS vs. JS Framework
- **Context:** Delivering a lightweight portfolio within budget and technical constraints.
- **Alternatives Considered:** React (Next.js), Vue (Nuxt).
- **Decision:** Use raw vanilla Semantic HTML5 and CSS3.
- **Consequences & Trade-offs:** Zero build-step required for transpilation. Blazing fast client loads. The trade-off is higher maintenance if the portfolio grows past a dozen projects, as templating is manual.

### ADR-002: Use Flexbox and Grid for Layout
- **Context:** The site requires extensive responsive design capabilities across various devices.
- **Alternatives Considered:** Bootstrap, Tailwind CSS.
- **Decision:** Utilize native CSS Flexbox for 1-dimensional layouts (navbars) and CSS Grid for 2-dimensional layouts (Projects pane).
- **Consequences & Trade-offs:** Eliminates bloated external CSS library downloads, improving performance metrics. Requires deeper CSS knowledge to maintain cross-browser compatibility.

### ADR-003: Utilize Third-Party Form Handler
- **Context:** The site lacks a backend server to process contact forms securely.
- **Alternatives Considered:** Custom AWS API Gateway + Lambda + SES.
- **Decision:** Adopt Formspree/Netlify Forms.
- **Consequences & Trade-offs:** Fast time-to-market and zero backend maintenance. Trade-off involves vendor lock-in on the form service and reliance on their free-tier usage limits.

### ADR-004: Semantic HTML for Accessibility
- **Context:** Must pass strict WCAG AA standards.
- **Alternatives Considered:** Extensive manual `aria-*` attribute mappings.
- **Decision:** Rely heavily on native semantic tags (`<header>`, `<main>`, `<section>`, `<footer>`, `<nav>`) inherently supported by screen readers.
- **Consequences & Trade-offs:** Drastically improves out-of-the-box SEO and screen-reader accessibility at no performance cost. Constraint on the developer to ensure proper HTML structure upfront.