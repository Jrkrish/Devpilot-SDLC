# High-Level Design Document

## 1. Executive Summary
- 1.1 Purpose & Scope: The purpose of this document is to outline the high-level design for a professional portfolio website. The scope includes creating a responsive, accessible, and visually appealing website with a navigation bar, hero section, about section, projects section, contact section, and footer.
- 1.2 Business Drivers & Objectives: The primary objective is to create a professional online presence, showcasing skills and experience, and enabling easy contact and communication.
- 1.3 Key Stakeholders: The key stakeholders are potential clients, visitors, and the developer themselves.
- 1.4 Architecture Principles:
    1. **Separation of Concerns**: Keep HTML, CSS, and JavaScript separate to maintain a clean and organized codebase.
    2. **Responsive Design**: Ensure the website is accessible and usable on all devices, including desktops, laptops, tablets, and mobile phones.
    3. **Accessibility**: Follow WCAG guidelines to ensure the website is accessible to all users, regardless of abilities.
    4. **Performance**: Optimize images and minimize load time to ensure a smooth user experience.
    5. **Security**: Implement basic security measures, such as validating user input and protecting against common web attacks.

## 2. System Context
- 2.1 System Context Diagram:
```mermaid
graph LR
    A[Visitor] --> B[Portfolio Website]
    B --> C[GitHub]
    B --> D[Social Media]
    B --> E[Email]
```
- 2.2 Explanation of system boundaries, external integrations, and user channels: The portfolio website will be the primary interface for visitors to interact with the developer's online presence. The website will integrate with GitHub to showcase portfolio projects and social media platforms for additional connectivity.

## 3. Application Architecture
- 3.1 Architecture Overview Diagram:
```mermaid
graph LR
    A[HTML] --> B[CSS]
    B --> C[JavaScript]
    C --> D[Assets]
    D --> E[GitHub]
    E --> F[Social Media]
```
- 3.2 Architecture Style Justification: A monolithic architecture is suitable for a small, personal website, as it allows for a simple and straightforward implementation.
- 3.3 Service Catalog:
    - **Index.html**: Responsible for rendering the home page, including the navigation bar, hero section, and introduction.
    - **About.html**: Responsible for rendering the about section, including personal information, skills, and professional background.
    - **Projects.html**: Responsible for rendering the projects section, including project cards and details.
    - **Contact.html**: Responsible for rendering the contact section, including a contact form and social media links.
    - **Style.css**: Responsible for styling the website, including layout, typography, and color scheme.
    - **Script.js**: Responsible for adding interactivity to the website, including navigation and form validation.

## 4. Data Architecture
- 4.1 Logical Data Model Diagram:
```mermaid
erDiagram
    PROJECT ||--o{ CATEGORY : has
    PROJECT {
        string title
        string description
        string image
        string link
    }
    CATEGORY {
        string name
    }
```
- 4.2 Data Ownership per service: The `Projects.html` service owns the project data, including title, description, image, and link.
- 4.3 Data Flow Diagram:
```mermaid
graph LR
    A[User] --> B[Contact Form]
    B --> C[Email]
    C --> D[Developer]
    D --> E[Response]
    E --> A
```
- 4.4 Data Storage Strategy: The website will use local storage to store project data, and email will be used for communication.

## 5. Integration Architecture
- 5.1 Integration Requirements:
    - Integrate with GitHub to showcase portfolio projects
    - Integrate with social media platforms for additional connectivity
- 5.2 Interaction Diagram:
```mermaid
sequenceDiagram
    participant Visitor as Visitor
    participant Website as Website
    participant GitHub as GitHub
    participant SocialMedia as Social Media
    Visitor->>Website: Visit website
    Website->>GitHub: Fetch project data
    GitHub->>Website: Return project data
    Website->>SocialMedia: Fetch social media links
    SocialMedia->>Website: Return social media links
```
- 5.3 Communication Patterns: The website will use RESTful APIs to fetch project data from GitHub and social media links from social media platforms.
- 5.4 API Specification Table:
| Method | Path | Service | Description | Auth |
| --- | --- | --- | --- | --- |
| GET | /projects | Projects.html | Fetch project data | None |
| GET | /social-media | Social Media | Fetch social media links | None |
| POST | /contact | Contact.html | Send contact form data | None |

## 6. Security Architecture
- 6.1 Authentication & Authorization strategy: The website will use basic authentication for email communication.
- 6.2 Data protection: The website will use HTTPS to protect data in transit.
- 6.3 Network security: The website will use a web application firewall (WAF) to protect against common web attacks.

## 7. Technology Stack
- 7.1 Technology Decisions Table:
| Layer | Technology | Version | Justification |
| --- | --- | --- | --- |
| Frontend | HTML | 5 | Standard markup language |
| Frontend | CSS | 3 | Standard styling language |
| Frontend | JavaScript | ES6 | Standard scripting language |
| Backend | None | - | Not required for a static website |
| Database | None | - | Not required for a static website |
| Cache | None | - | Not required for a static website |
| Message Broker | None | - | Not required for a static website |
- 7.2 Technology Architecture Diagram:
```mermaid
graph LR
    A[HTML] --> B[CSS]
    B --> C[JavaScript]
    C --> D[Browser]
```

## 8. Deployment Architecture
- 8.1 Deployment Diagram:
```mermaid
graph LR
    A[Code] --> B[GitHub Pages]
    B --> C[Domain Name]
    C --> D[Visitor]
```
- 8.2 Environment Strategy: The website will be deployed to a production environment using GitHub Pages.
- 8.3 Scalability & High Availability approach: The website will use GitHub Pages' built-in scalability and high availability features.
- 8.4 CI/CD Pipeline overview: The website will use GitHub Actions to automate deployment and testing.

## 9. Non-Functional Requirements Mapping
- 9.1 Performance targets: The website should load within 3 seconds on a desktop device and 5 seconds on a mobile device.
- 9.2 Availability & Disaster Recovery: The website should be available 99.9% of the time, with a recovery time objective (RTO) of 1 hour and a recovery point objective (RPO) of 1 day.
- 9.3 Observability: The website will use Google Analytics to track user behavior and monitor performance.

## 10. Architecture Decision Records (ADRs)
- **ADR-001**: Use a monolithic architecture for the website, as it is a small, personal project.
- **ADR-002**: Use GitHub Pages for deployment, as it provides a simple and free way to host a static website.
- **ADR-003**: Use HTML, CSS, and JavaScript for the frontend, as they are standard technologies for web development.
- **ADR-004**: Use a web application firewall (WAF) to protect against common web attacks.
- **ADR-005**: Use HTTPS to protect data in transit.