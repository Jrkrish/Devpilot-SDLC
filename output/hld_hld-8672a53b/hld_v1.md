# High-Level Design Document
## 1. Executive Summary
- 1.1 Purpose & Scope: The purpose of this document is to outline the high-level design of the JK Manufacturing website's Contacts tab, which includes a contact form, email, phone numbers, office address, location map integration, and customer inquiry submission functionality.
- 1.2 Business Drivers & Objectives: The primary objective is to provide easy access to contact information and enable customers to get in touch with the company, improving customer experience and engagement.
- 1.3 Key Stakeholders: The key stakeholders are JK Manufacturing's customers, sales team, and customer support team.
- 1.4 Architecture Principles:
  - Scalability: The system should be able to handle an increasing number of users and requests.
  - Security: The system should protect user data and prevent unauthorized access.
  - Usability: The system should be easy to use and navigate.
  - Maintainability: The system should be easy to maintain and update.
  - Accessibility: The system should be accessible to users with disabilities.

## 2. System Context
- 2.1 System Context Diagram
```mermaid
graph LR
    participant User as "User"
    participant ContactsTab as "Contacts Tab"
    participant LocationMap as "Location Map"
    participant ContactForm as "Contact Form"
    participant CustomerSupport as "Customer Support"
    User->>ContactsTab: Access Contacts Tab
    ContactsTab->>LocationMap: Display Location Map
    ContactsTab->>ContactForm: Display Contact Form
    ContactForm->>CustomerSupport: Submit Inquiry
```
- 2.2 Explanation of system boundaries, external integrations, and user channels: The system boundaries include the Contacts tab, location map, and contact form. The system integrates with external services such as Google Maps for location mapping. The user channels include web and mobile devices.

## 3. Application Architecture
- 3.1 Architecture Overview Diagram
```mermaid
graph LR
    participant Frontend as "Frontend (React)"
    participant Backend as "Backend (Node.js)"
    participant Database as "Database (MySQL)"
    participant LocationMapService as "Location Map Service (Google Maps)"
    participant MessageBroker as "Message Broker (RabbitMQ)"
    Frontend->>Backend: API Request
    Backend->>Database: Database Query
    Backend->>LocationMapService: Location Map Request
    Backend->>MessageBroker: Send Message
```
- 3.2 Architecture Style Justification: The microservices architecture style was chosen for its scalability, flexibility, and maintainability.
- 3.3 Service Catalog:
  - **ContactService**: Responsible for handling contact form submissions and customer inquiries.
    - Responsibility: Handle contact form submissions and customer inquiries.
    - Detailed Functionality:
      - Validate user input
      - Send confirmation email to user
      - Notify customer support team
    - Components: Frontend, Backend, Database
    - Key Design Patterns: CQRS, Repository
    - Ports & Adapters: REST API, WebSocket
  - **LocationMapService**: Responsible for displaying the company's location map.
    - Responsibility: Display location map.
    - Detailed Functionality:
      - Integrate with Google Maps API
      - Display location map on Contacts tab
    - Components: Frontend, Backend, Location Map API
    - Key Design Patterns: Adapter, Facade
    - Ports & Adapters: REST API, WebSocket

## 4. Data Architecture
- 4.1 Logical Data Model Diagram
```mermaid
erDiagram
    CUSTOMER ||--o{ INQUIRY : submits
    INQUIRY }|..|{ LOCATION : has
    LOCATION ||--|{ COMPANY : is
    COMPANY ||--|{ ADDRESS : has
    ADDRESS ||--|{ CITY : is
    CITY ||--|{ STATE : is
    STATE ||--|{ COUNTRY : is
```
- 4.2 Data Ownership per service: The ContactService owns the customer inquiry data, and the LocationMapService owns the location data.
- 4.3 Data Flow Diagram
```mermaid
graph LR
    participant ContactForm as "Contact Form"
    participant ContactService as "Contact Service"
    participant Database as "Database"
    participant CustomerSupport as "Customer Support"
    ContactForm->>ContactService: Submit Inquiry
    ContactService->>Database: Save Inquiry
    ContactService->>CustomerSupport: Notify Support
```
- 4.4 Data Storage Strategy: The system uses a relational database (MySQL) to store customer inquiry data and location data.

