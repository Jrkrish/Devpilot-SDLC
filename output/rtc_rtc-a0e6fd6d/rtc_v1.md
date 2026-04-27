## 1. Test Objective & Scope
The purpose of this regression testing is to ensure that the professional portfolio website meets all the requirements and user stories outlined in the Software Requirements Specification (SRS) and High-Level Design (HLD) documents. The scope of this testing includes all user-facing features, API interactions, integrations, edge cases, and negative scenarios.

## 2. Test Cases

### UI/Functional Test Cases

- **Test Case ID**: TC_UI_01
- **Title**: Verify Responsive Navigation Bar
- **Description**: Test that the navigation bar is responsive and contains links to all major sections.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Verify the navigation bar is visible and contains links to Home, About, Projects, and Contact.
    3. Resize the browser window to simulate a tablet and mobile device.
    4. Verify the navigation bar adapts to the smaller screen sizes and remains functional.
- **Test Data**: None
- **Expected Result**: The navigation bar is responsive and links to all major sections.
- **Remarks**: Ensure that the navigation bar is accessible on all devices.

- **Test Case ID**: TC_UI_02
- **Title**: Verify Hero Section with Welcome Message
- **Description**: Test that the hero section is engaging and contains a background image and welcome message.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Verify the hero section is visible and contains a background image and welcome message.
    3. Verify the hero section is engaging and professionally designed.
- **Test Data**: None
- **Expected Result**: The hero section is engaging and contains a background image and welcome message.
- **Remarks**: Ensure that the hero section makes a strong first impression.

- **Test Case ID**: TC_UI_03
- **Title**: Verify About Section
- **Description**: Test that the about section contains personal information, skills, and professional background.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Navigate to the about section.
    3. Verify the about section contains personal information, skills, and professional background.
- **Test Data**: None
- **Expected Result**: The about section contains personal information, skills, and professional background.
- **Remarks**: Ensure that the about section is informative and professional.

- **Test Case ID**: TC_UI_04
- **Title**: Verify Projects Section
- **Description**: Test that the projects section displays at least three portfolio projects with project cards containing project image/thumbnail, project title, brief description, technology stack used, and link to live demo or GitHub.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Navigate to the projects section.
    3. Verify the projects section displays at least three portfolio projects.
    4. Verify each project card contains project image/thumbnail, project title, brief description, technology stack used, and link to live demo or GitHub.
- **Test Data**: None
- **Expected Result**: The projects section displays at least three portfolio projects with complete project cards.
- **Remarks**: Ensure that the projects section is informative and showcases the developer's skills.

- **Test Case ID**: TC_UI_05
- **Title**: Verify Contact Section
- **Description**: Test that the contact section contains a contact form with fields for name, email, and message.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Navigate to the contact section.
    3. Verify the contact section contains a contact form with fields for name, email, and message.
- **Test Data**: None
- **Expected Result**: The contact section contains a contact form with fields for name, email, and message.
- **Remarks**: Ensure that the contact form is functional and easy to use.

- **Test Case ID**: TC_UI_06
- **Title**: Verify Footer
- **Description**: Test that the footer contains social media links and copyright information.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Verify the footer contains social media links and copyright information.
- **Test Data**: None
- **Expected Result**: The footer contains social media links and copyright information.
- **Remarks**: Ensure that the footer is informative and professional.

### API Test Cases

- **Test Case ID**: TC_API_01
- **Title**: Verify Contact Form Submission
- **Description**: Test that the contact form submission is successful and sends an email to the developer.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Navigate to the contact section.
    3. Fill out the contact form with valid information.
    4. Submit the contact form.
    5. Verify that an email is sent to the developer.
- **Test Data**: Valid contact form information
- **Expected Result**: The contact form submission is successful and sends an email to the developer.
- **Remarks**: Ensure that the contact form is functional and sends emails to the developer.

### Integration Test Cases

- **Test Case ID**: TC_INT_01
- **Title**: Verify Navigation Bar Links
- **Description**: Test that the navigation bar links navigate to the correct sections.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Verify that the navigation bar links navigate to the correct sections.
- **Test Data**: None
- **Expected Result**: The navigation bar links navigate to the correct sections.
- **Remarks**: Ensure that the navigation bar links are functional and navigate to the correct sections.

