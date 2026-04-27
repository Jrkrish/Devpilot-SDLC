# Regression Test Cases Document

## 1. Test Objective & Scope
- Purpose of regression testing: To ensure that the Contacts tab and its features, including the contact form, email, phone numbers, office address, location map integration, and customer inquiry submission functionality, are working as expected after changes or updates to the system.
- In-Scope features: 
  - Contact form submission
  - Customer inquiry management
  - Security and validation
  - Location map integration
  - Contact information display
  - Mobile responsiveness
- Out-of-Scope features: None
- Test environment prerequisites: 
  - The system should be deployed to a test environment.
  - The test environment should have a stable internet connection.
  - The test environment should have a compatible browser or device.

## 2. Test Cases

### UI / Functional Test Cases

- **Test Case ID**: TC_UI_01
- **Title**: Verify Contact Form Submission
- **Description**: To verify that the contact form can be submitted successfully.
- **Preconditions**: The contact form should be accessible.
- **Test Steps**:
    1. Navigate to the Contacts tab.
    2. Fill out the contact form with valid input.
    3. Submit the form.
- **Test Data**: Valid input values (e.g., name, email, phone number, message).
- **Expected Result**: The form submission sends an email to the company's support team, and the customer receives a confirmation message.
- **Remarks**: None

- **Test Case ID**: TC_UI_02
- **Title**: Verify Customer Inquiry Management
- **Description**: To verify that customer inquiries are stored in a database and can be managed by the support team.
- **Preconditions**: The support team should have access to the database.
- **Test Steps**:
    1. Submit a customer inquiry through the contact form.
    2. Log in to the database as a support team member.
    3. Verify that the inquiry is stored in the database.
- **Test Data**: Valid input values (e.g., name, email, phone number, message).
- **Expected Result**: The customer inquiry is stored in the database, and the support team can respond to it.
- **Remarks**: None

- **Test Case ID**: TC_UI_03
- **Title**: Verify Location Map Integration
- **Description**: To verify that the location map is displayed correctly on the Contacts tab.
- **Preconditions**: The Contacts tab should be accessible.
- **Test Steps**:
    1. Navigate to the Contacts tab.
    2. Verify that the location map is displayed.
- **Test Data**: None
- **Expected Result**: The location map is displayed correctly on the Contacts tab.
- **Remarks**: None

- **Test Case ID**: TC_UI_04
- **Title**: Verify Contact Information Display
- **Description**: To verify that the contact information (email, phone numbers, office address) is displayed correctly on the Contacts tab.
- **Preconditions**: The Contacts tab should be accessible.
- **Test Steps**:
    1. Navigate to the Contacts tab.
    2. Verify that the contact information is displayed.
- **Test Data**: None
- **Expected Result**: The contact information is displayed correctly on the Contacts tab.
- **Remarks**: None

- **Test Case ID**: TC_UI_05
- **Title**: Verify Mobile Responsiveness
- **Description**: To verify that the Contacts tab is optimized for mobile devices.
- **Preconditions**: A mobile device with a compatible browser should be available.
- **Test Steps**:
    1. Access the Contacts tab on a mobile device.
    2. Verify that the layout is responsive and works well on the mobile device.
- **Test Data**: None
- **Expected Result**: The Contacts tab is optimized for mobile devices.
- **Remarks**: None

### API Test Cases

- **Test Case ID**: TC_API_01
- **Title**: Verify Contact Form Submission API
- **Description**: To verify that the contact form submission API is working correctly.
- **Preconditions**: The API should be accessible.
- **Test Steps**:
    1. Send a POST request to the contact form submission API with valid input.
    2. Verify that the API responds with a success message.
- **Test Data**: Valid input values (e.g., name, email, phone number, message).
- **Expected Result**: The API responds with a success message, and the customer inquiry is stored in the database.
- **Remarks**: None

- **Test Case ID**: TC_API_02
- **Title**: Verify Customer Inquiry Management API
- **Description**: To verify that the customer inquiry management API is working correctly.
- **Preconditions**: The API should be accessible.
- **Test Steps**:
    1. Send a GET request to the customer inquiry management API.
    2. Verify that the API responds with a list of customer inquiries.
