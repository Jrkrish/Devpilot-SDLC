# High-Level Design Document

## 1. Executive Summary
- 1.1 Purpose & Scope: The purpose of this document is to outline the high-level design for the Contacts tab on the JK Manufacturing website. The scope includes creating a dedicated Contacts tab with a contact form, displaying the company's email address, phone numbers, and office address, integrating a location map, and providing customer inquiry submission functionality.
- 1.2 Business Drivers & Objectives: The primary drivers for this project are to enhance customer engagement and support by providing easy access to contact information and a seamless way to submit inquiries.
- 1.3 Key Stakeholders: The key stakeholders include the development team, the design team, the customer support team, and the end-users.
- 1.4 Architecture Principles: The guiding principles for this design are:
    1. **User-Centered Design**: The Contacts tab should be intuitive and user-friendly.
    2. **Accessibility**: The tab should follow Web Content Accessibility Guidelines (WCAG 2.1) to ensure accessibility for all users.
    3. **Responsiveness**: The tab should be fully responsive and adaptable to different screen sizes and devices.
    4. **Security**: The contact form should validate user input and handle errors securely.
    5. **Scalability**: The design should be scalable to accommodate increasing traffic and user engagement.
    6. **Maintainability**: The design should be easy to maintain and update.
    7. **Performance**: The design should ensure fast page loads and responsive interactions.

## 2. System Context
- 2.1 System Context Diagram:
```mermaid
graph LR
    A[User] --> B[JK Manufacturing Website]
    B --> C[Contacts Tab]
    C --> D[Contact Form]
    C --> E[Location Map]
    D --> F[Customer Support System]
    E --> G[Google Maps API]
    F --> H[Database]
    G --> H
```
- 2.2 Explanation of system boundaries, external integrations, and user channels: The Contacts tab will be integrated into the existing JK Manufacturing website, with external integrations to Google Maps API for location mapping and a customer support system for handling inquiries. The tab will be accessible through various user channels, including desktop and mobile browsers.

## 3. Application Architecture
- 3.1 Architecture Overview Diagram:
```mermaid
graph LR
    A[Contacts Tab] --> B[Contact Form]
    B --> C[Form Validation]
    C --> D[Error Handling]
    A --> E[Location Map]
    E --> F[Google Maps API]
    F --> G[Location Data]
    G --> H[Database]
    H --> I[Cache]
    I --> J[Message Broker]
    J --> K[API Gateway]
    K --> L[Web Application Firewall]
```
- 3.2 Architecture Style Justification: The microservices architecture style was chosen for its flexibility, scalability, and maintainability. This style allows for the development of independent services that can be easily updated, scaled, or replaced as needed.
- 3.3 Service Catalog:
    - **Contact Form Service**:
        - Responsibility: Handle user input and submission of contact forms.
        - Functionality:
            - Validate user input.
            - Handle errors and display error messages.
            - Submit form data to the customer support system.
        - Components: Frontend (React), Backend (Node.js), Middleware (Express.js), Database (MySQL).
        - Key Design Patterns: CQRS, Repository.
    - **Location Map Service**:
        - Responsibility: Display the company's location on a map.
        - Functionality:
            - Integrate with Google Maps API.
            - Display map markers and provide directions.
        - Components: Frontend (React), Backend (Node.js), Middleware (Express.js), Database (MySQL).
        - Key Design Patterns: Adapter, Facade.

## 4. Data Architecture
- 4.1 Logical Data Model Diagram:
```mermaid
erDiagram
    CUSTOMER ||--o{ INQUIRY : submits
    INQUIRY ||--|| CONTACTFORM : uses
    CONTACTFORM ||--|| LOCATIONMAP : displays
    LOCATIONMAP ||--|| COMPANY : represents
```
- 4.2 Data Ownership per service: The Contact Form Service owns the contact form data, and the Location Map Service owns the location map data.
- 4.3 Data Flow Diagram:
```mermaid
graph LR
    A[User] --> B[Contact Form]
    B --> C[Form Validation]
    C --> D[Error Handling]
    D --> E[Customer Support System]
    E --> F[Database]
    F --> G[Cache]
    G --> H[Message Broker]
    H --> I[API Gateway]
    I --> J[Web Application Firewall]
```
- 4.4 Data Storage Strategy: The data will be stored in a MySQL database, with caching using Redis and message brokering using RabbitMQ. The database will be designed to ensure data consistency and integrity, with regular backups and disaster recovery procedures in place.

## 5. Integration Architecture
- 5.1 Integration Requirements: The Contacts tab will integrate with the Google Maps API and the customer support system.
- 5.2 Interaction Diagram:
```mermaid
sequenceDiagram
    participant User as User
    participant ContactForm as Contact Form
    participant GoogleMapsAPI as Google Maps API
    participant CustomerSupportSystem as Customer Support System
    User->>ContactForm: Submit contact form
    ContactForm->>GoogleMapsAPI: Get location data
    GoogleMapsAPI->>ContactForm: Return location data
    ContactForm->>CustomerSupportSystem: Submit inquiry
    CustomerSupportSystem->>User: Send confirmation email
```
- 5.3 Communication Patterns: The Contacts tab will use RESTful APIs for communication with the Google Maps API and the customer support system.
- 5.4 API Specification Table:
| Method | Path | Service | Description | Auth |
| --- | --- | --- | --- | --- |
| GET | /contacts | Contact Form Service | Get contact form data | None |
| POST | /contacts | Contact Form Service | Submit contact form | None |
| GET | /location | Location Map Service | Get location data | None |
| POST | /inquiries | Customer Support System | Submit inquiry | Auth token |
| GET | /map | Google Maps API | Get map data | API key |
| POST | /map | Google Maps API | Update map data | API key |

