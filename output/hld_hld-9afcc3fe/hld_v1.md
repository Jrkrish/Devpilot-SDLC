# High-Level Design Document

## 1. Executive Summary
### 1.1 Purpose & Scope
The purpose of this High-Level Design (HLD) document is to provide a comprehensive overview of the architecture for the Contacts tab of the JK Manufacturing website. The scope includes the implementation of a contact form, email, phone numbers, office address, location map integration, and customer inquiry submission functionality.

### 1.2 Business Drivers & Objectives
- Improve customer engagement
- Increase customer inquiries
- Enhance customer support
- Protect against spam and malicious activity
- Ensure accessibility for users with disabilities

### 1.3 Key Stakeholders
- Customers of JK Manufacturing
- Support team members
- Site administrators
- Users with disabilities

### 1.4 Architecture Principles
1. **Microservices Architecture**: The solution will utilize a microservices architecture to ensure scalability and flexibility.
2. **Event-Driven Design**: The system will be designed with event-driven principles to handle customer inquiries and form submissions efficiently.
3. **Security**: The solution must ensure secure protocols for email transmission and data storage.
4. **Accessibility**: The Contacts tab must follow Web Content Accessibility Guidelines (WCAG 2.1).
5. **Performance**: The system must ensure a response time of less than 2 seconds and handle at least 100 concurrent users.

## 2. System Context
### 2.1 System Context Diagram
```mermaid
graph LR
    A[Customer] -->|Submits Inquiry|> B[Contacts Tab]
    B -->|Sends Email|> C[Support Team]
    B -->|Stores Inquiry|> D[Database]
    E[Location Map] -->|Displays Office Location|> B
```

### 2.2 Explanation of System Boundaries
The system boundary includes the Contacts tab, the contact form, the location map, and the support team's email inbox. External integrations include the email service for sending notifications and the database for storing inquiries.

## 3. Application Architecture
### 3.1 Architecture Overview Diagram
```mermaid
graph LR
    A[Contacts Tab] -->|Uses|> B[Contact Form Service]
    A -->|Uses|> C[Location Map Service]
    B -->|Sends Inquiry|> D[Inquiry Service]
    D -->|Stores in|> E[Database]
    D -->|Sends Notification|> F[Email Service]
```

### 3.2 Architecture Style Justification
The microservices architecture was chosen for its scalability and flexibility. This allows each component (contact form, location map, inquiry handling) to be developed, deployed, and scaled independently.

### 3.3 Service Catalog
#### Contact Form Service
- **Responsibility**: Handles contact form submissions.
- **Functionality**:
  - Validates user input.
  - Sends inquiries to the support team.
  - Stores inquiries in the database.

#### Location Map Service
- **Responsibility**: Integrates and displays the location map.
- **Functionality**:
  - Displays the office location.
  - Allows users to get directions.

## 4. Data Architecture
### 4.1 Logical Data Model Diagram
```mermaid
erDiagram
    CUSTOMER ||--o{ INQUIRY : submits
    INQUIRY ||--|| CONTACT_FORM : uses
```

### 4.2 Data Ownership
The Inquiry Service owns inquiries and contact form data. The database stores all inquiries for easy access and management.

### 4.3 Data Flow Diagram
```mermaid
graph LR
    A[Customer] -->|Submits Inquiry|> B[Contact Form Service]
    B -->|Validates Input|> B
    B -->|Stores Inquiry|> C[Database]
    B -->|Sends Notification|> D[Email Service]
```

### 4.4 Data Storage Strategy
The system uses a relational database (MySQL) for storing inquiries and contact form data. Caching (Redis) is used to improve performance.

## 5. Integration Architecture
### 5.1 Integration Requirements
- The contact form service integrates with the email service to send notifications.
- The location map service integrates with Google Maps for displaying the office location.

### 5.2 Interaction Diagram
```mermaid
sequenceDiagram
    participant Customer as "Customer"
    participant ContactFormService as "Contact Form Service"
    participant EmailService as "Email Service"
    Customer->>ContactFormService: Submits Inquiry
    ContactFormService-->>EmailService: Sends Notification
    EmailService-->>Customer: Sends Confirmation
```

### 5.3 Communication Patterns
The system uses synchronous RESTful APIs for service-to-service communication and asynchronous messaging for notifications.

### 5.4 API Specification Table
| Method | Path | Service | Description | Auth |
| --- | --- | --- | --- | --- |
| POST | /inquiries | ContactFormService | Submits a new inquiry | OAuth2 |
| GET | /location | LocationMapService | Retrieves office location | OAuth2 |
| POST | /email | EmailService | Sends email notification | OAuth2 |

## 6. Security Architecture
### 6.1 Authentication & Authorization
The system uses OAuth2 for authentication and authorization.

### 6.2 Data Protection
- Data is encrypted at rest and in transit.
- The system implements role-based access control (RBAC).

### 6.3 Network Security
- The system uses a Web Application Firewall (WAF) and rate limiting to prevent attacks.

## 7. Technology Stack
### 7.1 Technology Decisions Table
| Layer | Technology | Version | Justification |
| --- | --- | --- | --- |
| Frontend | React | 18.2.0 | Scalability and maintainability |
| Backend | Node.js | 16.15.0 | Performance and ecosystem |
| Database | MySQL | 8.0.28 | Reliability and scalability |
| Cache | Redis | 6.2.4 | Performance improvement |

## 8. Deployment Architecture
### 8.1 Deployment Diagram
```mermaid
graph LR
    A[Cloud Provider] -->|Hosts|> B[Load Balancer]
    B -->|Routes to|> C[Container Orchestration]
    C -->|Runs|> D[Microservices]
```

### 8.2 Environment Strategy
The system uses separate environments for development, staging, and production.

### 8.3 Scalability & High Availability
The system uses auto-scaling and replicas to ensure high availability.

## 9. Non-Functional Requirements Mapping
### 9.1 Performance Targets
- Response time: less than 2 seconds
- Throughput: handle at least 100 concurrent users

### 9.2 Availability & Disaster Recovery
- SLA: 99.9% uptime

### 9.3 Observability
- Logging: ELK Stack
- Metrics: Prometheus and Grafana

## 10. Architecture Decision Records (ADRs)
### 10.1 ADR-001: Technology Stack Decision
- **Context**: The need for a scalable and maintainable technology stack.
- **Alternatives Considered**: .NET Core, Python.
- **Decision**: Node.js and React.
- **Consequences & Trade-offs**: Performance, ecosystem, and developer familiarity.

### 10.2 ADR-002: Database Decision
- **Context**: The need for a reliable and scalable database.
- **Alternatives Considered**: PostgreSQL, MongoDB.
- **Decision**: MySQL.
- **Consequences & Trade-offs**: Data consistency, scalability, and support.

This High-Level Design document provides a comprehensive overview of the architecture for the Contacts tab of the JK Manufacturing website, ensuring that it meets the business drivers, objectives, and non-functional requirements.