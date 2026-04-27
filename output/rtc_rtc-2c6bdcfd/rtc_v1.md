# Regression Test Cases Document

## 1. Test Objective & Scope
- Purpose of regression testing: To ensure that the Contacts tab, contact form, and customer inquiry management system are functioning as expected after changes or updates to the system.
- In-Scope features: Contacts tab, contact form, location map integration, customer inquiry submission functionality, and customer inquiry management.
- Out-of-Scope features: Other features of the website that are not related to the Contacts tab or customer inquiry management.
- Test environment prerequisites: A fully functional website with the Contacts tab, contact form, and customer inquiry management system in place.

## 2. Test Cases

### UI / Functional Test Cases

- **Test Case ID**: TC_UI_01
- **Title**: Verify Contacts Tab Accessibility
- **Description**: To verify that the Contacts tab is accessible from the main navigation menu.
- **Preconditions**: The website is fully functional and the Contacts tab is enabled.
- **Test Steps**:
    1. Navigate to the website's main page.
    2. Click on the main navigation menu.
    3. Verify that the Contacts tab is visible and accessible.
- **Test Data**: None
- **Expected Result**: The Contacts tab is visible and accessible from the main navigation menu.
- **Remarks**: None

- **Test Case ID**: TC_UI_02
- **Title**: Verify Contact Form Fields
- **Description**: To verify that the contact form includes fields for name, email, phone number, and message.
- **Preconditions**: The Contacts tab is accessible and the contact form is enabled.
- **Test Steps**:
    1. Navigate to the Contacts tab.
    2. Verify that the contact form includes fields for name, email, phone number, and message.
- **Test Data**: None
- **Expected Result**: The contact form includes fields for name, email, phone number, and message.
- **Remarks**: None

- **Test Case ID**: TC_UI_03
- **Title**: Verify Location Map Integration
- **Description**: To verify that the location map is displayed on the Contacts tab and is interactive.
- **Preconditions**: The Contacts tab is accessible and the location map is enabled.
- **Test Steps**:
    1. Navigate to the Contacts tab.
    2. Verify that the location map is displayed and is interactive.
- **Test Data**: None
- **Expected Result**: The location map is displayed and is interactive.
- **Remarks**: None

- **Test Case ID**: TC_UI_04
- **Title**: Verify Contact Form Submission
- **Description**: To verify that the contact form submission sends an email to the company's support team and displays a confirmation message.
- **Preconditions**: The contact form is enabled and the support team's email address is configured.
- **Test Steps**:
    1. Navigate to the Contacts tab.
    2. Fill out the contact form with valid data.
    3. Submit the contact form.
    4. Verify that an email is sent to the support team's email address.
    5. Verify that a confirmation message is displayed.
- **Test Data**: Valid contact form data (name, email, phone number, message)
- **Expected Result**: An email is sent to the support team's email address and a confirmation message is displayed.
- **Remarks**: None

- **Test Case ID**: TC_UI_05
- **Title**: Verify Customer Inquiry Management
- **Description**: To verify that the support team can receive and manage customer inquiries submitted through the contact form.
- **Preconditions**: The contact form is enabled and the support team's email address is configured.
- **Test Steps**:
    1. Navigate to the Contacts tab.
    2. Fill out the contact form with valid data.
    3. Submit the contact form.
    4. Verify that the support team receives an email notification.
    5. Verify that the customer inquiry is stored in the database.
- **Test Data**: Valid contact form data (name, email, phone number, message)
- **Expected Result**: The support team receives an email notification and the customer inquiry is stored in the database.
- **Remarks**: None

### API Test Cases

- **Test Case ID**: TC_API_01
- **Title**: Verify Contact Form API Endpoint
- **Description**: To verify that the contact form API endpoint is functioning correctly.
- **Preconditions**: The contact form API endpoint is enabled and configured.
- **Test Steps**:
    1. Send a POST request to the contact form API endpoint with valid data.
    2. Verify that the API endpoint returns a successful response.
- **Test Data**: Valid contact form data (name, email, phone number, message)
- **Expected Result**: The API endpoint returns a successful response.
- **Remarks**: None

- **Test Case ID**: TC_API_02
- **Title**: Verify Customer Inquiry API Endpoint
- **Description**: To verify that the customer inquiry API endpoint is functioning correctly.
- **Preconditions**: The customer inquiry API endpoint is enabled and configured.
- **Test Steps**:
    1. Send a GET request to the customer inquiry API endpoint.
    2. Verify that the API endpoint returns a list of customer inquiries.
- **Test Data**: None
- **Expected Result**: The API endpoint returns a list of customer inquiries.
- **Remarks**: None

### Integration Test Cases

