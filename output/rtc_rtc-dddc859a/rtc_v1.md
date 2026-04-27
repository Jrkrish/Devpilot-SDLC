# Regression Test Cases Document

## 1. Test Objective & Scope
The purpose of regression testing is to ensure that the Contacts tab and contact form functionality work as expected after changes or updates to the system. The scope of this regression testing includes the Contacts tab, contact form, email, phone numbers, office address, location map integration, and customer inquiry submission functionality.

## 2. Test Cases

### UI/Functional Test Cases

- **Test Case ID**: TC_UI_01
- **Title**: Verify Contact Form Submission
- **Description**: Test that the contact form can be submitted successfully.
- **Preconditions**: User is on the Contacts tab.
- **Test Steps**:
    1. Fill in the contact form with valid data.
    2. Click the "Submit" button.
    3. Verify that a confirmation message is displayed.
- **Test Data**: Name: John Doe, Email: johndoe@example.com, Phone Number: 123-456-7890, Message: Test message.
- **Expected Result**: The form submission sends an email to the company's support team, and the customer receives a confirmation message.
- **Remarks**: Verify that the email is received by the support team and that the confirmation message is displayed correctly.

- **Test Case ID**: TC_UI_02
- **Title**: Verify Contact Form Validation
- **Description**: Test that the contact form validates user input correctly.
- **Preconditions**: User is on the Contacts tab.
- **Test Steps**:
    1. Fill in the contact form with invalid data (e.g., missing required fields).
    2. Click the "Submit" button.
    3. Verify that error messages are displayed for invalid fields.
- **Test Data**: Name: , Email: , Phone Number: , Message: .
- **Expected Result**: Error messages are displayed for invalid fields, and the form cannot be submitted.
- **Remarks**: Verify that error messages are displayed correctly and that the form cannot be submitted with invalid data.

- **Test Case ID**: TC_UI_03
- **Title**: Verify Location Map Integration
- **Description**: Test that the location map is displayed correctly on the Contacts tab.
- **Preconditions**: User is on the Contacts tab.
- **Test Steps**:
    1. Verify that the location map is displayed on the Contacts tab.
    2. Verify that the map is interactive (e.g., can zoom in and out).
- **Test Data**: None.
- **Expected Result**: The location map is displayed correctly and is interactive.
- **Remarks**: Verify that the map is displayed correctly and that it is interactive.

### API Test Cases

- **Test Case ID**: TC_API_01
- **Title**: Verify Contact Form Submission API
- **Description**: Test that the contact form submission API works correctly.
- **Preconditions**: User is on the Contacts tab.
- **Test Steps**:
    1. Fill in the contact form with valid data.
    2. Use a tool like Postman to simulate the form submission API request.
    3. Verify that the API request is successful and that an email is sent to the support team.
- **Test Data**: Name: John Doe, Email: johndoe@example.com, Phone Number: 123-456-7890, Message: Test message.
- **Expected Result**: The API request is successful, and an email is sent to the support team.
- **Remarks**: Verify that the API request is successful and that the email is sent correctly.

- **Test Case ID**: TC_API_02
- **Title**: Verify Contact Form Validation API
- **Description**: Test that the contact form validation API works correctly.
- **Preconditions**: User is on the Contacts tab.
- **Test Steps**:
    1. Fill in the contact form with invalid data (e.g., missing required fields).
    2. Use a tool like Postman to simulate the form validation API request.
    3. Verify that error messages are returned for invalid fields.
- **Test Data**: Name: , Email: , Phone Number: , Message: .
- **Expected Result**: Error messages are returned for invalid fields.
- **Remarks**: Verify that error messages are returned correctly and that the API request fails with invalid data.

### Integration Test Cases

- **Test Case ID**: TC_INT_01
- **Title**: Verify Contact Form Submission Integration
- **Description**: Test that the contact form submission integrates correctly with the email system.
- **Preconditions**: User is on the Contacts tab.
- **Test Steps**:
    1. Fill in the contact form with valid data.
    2. Click the "Submit" button.
    3. Verify that an email is sent to the support team.
- **Test Data**: Name: John Doe, Email: johndoe@example.com, Phone Number: 123-456-7890, Message: Test message.
- **Expected Result**: An email is sent to the support team.
- **Remarks**: Verify that the email is sent correctly and that the support team receives it.

