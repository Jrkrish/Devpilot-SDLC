# High-Level Design Document

## 1. Executive Summary

### 1.1 Purpose & Scope
The purpose of this document is to outline the high-level design for the Contacts tab of the JK Manufacturing website. The scope includes the design of the contact form, email, phone numbers, office address, location map integration, and customer inquiry submission functionality.

### 1.2 Business Drivers & Objectives
The main business drivers for this project are:

* To provide a dedicated Contacts tab for customers to easily find and contact JK Manufacturing
* To increase customer engagement and satisfaction
* To improve customer support and response times

### 1.3 Key Stakeholders
The key stakeholders for this project are:

* Customers
* Support team members
* Site administrators

### 1.4 Architecture Principles
The following architecture principles will guide the design and development of the Contacts tab:

* Separation of concerns
* Modular architecture
* Scalability
* Security
* Usability

## 2. System Context

### 2.1 System Context Diagram
```mermaid
graph LR
    A[Customer] --> B[Contacts Tab]
    B --> C[Contact Form]
    C --> D[Email]
    D --> E[Support Team]
    A --> F[Location Map]
    F --> G[Office Location]
```

### 2.2 Explanation of system boundaries, external integrations, and user channels
The Contacts tab will be integrated with the following external systems:

* Email service (e.g. Gmail, Outlook)
* Location map service (e.g. Google Maps)

The system will have the following user channels:

* Web (desktop and mobile)
* Mobile app (optional)

## 3. Application Architecture

### 3.1 Architecture Overview Diagram
```mermaid
graph LR
    A[Frontend] --> B[Contact Form]
    B --> C[Backend]
    C --> D[Database]
    D --> E[Email Service]
    E --> F[Support Team]
    A --> G[Location Map Service]
    G --> H[Office Location]
```

### 3.2 Architecture Style Justification
The microservices architecture style is chosen for this project because it allows for:

* Separation of concerns
* Modular architecture
* Scalability
* Security
* Usability

### 3.3 Service Catalog

#### Service 1: Contact Form Service

* Responsibility: Handle contact form submissions and validation.
* Detailed Functionality:
	+ Validate user input for required fields (name, email, phone number, message).
	+ Check for valid email address format and phone number format.
	+ Display error messages or alerts when invalid input is detected.
	+ Prevent submission when errors are detected, and allow users to correct their input before resubmitting.
* Components:
	+ Frontend: Contact form HTML/CSS/JS.
	+ Backend: Node.js/Express.js.
	+ Middleware: Form validation middleware.
	+ Database: MongoDB.
* Key Design Patterns used:
	+ CQRS (Command Query Responsibility Segregation).
	+ Repository pattern.

#### Service 2: Email Service

* Responsibility: Send email notifications to the support team for new customer inquiries.
* Detailed Functionality:
	+ Send email notifications to the support team for new customer inquiries.
	+ Handle email delivery failures and retries.
* Components:
	+ Frontend: Email service API.
	+ Backend: Node.js/Express.js.
	+ Middleware: Email delivery middleware.
	+ Database: MongoDB.
* Key Design Patterns used:
	+ CQRS (Command Query Responsibility Segregation).
	+ Repository pattern.

#### Service 3: Location Map Service

* Responsibility: Display location map on the Contacts tab.
* Detailed Functionality:
	+ Display location map on the Contacts tab.
	+ Handle map interactions (zoom, pan, get directions).
* Components:
	+ Frontend: Location map HTML/CSS/JS.
	+ Backend: Node.js/Express.js.
	+ Middleware: Map interaction middleware.
	+ Database: MongoDB.
* Key Design Patterns used:
	+ CQRS (Command Query Responsibility Segregation).
	+ Repository pattern.

## 4. Data Architecture

### 4.1 Logical Data Model Diagram
```mermaid
erDiagram
    CUSTOMER ||--o{{ CONTACT_FORM : submits
    CONTACT_FORM ||--|| INQUIRY : contains
    INQUIRY ||--|| LOCATION : contains
    LOCATION ||--|| MAP : displays
    MAP ||--|| OFFICE_LOCATION : shows
```

### 4.2 Data Ownership per service
* Contact Form Service owns the contact form data (customer name, email, phone number, message).
* Email Service owns the email notification data (customer inquiry, support team email).
* Location Map Service owns the location map data (office location, map interactions).