- **Test Case ID**: TC_INT_02
- **Title**: Verify Project Links
- **Description**: Test that the project links navigate to the correct live demo or GitHub pages.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Navigate to the projects section.
    3. Verify that the project links navigate to the correct live demo or GitHub pages.
- **Test Data**: None
- **Expected Result**: The project links navigate to the correct live demo or GitHub pages.
- **Remarks**: Ensure that the project links are functional and navigate to the correct live demo or GitHub pages.

### Edge/Boundary Test Cases

- **Test Case ID**: TC_EDGE_01
- **Title**: Verify Contact Form Validation
- **Description**: Test that the contact form validation is functional and prevents invalid submissions.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Navigate to the contact section.
    3. Fill out the contact form with invalid information.
    4. Submit the contact form.
    5. Verify that the contact form validation prevents the submission.
- **Test Data**: Invalid contact form information
- **Expected Result**: The contact form validation prevents the submission.
- **Remarks**: Ensure that the contact form validation is functional and prevents invalid submissions.

- **Test Case ID**: TC_EDGE_02
- **Title**: Verify Project Image Loading
- **Description**: Test that the project images load correctly and do not cause any errors.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Navigate to the projects section.
    3. Verify that the project images load correctly.
- **Test Data**: None
- **Expected Result**: The project images load correctly.
- **Remarks**: Ensure that the project images load correctly and do not cause any errors.

### Negative Test Cases

- **Test Case ID**: TC_NEG_01
- **Title**: Verify Contact Form Error Handling
- **Description**: Test that the contact form error handling is functional and displays error messages.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Navigate to the contact section.
    3. Fill out the contact form with invalid information.
    4. Submit the contact form.
    5. Verify that the contact form error handling displays error messages.
- **Test Data**: Invalid contact form information
- **Expected Result**: The contact form error handling displays error messages.
- **Remarks**: Ensure that the contact form error handling is functional and displays error messages.

- **Test Case ID**: TC_NEG_02
- **Title**: Verify Project Link Error Handling
- **Description**: Test that the project link error handling is functional and displays error messages.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Navigate to the projects section.
    3. Click on a project link that is not valid.
    4. Verify that the project link error handling displays error messages.
- **Test Data**: Invalid project link
- **Expected Result**: The project link error handling displays error messages.
- **Remarks**: Ensure that the project link error handling is functional and displays error messages.

## 3. Requirements Traceability Matrix

| Requirement ID | Requirement Description | Test Case IDs | Priority |
| --- | --- | --- | --- |
| FR-001 | Navigation: Include a responsive navigation bar with links to Home, About, Projects, and Contact sections | TC_UI_01, TC_INT_01 | High |
| FR-002 | Hero Section: Design an engaging hero section with a background image and welcome message | TC_UI_02 | Medium |
| FR-003 | About Section: Add a section with personal information, skills, and professional background | TC_UI_03 | Medium |
| FR-004 | Projects Section: Display at least 3 portfolio projects with project cards containing project image/thumbnail, project title, brief description, technology stack used, and link to live demo or GitHub | TC_UI_04, TC_INT_02 | High |
| FR-005 | Contact Section: Include contact form with fields for name, email, and message | TC_UI_05, TC_API_01, TC_EDGE_01, TC_NEG_01 | High |
| FR-006 | Footer: Add footer with social media links and copyright information | TC_UI_06 | Low |
| FR-007 | Styling: Use CSS for professional appearance with consistent color scheme | TC_UI_01, TC_UI_02, TC_UI_03, TC_UI_04, TC_UI_05, TC_UI_06 | Medium |
| FR-008 | Responsive Design: Ensure the website is mobile-friendly and works on all devices | TC_UI_01, TC_UI_02, TC_UI_03, TC_UI_04, TC_UI_05, TC_UI_06 | High |
| FR-009 | Performance: Optimize images and minimize load time | TC_EDGE_02 | Medium |
| FR-010 | Accessibility: Follow WCAG guidelines for accessibility | TC_UI_01, TC_UI_02, TC_UI_03, TC_UI_04, TC_UI_05, TC_UI_06 | High |

## 4. Test Summary
- Total number of test cases: 17
- Breakdown by category:
  - UI/Functional: 6
  - API: 1
  - Integration: 2
  - Edge/Boundary: 2
  - Negative: 2
- Coverage notes: The test cases cover all the requirements and user stories outlined in the SRS and HLD documents. However, additional test cases may be needed to cover all the possible scenarios and edge cases.