- **Test Case ID**: TC_INT_02
- **Title**: Verify Location Map Integration
- **Description**: Test that the location map integrates correctly with the Contacts tab.
- **Preconditions**: User is on the Contacts tab.
- **Test Steps**:
    1. Verify that the location map is displayed on the Contacts tab.
    2. Verify that the map is interactive (e.g., can zoom in and out).
- **Test Data**: None.
- **Expected Result**: The location map is displayed correctly and is interactive.
- **Remarks**: Verify that the map is displayed correctly and that it is interactive.

### Edge/Boundary Test Cases

- **Test Case ID**: TC_EDGE_01
- **Title**: Verify Contact Form Submission with Boundary Values
- **Description**: Test that the contact form submission works correctly with boundary values (e.g., maximum length of fields).
- **Preconditions**: User is on the Contacts tab.
- **Test Steps**:
    1. Fill in the contact form with boundary values (e.g., maximum length of fields).
    2. Click the "Submit" button.
    3. Verify that the form submission is successful.
- **Test Data**: Name: John Doe, Email: johndoe@example.com, Phone Number: 123-456-7890, Message: Test message with maximum length.
- **Expected Result**: The form submission is successful.
- **Remarks**: Verify that the form submission is successful and that the data is stored correctly.

- **Test Case ID**: TC_EDGE_02
- **Title**: Verify Contact Form Validation with Boundary Values
- **Description**: Test that the contact form validation works correctly with boundary values (e.g., minimum length of fields).
- **Preconditions**: User is on the Contacts tab.
- **Test Steps**:
    1. Fill in the contact form with boundary values (e.g., minimum length of fields).
    2. Click the "Submit" button.
    3. Verify that error messages are displayed for invalid fields.
- **Test Data**: Name: , Email: , Phone Number: , Message: .
- **Expected Result**: Error messages are displayed for invalid fields.
- **Remarks**: Verify that error messages are displayed correctly and that the form cannot be submitted with invalid data.

### Negative Test Cases

- **Test Case ID**: TC_NEG_01
- **Title**: Verify Contact Form Submission with Invalid Data
- **Description**: Test that the contact form submission fails correctly with invalid data (e.g., missing required fields).
- **Preconditions**: User is on the Contacts tab.
- **Test Steps**:
    1. Fill in the contact form with invalid data (e.g., missing required fields).
    2. Click the "Submit" button.
    3. Verify that error messages are displayed for invalid fields.
- **Test Data**: Name: , Email: , Phone Number: , Message: .
- **Expected Result**: Error messages are displayed for invalid fields, and the form cannot be submitted.
- **Remarks**: Verify that error messages are displayed correctly and that the form cannot be submitted with invalid data.

- **Test Case ID**: TC_NEG_02
- **Title**: Verify Contact Form Validation with Invalid Data
- **Description**: Test that the contact form validation fails correctly with invalid data (e.g., invalid email format).
- **Preconditions**: User is on the Contacts tab.
- **Test Steps**:
    1. Fill in the contact form with invalid data (e.g., invalid email format).
    2. Click the "Submit" button.
    3. Verify that error messages are displayed for invalid fields.
- **Test Data**: Name: John Doe, Email: invalid-email, Phone Number: 123-456-7890, Message: Test message.
- **Expected Result**: Error messages are displayed for invalid fields.
- **Remarks**: Verify that error messages are displayed correctly and that the form cannot be submitted with invalid data.

## 3. Requirements Traceability Matrix

| Requirement ID | Requirement Description | Test Case IDs | Priority |
| --- | --- | --- | --- |
| US-002 | Contact Form Submission | TC_UI_01, TC_API_01, TC_INT_01 | High |
| US-004 | Customer Inquiry Management | TC_UI_01, TC_API_01, TC_INT_01 | High |
| US-005 | Security and Validation | TC_UI_02, TC_API_02 | High |
| US-003 | Location Map Integration | TC_UI_03, TC_INT_02 | Medium |
| US-001 | Contacts Tab Creation | TC_UI_01, TC_UI_02, TC_UI_03 | Medium |

## 4. Test Summary
- Total number of test cases: 12
- Breakdown by category:
    * UI/Functional: 3
    * API: 2
    * Integration: 2
    * Edge/Boundary: 2
    * Negative: 2
- Coverage notes: The test cases cover all the requirements and user stories, including contact form submission, customer inquiry management, security and validation, location map integration, and contacts tab creation. The test cases also cover boundary values, error handling, and invalid data scenarios.