### 4.3 Data Flow Diagram
```mermaid
graph LR
    A[Contact Form] --> B[Contact Form Service]
    B --> C[Database]
    C --> D[Email Service]
    D --> E[Support Team]
    A --> F[Location Map Service]
    F --> G[Database]
```

### 4.4 Data Storage Strategy
The system will use the following data storage strategy:

* MongoDB for storing contact form submissions and location map interactions.
* Email service for sending email notifications to the support team.

## 5. Integration Architecture

### 5.1 Integration Requirements
The system will integrate with the following external systems:

* Email service (e.g. Gmail, Outlook)
* Location map service (e.g. Google Maps)

### 5.2 Interaction Diagram
```mermaid
sequenceDiagram
    participant A as Contact Form
    participant B as Contact Form Service
    participant C as Email Service
    participant D as Support Team
    A->>B: Submit contact form
    B->>C: Send email notification
    C->>D: Email notification
```

### 5.3 Communication Patterns
The system will use the following communication patterns:

* RESTful API for contact form submissions and email notifications.
* Webhooks for location map interactions.

### 5.4 API Specification Table
| Method | Path | Service | Description | Auth |
| --- | --- | --- | --- | --- |
| POST | /contact-form | Contact Form Service | Submit contact form | JWT |
| POST | /email-notification | Email Service | Send email notification | JWT |
| GET | /location-map | Location Map Service | Display location map | None |

## 6. Security Architecture

### 6.1 Authentication & Authorization strategy
The system will use the following authentication and authorization strategy:

* JWT (JSON Web Tokens) for authentication.
* Role-based access control (RBAC) for authorization.

### 6.2 Data protection
The system will use the following data protection measures:

* Encryption at rest (e.g. MongoDB encryption).
* Encryption in transit (e.g. TLS).

### 6.3 Network security
The system will use the following network security measures:

* Firewall rules for incoming and outgoing traffic.
* WAF (Web Application Firewall) for protecting against common web attacks.

## 7. Technology Stack

### 7.1 Technology Decisions Table
| Layer | Technology | Version | Justification |
| --- | --- | --- | --- |
| Frontend | React | 17.0.2 | Popular JavaScript library for building user interfaces. |
| Backend | Node.js | 14.17.0 | Popular JavaScript runtime for building server-side applications. |
| Database | MongoDB | 5.0.3 | Popular NoSQL database for storing contact form submissions and location map interactions. |
| Middleware | Express.js | 4.17.1 | Popular Node.js framework for building web applications. |
| Email Service | Nodemailer | 6.4.4 | Popular Node.js library for sending email notifications. |
| Location Map Service | Google Maps JavaScript API | 3.45.1 | Popular API for displaying location maps. |

## 8. Deployment Architecture

### 8.1 Deployment Diagram
```mermaid
graph LR
    A[Frontend] --> B[Backend]
    B --> C[Database]
    C --> D[Email Service]
    D --> E[Support Team]
    A --> F[Location Map Service]
    F --> G[Database]
```

### 8.2 Environment Strategy
The system will use the following environment strategy:

* Development environment: Local development machine.
* Staging environment: Cloud-based staging environment (e.g. AWS).
* Production environment: Cloud-based production environment (e.g. AWS).

### 8.3 Scalability & High Availability approach
The system will use the following scalability and high availability approach:

* Horizontal scaling: Add more instances to handle increased traffic.
* Vertical scaling: Increase resources (e.g. CPU, memory) for existing instances.

### 8.4 CI/CD Pipeline overview
The system will use the following CI/CD pipeline:

* Continuous integration: Use Jenkins or GitLab CI/CD for automating builds and tests.
* Continuous deployment: Use Jenkins or GitLab CI/CD for automating deployments to staging and production environments.

## 9. Non-Functional Requirements Mapping

### 9.1 Performance targets
The system will meet the following performance targets:

* Response time: 2 seconds or less.
* Throughput: 100 concurrent user sessions or more.

### 9.2 Availability & Disaster Recovery
The system will meet the following availability and disaster recovery targets:

* Uptime: 99.9% or higher.
* Downtime: 1 hour or less in any 24-hour period.

### 9.3 Observability
The system will use the following observability measures:

* Logging: Use a logging framework (e.g. Log4j) for logging application logs.
