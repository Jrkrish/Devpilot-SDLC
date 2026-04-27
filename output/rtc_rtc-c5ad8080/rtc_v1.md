# Regression Test Cases Document

## 1. Test Objective & Scope
The objective of this regression testing is to ensure that the professional portfolio website meets all the requirements specified in the SRS document. The scope of this testing includes all user-facing features, responsive design, accessibility, and performance optimization. The test environment prerequisites include a stable internet connection, a web browser (e.g., Google Chrome, Mozilla Firefox), and a device (e.g., desktop, laptop, mobile phone, tablet).

## 2. Test Cases

### UI/Functional Test Cases

- **Test Case ID**: TC_UI_01
- **Title**: Verify Navigation Bar Responsiveness
- **Description**: Test that the navigation bar is responsive and works as expected on different devices and screen sizes.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Verify that the navigation bar is visible and functional.
    3. Resize the browser window to simulate different screen sizes.
    4. Verify that the navigation bar adapts correctly to each screen size.
    5. Repeat steps 1-4 on a mobile phone and tablet.
- **Test Data**: None
- **Expected Result**: The navigation bar should be responsive and work as expected on all devices and screen sizes.
- **Remarks**: This test case covers the navigation requirement.

- **Test Case ID**: TC_UI_02
- **Title**: Verify Hero Section
- **Description**: Test that the hero section is displayed correctly with a background image and welcome message.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Verify that the hero section is visible and contains a background image and welcome message.
    3. Verify that the background image is optimized for web use and loads quickly.
- **Test Data**: None
- **Expected Result**: The hero section should be displayed correctly with a background image and welcome message.
- **Remarks**: This test case covers the hero section requirement.

- **Test Case ID**: TC_UI_03
- **Title**: Verify About Section
- **Description**: Test that the about section is displayed correctly with personal information, skills, and professional background.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Navigate to the about section.
    3. Verify that the about section contains personal information, skills, and professional background.
- **Test Data**: None
- **Expected Result**: The about section should be displayed correctly with personal information, skills, and professional background.
- **Remarks**: This test case covers the about section requirement.

- **Test Case ID**: TC_UI_04
- **Title**: Verify Projects Section
- **Description**: Test that the projects section is displayed correctly with at least 3 portfolio projects.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Navigate to the projects section.
    3. Verify that the projects section contains at least 3 portfolio projects.
    4. Verify that each project card contains a project image/thumbnail, project title, brief description, technology stack used, and link to live demo or GitHub.
- **Test Data**: None
- **Expected Result**: The projects section should be displayed correctly with at least 3 portfolio projects.
- **Remarks**: This test case covers the projects section requirement.

- **Test Case ID**: TC_UI_05
- **Title**: Verify Contact Section
- **Description**: Test that the contact section is displayed correctly with a contact form.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Navigate to the contact section.
    3. Verify that the contact section contains a contact form with fields for name, email, and message.
- **Test Data**: None
- **Expected Result**: The contact section should be displayed correctly with a contact form.
- **Remarks**: This test case covers the contact section requirement.

- **Test Case ID**: TC_UI_06
- **Title**: Verify Footer
- **Description**: Test that the footer is displayed correctly with social media links and copyright information.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Verify that the footer is visible and contains social media links and copyright information.
- **Test Data**: None
- **Expected Result**: The footer should be displayed correctly with social media links and copyright information.
- **Remarks**: This test case covers the footer requirement.

- **Test Case ID**: TC_UI_07
- **Title**: Verify Styling
- **Description**: Test that the website has a professional appearance with a consistent color scheme.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Verify that the website has a professional appearance with a consistent color scheme.
- **Test Data**: None
- **Expected Result**: The website should have a professional appearance with a consistent color scheme.
- **Remarks**: This test case covers the styling requirement.

- **Test Case ID**: TC_UI_08
- **Title**: Verify Responsive Design
- **Description**: Test that the website is mobile-friendly and works on all devices.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Resize the browser window to simulate different screen sizes.
    3. Verify that the website adapts correctly to each screen size.
    4. Repeat steps 1-3 on a mobile phone and tablet.
- **Test Data**: None
- **Expected Result**: The website should be mobile-friendly and work on all devices.
- **Remarks**: This test case covers the responsive design requirement.

- **Test Case ID**: TC_UI_09
- **Title**: Verify Performance
- **Description**: Test that the website loads quickly and is optimized for performance.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Verify that the website loads quickly.
    3. Use a tool (e.g., Google PageSpeed Insights) to verify that the website is optimized for performance.
- **Test Data**: None
- **Expected Result**: The website should load quickly and be optimized for performance.
- **Remarks**: This test case covers the performance requirement.

- **Test Case ID**: TC_UI_10
- **Title**: Verify Accessibility
- **Description**: Test that the website follows WCAG guidelines for accessibility.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Use a tool (e.g., WAVE Web Accessibility Evaluation Tool) to verify that the website follows WCAG guidelines for accessibility.
- **Test Data**: None
- **Expected Result**: The website should follow WCAG guidelines for accessibility.
- **Remarks**: This test case covers the accessibility requirement.