## 5. Integration Architecture
- 5.1 Integration Requirements: The system integrates with Google Maps API for location mapping and RabbitMQ for message brokering.
- 5.2 Interaction Diagram
```mermaid
sequenceDiagram
    participant Frontend as "Frontend"
    participant Backend as "Backend"
    participant LocationMapService as "Location Map Service"
    participant MessageBroker as "Message Broker"
    Frontend->>Backend: API Request
    Backend->>LocationMapService: Location Map Request
    LocationMapService->>Backend: Location Map Response
    Backend->>MessageBroker: Send Message
```
- 5.3 Communication Patterns: The system uses REST API and WebSocket for communication between services.
- 5.4 API Specification Table:
| Method | Path | Service | Description | Auth |
| --- | --- | --- | --- | --- |
| GET | /contacts | ContactService | Retrieve contact information | None |
| POST | /contacts/inquiry | ContactService | Submit customer inquiry | None |
| GET | /location | LocationMapService | Retrieve location map | None |
| POST | /location/search | LocationMapService | Search for location | None |
| GET | /inquiries | ContactService | Retrieve customer inquiries | Authenticated |
| POST | /inquiries | ContactService | Create customer inquiry | Authenticated |
| GET | /inquiries/{id} | ContactService | Retrieve customer inquiry by ID | Authenticated |
| PUT | /inquiries/{id} | ContactService | Update customer inquiry | Authenticated |
| DELETE | /inquiries/{id} | ContactService | Delete customer inquiry | Authenticated |

## 6. Security Architecture
- 6.1 Authentication & Authorization strategy: The system uses OAuth2 for authentication and authorization.
- 6.2 Data protection: The system uses SSL/TLS for encryption and secure data transmission.
- 6.3 Network security: The system uses a web application firewall (WAF) and rate limiting to prevent attacks.

## 7. Technology Stack
- 7.1 Technology Decisions Table:
| Layer | Technology | Version | Justification |
| --- | --- | --- | --- |
| Frontend | React | 17.0.2 | Popular and widely adopted framework for building user interfaces |
| Backend | Node.js | 14.17.0 | Popular and widely adopted framework for building server-side applications |
| Database | MySQL | 8.0.25 | Relational database management system for storing structured data |
| Location Map API | Google Maps | 3.45 | Popular and widely adopted API for location mapping and geocoding |
| Message Broker | RabbitMQ | 3.8.16 | Popular and widely adopted message broker for asynchronous communication |
- 7.2 Technology Architecture Diagram
```mermaid
graph LR
    participant Frontend as "Frontend (React)"
    participant Backend as "Backend (Node.js)"
    participant Database as "Database (MySQL)"
    participant LocationMapService as "Location Map Service (Google Maps)"
    participant MessageBroker as "Message Broker (RabbitMQ)"
    Frontend->>Backend: API Request
    Backend->>Database: Database Query
    Backend->>LocationMapService: Location Map Request
    Backend->>MessageBroker: Send Message
```

## 8. Deployment Architecture
- 8.1 Deployment Diagram
```mermaid
graph LR
    participant CloudProvider as "Cloud Provider (AWS)"
    participant LoadBalancer as "Load Balancer (ELB)"
    participant WebServer as "Web Server (NGINX)"
    participant Backend as "Backend (Node.js)"
    participant Database as "Database (MySQL)"
    participant LocationMapService as "Location Map Service (Google Maps)"
    participant MessageBroker as "Message Broker (RabbitMQ)"
    CloudProvider->>LoadBalancer: Route Traffic
    LoadBalancer->>WebServer: Route Request
    WebServer->>Backend: API Request
    Backend->>Database: Database Query
    Backend->>LocationMapService: Location Map Request
    Backend->>MessageBroker: Send Message
```
- 8.2 Environment Strategy: The system uses a multi-environment approach with separate environments for development, staging, and production.
- 8.3 Scalability & High Availability approach: The system uses auto-scaling and load balancing to ensure high availability and scalability.
- 8.4 CI/CD Pipeline overview: The system uses a CI/CD pipeline to automate testing, building, and deployment of the application.

## 9. Non-Functional Requirements Mapping
- 9.1 Performance targets: The system should respond to requests within 200ms and handle 100 concurrent users.
- 9.2 Availability & Disaster Recovery: The system should have an uptime of 99.99% and recover from disasters within 4 hours.
- 9.3 Observability: The system should have logging, monitoring, and alerting in place to detect and respond to issues.

## 10. Architecture Decision Records (ADRs)
- 10.1 ADR 1: Microservices Architecture
  - Context: The system requires a scalable and maintainable architecture.
  - Alternatives Considered: Monolithic architecture, serverless architecture.
  - Decision: Microservices architecture.
  - Consequences & Trade-offs: Increased complexity, improved scalability and maintainability.
- 10.2 ADR 2: React Frontend
  - Context: The system requires a user-friendly and responsive frontend.
  - Alternatives Considered: Angular, Vue.js.
  - Decision: React.
  - Consequences & Trade-offs: Improved user experience, increased development time.
- 10.3 ADR 3: Node.js Backend
  - Context: The system requires a scalable and efficient backend.
  - Alternatives Considered: Python, Ruby.
  - Decision: Node.js.
  - Consequences & Trade-offs: Improved performance, increased development time.