- **Test Case ID**: TC_INT_01
- **Title**: Verify Contact Form and Customer Inquiry Integration
- **Description**: To verify that the contact form and customer inquiry management system are integrated correctly.
- **Preconditions**: The contact form and customer inquiry management system are enabled and configured.
- **Test Steps**:
    1. Navigate to the Contacts tab.
    2. Fill out the contact form with valid data.
    3. Submit the contact form.
    4. Verify that the customer inquiry is stored in the database.
    5. Verify that the support team receives an email notification.
- **Test Data**: Valid contact form data (name, email, phone number, message)
- **Expected Result**: The customer inquiry is stored in the database and the support team receives an email notification.
- **Remarks**: None

- **Test Case ID**: TC_INT_02
- **Title**: Verify Location Map and Contact Form Integration
- **Description**: To verify that the location map and contact form are integrated correctly.
- **Preconditions**: The location map and contact form are enabled and configured.
- **Test Steps**:
    1. Navigate to the Contacts tab.
    2. Verify that the location map is displayed and is interactive.
    3. Fill out the contact form with valid data.
    4. Submit the contact form.
    5. Verify that the customer inquiry is stored in the database.
- **Test Data**: Valid contact form data (name, email, phone number, message)
- **Expected Result**: The customer inquiry is stored in the database.
- **Remarks**: None

### Edge / Boundary Test Cases

- **Test Case ID**: TC_EDGE_01
- **Title**: Verify Contact Form Validation
- **Description**: To verify that the contact form validation is functioning correctly.
- **Preconditions**: The contact form is enabled and configured.
- **Test Steps**:
    1. Navigate to the Contacts tab.
    2. Fill out the contact form with invalid data (e.g. missing required fields).
    3. Submit the contact form.
    4. Verify that an error message is displayed.
- **Test Data**: Invalid contact form data (e.g. missing required fields)
- **Expected Result**: An error message is displayed.
- **Remarks**: None

- **Test Case ID**: TC_EDGE_02
- **Title**: Verify Customer Inquiry Validation
- **Description**: To verify that the customer inquiry validation is functioning correctly.
- **Preconditions**: The customer inquiry management system is enabled and configured.
- **Test Steps**:
    1. Navigate to the Contacts tab.
    2. Fill out the contact form with invalid data (e.g. missing required fields).
    3. Submit the contact form.
    4. Verify that an error message is displayed.
- **Test Data**: Invalid contact form data (e.g. missing required fields)
- **Expected Result**: An error message is displayed.
- **Remarks**: None

### Negative Test Cases

- **Test Case ID**: TC_NEG_01
- **Title**: Verify Contact Form Error Handling
- **Description**: To verify that the contact form error handling is functioning correctly.
- **Preconditions**: The contact form is enabled and configured.
- **Test Steps**:
    1. Navigate to the Contacts tab.
    2. Fill out the contact form with invalid data (e.g. missing required fields).
    3. Submit the contact form.
    4. Verify that an error message is displayed.
- **Test Data**: Invalid contact form data (e.g. missing required fields)
- **Expected Result**: An error message is displayed.
- **Remarks**: None

- **Test Case ID**: TC_NEG_02
- **Title**: Verify Customer Inquiry Error Handling
- **Description**: To verify that the customer inquiry error handling is functioning correctly.
- **Preconditions**: The customer inquiry management system is enabled and configured.
- **Test Steps**:
    1. Navigate to the Contacts tab.
    2. Fill out the contact form with invalid data (e.g. missing required fields).
    3. Submit the contact form.
    4. Verify that an error message is displayed.
- **Test Data**: Invalid contact form data (e.g. missing required fields)
- **Expected Result**: An error message is displayed.
- **Remarks**: None

## 3. Requirements Traceability Matrix

| Requirement ID | Requirement Description | Test Case IDs | Priority |
| --- | --- | --- | --- |
| US-002 | Contact Form Submission | TC_UI_04, TC_API_01, TC_INT_01 | High |
| US-004 | Customer Inquiry Management | TC_UI_05, TC_API_02, TC_INT_01 | High |
| US-005 | Security and Validation | TC_EDGE_01, TC_EDGE_02, TC_NEG_01, TC_NEG_02 | High |
| US-003 | Location Map Integration | TC_UI_03, TC_INT_02 | Medium |

## 4. Test Summary
- Total number of test cases: 15
- Breakdown by category:
  - UI / Functional: 5
  - API: 2
  - Integration: 2
  - Edge / Boundary: 2
  - Negative: 2
- Coverage notes: The test cases cover all the requirements specified in the SRS document. However, it is recommended to add more test cases to cover additional scenarios and edge cases.