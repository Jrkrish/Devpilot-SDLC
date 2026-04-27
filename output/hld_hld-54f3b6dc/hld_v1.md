# High-Level Design Document

## 1. Executive Summary
### 1.1 Purpose & Scope
The purpose of this High-Level Design (HLD) document is to provide a comprehensive overview of the architecture for the Contacts tab of the JK Manufacturing website. The scope includes the design of the contact form, location map integration, customer inquiry submission functionality, and security measures.

### 1.2 Business Drivers & Objectives
The key business drivers for this project are:
- Improve customer engagement and support
- Provide easy access to company contact information
- Enhance user experience through a responsive and accessible Contacts tab
- Increase efficiency in handling customer inquiries
- Ensure security and validation of user input to prevent spam and malicious activity

### 1.3 Key Stakeholders
- Customers of JK Manufacturing
- Support team members
- Site administrators
- Users with disabilities

### 1.4 Architecture Principles
The guiding architecture principles for this project are:
1. **Microservices Architecture**: To ensure scalability and maintainability.
2. **Event-Driven Architecture**: For handling customer inquiries and notifications.
3. **Security**: To protect against spam, SQL injection, and cross-site scripting (XSS) attacks.
4. **Accessibility**: To ensure compliance with Web Content Accessibility Guidelines (WCAG 2.1).
5. **Responsiveness**: To provide an optimal user experience across various devices and screen sizes.

## 2. System Context
### 2.1 System Context Diagram
```mermaid
graph LR
    A[Customer] -->|Submits Inquiry| B[Contacts Tab]
    B -->|Sends Inquiry| C[Inquiry Service]
    C -->|Stores Inquiry| D[Database]
    C -->|Sends Notification| E[Support Team]
    E -->|Responds to Inquiry| F[Customer]
```

### 2.2 Explanation of System Boundaries, External Integrations, and User Channels
The system boundaries include the Contacts tab, inquiry service, database, and support team. External integrations involve email services for notifications and Google Maps for location integration. User channels include web and mobile devices.

## 3. Application Architecture
### 3.1 Architecture Overview Diagram
```mermaid
graph LR
    A[Contacts Tab] -->|Contact Form| B[Inquiry Service]
    B -->|Location Map| C[Google Maps]
    B -->|Stores Inquiry| D[Database]
    B -->|Sends Notification| E[Email Service]
    E -->|Notifies| F[Support Team]
```

### 3.2 Architecture Style Justification
The microservices architecture style was chosen for its scalability and maintainability. This allows for independent development and deployment of services.

### 3.3 Service Catalog
#### Inquiry Service
- **Responsibility**: Handles customer inquiries and notifications.
- **Detailed Functionality**:
  - Validates user input
  - Stores inquiries in database
  - Sends notifications to support team
- **Components**: Backend/API, Database
- **Key Design Patterns**: Event-Driven Architecture for handling inquiries and notifications.

## 4. Data Architecture
### 4.1 Logical Data Model Diagram
```mermaid
erDiagram
    CUSTOMER ||--o{ INQUIRY : submits
    INQUIRY ||--|| SUPPORT_TEAM : notifies
```

### 4.2 Data Ownership per Service
The Inquiry Service owns inquiries and customer data.

### 4.3 Data Flow Diagram
```mermaid
graph LR
    A[Customer] -->|Submits Inquiry| B[Inquiry Service]
    B -->|Validates Inquiry| C[Database]
    C -->|Stores Inquiry| D[Database]
```

### 4.4 Data Storage Strategy
A relational database (e.g., MySQL) will be used for storing inquiries and customer data. Caching will be implemented using Redis.

## 5. Integration Architecture
### 5.1 Integration Requirements
- Integration with Google Maps for location display
- Integration with email service for notifications

### 5.2 Interaction Diagram
```mermaid
sequenceDiagram
    participant Customer as "Customer"
    participant ContactsTab as "Contacts Tab"
    participant InquiryService as "Inquiry Service"
    Customer->>ContactsTab: Submits Inquiry
    ContactsTab-->>InquiryService: Sends Inquiry
    InquiryService-->>Database: Stores Inquiry
    InquiryService-->>EmailService: Sends Notification
```

### 5.3 Communication Patterns
- Synchronous communication for contact form submission
- Asynchronous communication for notifications

### 5.4 API Specification Table
| Method | Path | Service | Description | Auth |
| --- | --- | --- | --- | --- |
| POST | /inquiries | Inquiry Service | Submits customer inquiry | None |
| GET | /location | Contacts Tab | Retrieves location data | None |
| GET | /inquiries | Inquiry Service | Retrieves list of inquiries | Authenticated |

## 6. Security Architecture
### 6.1 Authentication & Authorization Strategy
OAuth2 will be used for authentication and authorization.

### 6.2 Data Protection
- Encryption at rest using SSL/TLS
- Secure protocols for email transmission

### 6.3 Network Security
- API gateway for secure access
- WAF for protection against common web attacks

## 7. Technology Stack
### 7.1 Technology Decisions Table
| Layer | Technology | Version | Justification |
| --- | --- | --- | --- |
| Frontend | React | 18.2.0 | Scalability and maintainability |
| Backend | Node.js | 16.15.0 | Performance and ecosystem |
| Database | MySQL | 8.0.28 | Relational database capabilities |
| Cache | Redis | 6.2.4 | High performance caching |

## 8. Deployment Architecture
### 8.1 Deployment Diagram
```mermaid
graph LR
    A[Cloud Provider] -->|Hosts| B[Container Orchestration]
    B -->|Manages| C[Inquiry Service]
    B -->|Manages| D[Contacts Tab]
    C -->|Stores Data| E[Database]
```

### 8.2 Environment Strategy
- Dev, Staging, and Production environments

### 8.3 Scalability & High Availability
- Auto-scaling for Inquiry Service and Contacts Tab
- Load balancing for distributing traffic

## 9. Non-Functional Requirements Mapping
### 9.1 Performance Targets
- Response time: < 500ms
- Throughput: 100 concurrent users

### 9.2 Availability & Disaster Recovery
- SLA: 99.9%
- RTO: 1 hour
- RPO: 1 hour

## 10. Architecture Decision Records (ADRs)
### 10.1 Context
- **ADR-001**: Technology Stack Decision

### 10.2 Alternatives Considered
- Alternative database technologies (e.g., PostgreSQL, MongoDB)

### 10.3 Decision
- Chosen technology stack: React, Node.js, MySQL, Redis

### 10.4 Consequences & Trade-offs
- Scalability and maintainability vs. initial development complexity