- **Test Data**: None
- **Expected Result**: The API responds with a list of customer inquiries.
- **Remarks**: None

### Integration Test Cases

- **Test Case ID**: TC_INT_01
- **Title**: Verify Contact Form Submission Integration
- **Description**: To verify that the contact form submission is integrated correctly with the email system.
- **Preconditions**: The email system should be accessible.
- **Test Steps**:
    1. Submit a customer inquiry through the contact form.
    2. Verify that an email is sent to the company's support team.
- **Test Data**: Valid input values (e.g., name, email, phone number, message).
- **Expected Result**: An email is sent to the company's support team.
- **Remarks**: None

- **Test Case ID**: TC_INT_02
- **Title**: Verify Customer Inquiry Management Integration
- **Description**: To verify that the customer inquiry management is integrated correctly with the database.
- **Preconditions**: The database should be accessible.
- **Test Steps**:
    1. Submit a customer inquiry through the contact form.
    2. Verify that the inquiry is stored in the database.
- **Test Data**: Valid input values (e.g., name, email, phone number, message).
- **Expected Result**: The customer inquiry is stored in the database.
- **Remarks**: None

### Edge / Boundary Test Cases

- **Test Case ID**: TC_EDGE_01
- **Title**: Verify Contact Form Validation
- **Description**: To verify that the contact form validates user input correctly.
- **Preconditions**: The contact form should be accessible.
- **Test Steps**:
    1. Fill out the contact form with invalid input (e.g., invalid email format).
    2. Verify that the form displays an error message.
- **Test Data**: Invalid input values (e.g., invalid email format).
- **Expected Result**: The form displays an error message.
- **Remarks**: None

- **Test Case ID**: TC_EDGE_02
- **Title**: Verify Location Map Bounds
- **Description**: To verify that the location map is displayed within the bounds of the Contacts tab.
- **Preconditions**: The Contacts tab should be accessible.
- **Test Steps**:
    1. Navigate to the Contacts tab.
    2. Verify that the location map is displayed within the bounds of the tab.
- **Test Data**: None
- **Expected Result**: The location map is displayed within the bounds of the tab.
- **Remarks**: None

### Negative Test Cases

- **Test Case ID**: TC_NEG_01
- **Title**: Verify Contact Form Submission Failure
- **Description**: To verify that the contact form submission fails when invalid input is provided.
- **Preconditions**: The contact form should be accessible.
- **Test Steps**:
    1. Fill out the contact form with invalid input (e.g., invalid email format).
    2. Verify that the form submission fails.
- **Test Data**: Invalid input values (e.g., invalid email format).
- **Expected Result**: The form submission fails, and an error message is displayed.
- **Remarks**: None

- **Test Case ID**: TC_NEG_02
- **Title**: Verify Customer Inquiry Management Failure
- **Description**: To verify that the customer inquiry management fails when the database is inaccessible.
- **Preconditions**: The database should be inaccessible.
- **Test Steps**:
    1. Attempt to access the customer inquiry management feature.
    2. Verify that an error message is displayed.
- **Test Data**: None
- **Expected Result**: An error message is displayed.
- **Remarks**: None

## 3. Requirements Traceability Matrix

| Requirement ID | Requirement Description | Test Case IDs | Priority |
|---|---|---|---|
| US-002 | Contact Form Submission | TC_UI_01, TC_API_01, TC_INT_01 | High |
| US-004 | Customer Inquiry Management | TC_UI_02, TC_API_02, TC_INT_02 | High |
| US-005 | Security and Validation | TC_UI_01, TC_API_01, TC_INT_01 | High |
| US-003 | Location Map Integration | TC_UI_03, TC_EDGE_02 | Medium |
| US-001 | Contacts Tab Implementation | TC_UI_04, TC_UI_05 | Medium |
| US-002 | Contact Information Display | TC_UI_04 | Low |
| US-005 | Mobile Responsiveness | TC_UI_05 | Low |

## 4. Test Summary
- Total number of test cases: 15
- Breakdown by category:
  - UI / Functional: 5
  - API: 2
  - Integration: 2
  - Edge / Boundary: 2
  - Negative: 2
- Coverage notes: The test cases cover all the requirements specified in the SRS document. However, additional test cases may be needed to cover all the possible scenarios and edge cases.