## 6. Security Architecture
- 6.1 Authentication & Authorization strategy: The Contacts tab will use OAuth 2.0 for authentication and authorization.
- 6.2 Data protection: The data will be encrypted using HTTPS, and sensitive data will be stored securely.
- 6.3 Network security: The Contacts tab will use a Web Application Firewall (WAF) to protect against common web attacks.
- 6.4 Threat Modeling: The Contacts tab will be designed with threat modeling in mind, identifying potential threats and vulnerabilities, and implementing countermeasures to mitigate them.

## 7. Technology Stack
- 7.1 Technology Decisions Table:
| Layer | Technology | Version | Justification |
| --- | --- | --- | --- |
| Frontend | React | 17.0.2 | Popular and well-maintained framework |
| Backend | Node.js | 14.17.0 | Fast and scalable runtime environment |
| Middleware | Express.js | 4.17.1 | Popular and well-maintained framework |
| Database | MySQL | 8.0.25 | Reliable and scalable relational database |
| Cache | Redis | 6.2.3 | Fast and scalable in-memory data store |
| Message Broker | RabbitMQ | 3.9.13 | Reliable and scalable message broker |
| API Gateway | NGINX | 1.21.3 | Popular and well-maintained API gateway |
| Web Application Firewall | AWS WAF | 2.0.0 | Popular and well-maintained WAF |
- 7.2 Technology Architecture Diagram:
```mermaid
graph LR
    A[Frontend] --> B[Backend]
    B --> C[Database]
    C --> D[Cache]
    D --> E[Message Broker]
    E --> F[API Gateway]
    F --> G[Web Application Firewall]
    G --> H[Load Balancer]
    H --> I[Web Server]
```

## 8. Deployment Architecture
- 8.1 Deployment Diagram:
```mermaid
graph LR
    A[Load Balancer] --> B[Web Server]
    B --> C[Application Server]
    C --> D[Database Server]
    D --> E[Cache Server]
    E --> F[Message Broker]
    F --> G[API Gateway]
    G --> H[Web Application Firewall]
    H --> I[Cloud Provider]
```
- 8.2 Environment Strategy: The Contacts tab will be deployed in a production environment, with separate environments for development, staging, and testing.
- 8.3 Scalability & High Availability approach: The Contacts tab will use auto-scaling, load balancing, and replication to ensure high availability and scalability.
- 8.4 CI/CD Pipeline overview: The Contacts tab will use a CI/CD pipeline to automate testing, building, and deployment.

## 9. Non-Functional Requirements Mapping
- 9.1 Performance targets: The Contacts tab should respond within 2 seconds, and handle 100 concurrent requests.
- 9.2 Availability & Disaster Recovery: The Contacts tab should have an uptime of 99.9%, and be recoverable within 1 hour in case of a disaster.
- 9.3 Observability: The Contacts tab should have logging, metrics, and tracing to monitor performance and issues.
- 9.4 Accessibility: The Contacts tab should follow Web Content Accessibility Guidelines (WCAG 2.1) to ensure accessibility for all users.

## 10. Architecture Decision Records (ADRs)
- 10.1 ADR 1: Use of Microservices Architecture
    - Context: The Contacts tab requires flexibility, scalability, and maintainability.
    - Alternatives Considered: Monolithic architecture, serverless architecture.
    - Decision: Use microservices architecture.
    - Consequences & Trade-offs: Increased complexity, but improved scalability and maintainability.
- 10.2 ADR 2: Use of OAuth 2.0 for Authentication
    - Context: The Contacts tab requires secure authentication and authorization.
    - Alternatives Considered: Basic authentication, JWT authentication.
    - Decision: Use OAuth 2.0 for authentication.
    - Consequences & Trade-offs: Improved security, but increased complexity.
- 10.3 ADR 3: Use of Redis for Caching
    - Context: The Contacts tab requires fast and scalable caching.
    - Alternatives Considered: Memcached, Apache Ignite.
    - Decision: Use Redis for caching.
    - Consequences & Trade-offs: Improved performance, but increased complexity.
- 10.4 ADR 4: Use of RabbitMQ for Message Brokering
    - Context: The Contacts tab requires reliable and scalable message brokering.
    - Alternatives Considered: Apache Kafka, Amazon SQS.
    - Decision: Use RabbitMQ for message brokering.
    - Consequences & Trade-offs: Improved reliability, but increased complexity.
- 10.5 ADR 5: Use of Web Content Accessibility Guidelines (WCAG 2.1)
    - Context: The Contacts tab requires accessibility for all users.
    - Alternatives Considered: None.
    - Decision: Use Web Content Accessibility Guidelines (WCAG 2.1).
    - Consequences & Trade-offs: Improved accessibility, but increased development time.