### API Test Cases

- **Test Case ID**: TC_API_01
- **Title**: Verify API Endpoint for Contact Form Submission
- **Description**: Test that the API endpoint for contact form submission is working correctly.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Navigate to the contact section.
    3. Fill out the contact form and submit it.
    4. Verify that the API endpoint is called correctly and returns a success response.
- **Test Data**: Name, email, and message for the contact form.
- **Expected Result**: The API endpoint should be called correctly and return a success response.
- **Remarks**: This test case covers the API endpoint for contact form submission.

### Integration Test Cases

- **Test Case ID**: TC_INT_01
- **Title**: Verify Integration of Navigation Bar and Sections
- **Description**: Test that the navigation bar is integrated correctly with the different sections of the website.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Verify that the navigation bar is visible and functional.
    3. Click on each link in the navigation bar and verify that it navigates to the correct section.
- **Test Data**: None
- **Expected Result**: The navigation bar should be integrated correctly with the different sections of the website.
- **Remarks**: This test case covers the integration of the navigation bar and sections.

- **Test Case ID**: TC_INT_02
- **Title**: Verify Integration of Contact Form and API Endpoint
- **Description**: Test that the contact form is integrated correctly with the API endpoint for contact form submission.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Navigate to the contact section.
    3. Fill out the contact form and submit it.
    4. Verify that the API endpoint is called correctly and returns a success response.
- **Test Data**: Name, email, and message for the contact form.
- **Expected Result**: The contact form should be integrated correctly with the API endpoint.
- **Remarks**: This test case covers the integration of the contact form and API endpoint.

### Edge/Boundary Test Cases

- **Test Case ID**: TC_EDGE_01
- **Title**: Verify Website Behavior on Different Screen Sizes
- **Description**: Test that the website behaves correctly on different screen sizes.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Resize the browser window to simulate different screen sizes.
    3. Verify that the website adapts correctly to each screen size.
- **Test Data**: None
- **Expected Result**: The website should behave correctly on different screen sizes.
- **Remarks**: This test case covers the website behavior on different screen sizes.

- **Test Case ID**: TC_EDGE_02
- **Title**: Verify Website Behavior on Different Browsers
- **Description**: Test that the website behaves correctly on different browsers.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on different browsers (e.g., Google Chrome, Mozilla Firefox, Safari).
    2. Verify that the website behaves correctly on each browser.
- **Test Data**: None
- **Expected Result**: The website should behave correctly on different browsers.
- **Remarks**: This test case covers the website behavior on different browsers.

### Negative Test Cases

- **Test Case ID**: TC_NEG_01
- **Title**: Verify Error Handling for Invalid Contact Form Submission
- **Description**: Test that the website handles errors correctly for invalid contact form submissions.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Navigate to the contact section.
    3. Fill out the contact form with invalid data (e.g., invalid email address).
    4. Submit the contact form and verify that an error message is displayed.
- **Test Data**: Invalid data for the contact form.
- **Expected Result**: The website should handle errors correctly for invalid contact form submissions.
- **Remarks**: This test case covers the error handling for invalid contact form submissions.

- **Test Case ID**: TC_NEG_02
- **Title**: Verify Error Handling for API Endpoint Errors
- **Description**: Test that the website handles errors correctly for API endpoint errors.
- **Preconditions**: None
- **Test Steps**:
    1. Open the website on a desktop browser.
    2. Navigate to the contact section.
    3. Fill out the contact form and submit it.
    4. Simulate an API endpoint error (e.g., by disabling the API endpoint).
    5. Verify that an error message is displayed.
- **Test Data**: None
- **Expected Result**: The website should handle errors correctly for API endpoint errors.
- **Remarks**: This test case covers the error handling for API endpoint errors.

## 3. Requirements Traceability Matrix

| Requirement ID | Requirement Description | Test Case IDs | Priority |
| --- | --- | --- | --- |
| R1 | Navigation | TC_UI_01, TC_INT_01 | High |
| R2 | Hero Section | TC_UI_02 | Medium |
| R3 | About Section | TC_UI_03 | Medium |
| R4 | Projects Section | TC_UI_04 | Medium |
| R5 | Contact Section | TC_UI_05, TC_API_01, TC_INT_02 | High |
| R6 | Footer | TC_UI_06 | Low |
| R7 | Styling | TC_UI_07 | Medium |
| R8 | Responsive Design | TC_UI_08, TC_EDGE_01 | High |
| R9 | Performance | TC_UI_09 | High |
| R10 | Accessibility | TC_UI_10 | High |

## 4. Test Summary
- Total number of test cases: 20
- Breakdown by category:
  - UI/Functional: 10
  - API: 1
  - Integration: 2
  - Edge/Boundary: 2
  - Negative: 2
- Coverage notes: The test cases cover all the requirements specified in the SRS document, including navigation, hero section, about section, projects section, contact section, footer, styling, responsive design, performance, and accessibility. The test cases also cover error handling for invalid contact form submissions and API endpoint errors.