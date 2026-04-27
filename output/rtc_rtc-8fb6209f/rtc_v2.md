# Regression Test Cases Document

## 1. Test Objective & Scope
The purpose of regression testing is to ensure that the professional portfolio website functions as expected after any changes or updates. The scope of this testing includes all the features and requirements specified in the SRS document. The test environment prerequisites include a stable internet connection, a compatible browser, and a device with a varying range of screen sizes.

## 2. Test Cases

### UI/Functional Test Cases

- **Test Case ID**: TC_UI_01
- **Title**: Verify Navigation Bar
- **Description**: Test that the navigation bar is responsive and contains links to Home, About, Projects, and Contact sections.
- **Preconditions**: The website is launched in a browser.
- **Test Steps**:
    1. Launch the website in a browser.
    2. Verify that the navigation bar is visible and responsive.
    3. Click on each link in the navigation bar and verify that it navigates to the correct section.
- **Test Data**: None
- **Expected Result**: The navigation bar is responsive and navigates to the correct sections.
- **Remarks**: Verify on different devices and browsers.

- **Test Case ID**: TC_UI_02
- **Title**: Verify Hero Section
- **Description**: Test that the hero section has a background image and a welcome message.
- **Preconditions**: The website is launched in a browser.
- **Test Steps**:
    1. Launch the website in a browser.
    2. Verify that the hero section has a background image.
    3. Verify that the hero section has a welcome message.
- **Test Data**: None
- **Expected Result**: The hero section has a background image and a welcome message.
- **Remarks**: Verify on different devices and browsers.

- **Test Case ID**: TC_UI_03
- **Title**: Verify About Section
- **Description**: Test that the about section includes personal information, skills, and professional background.
- **Preconditions**: The website is launched in a browser.
- **Test Steps**:
    1. Launch the website in a browser.
    2. Navigate to the About section.
    3. Verify that the about section includes personal information, skills, and professional background.
- **Test Data**: None
- **Expected Result**: The about section includes personal information, skills, and professional background.
- **Remarks**: Verify on different devices and browsers.

- **Test Case ID**: TC_UI_04
- **Title**: Verify Projects Section
- **Description**: Test that the projects section displays at least 3 portfolio projects with project cards containing project image/thumbnail, project title, brief description, technology stack used, and link to live demo or GitHub.
- **Preconditions**: The website is launched in a browser.
- **Test Steps**:
    1. Launch the website in a browser.
    2. Navigate to the Projects section.
    3. Verify that at least 3 portfolio projects are displayed.
    4. Verify that each project card contains project image/thumbnail, project title, brief description, technology stack used, and link to live demo or GitHub.
- **Test Data**: None
- **Expected Result**: The projects section displays at least 3 portfolio projects with complete project cards.
- **Remarks**: Verify on different devices and browsers.

- **Test Case ID**: TC_UI_05
- **Title**: Verify Contact Section
- **Description**: Test that the contact section includes a contact form with fields for name, email, and message.
- **Preconditions**: The website is launched in a browser.
- **Test Steps**:
    1. Launch the website in a browser.
    2. Navigate to the Contact section.
    3. Verify that the contact form includes fields for name, email, and message.
- **Test Data**: None
- **Expected Result**: The contact form includes fields for name, email, and message.
- **Remarks**: Verify on different devices and browsers.

- **Test Case ID**: TC_UI_06
- **Title**: Verify Footer
- **Description**: Test that the footer includes social media links and copyright information.
- **Preconditions**: The website is launched in a browser.
- **Test Steps**:
    1. Launch the website in a browser.
    2. Verify that the footer includes social media links.
    3. Verify that the footer includes copyright information.
- **Test Data**: None
- **Expected Result**: The footer includes social media links and copyright information.
- **Remarks**: Verify on different devices and browsers.

- **Test Case ID**: TC_UI_07
- **Title**: Verify Styling Consistency
- **Description**: Test that the website has a professional appearance with a consistent color scheme.
- **Preconditions**: The website is launched in a browser.
- **Test Steps**:
    1. Launch the website in a browser.
    2. Verify that the website has a consistent color scheme.
    3. Verify that the website has a professional appearance.
- **Test Data**: None
- **Expected Result**: The website has a professional appearance with a consistent color scheme.
- **Remarks**: Verify on different devices and browsers.

### API Test Cases
Since there are no APIs specified in the SRS, there are no API test cases.

### Integration Test Cases
- **Test Case ID**: TC_INT_01
- **Title**: Verify Website Loading
- **Description**: Test that the website loads correctly on different devices and browsers.
- **Preconditions**: The website is hosted and accessible.
- **Test Steps**:
    1. Launch the website on different devices (desktop, laptop, tablet, smartphone).
    2. Launch the website on different browsers (Chrome, Firefox, Safari).
    3. Verify that the website loads correctly on each device and browser.
- **Test Data**: None
- **Expected Result**: The website loads correctly on all devices and browsers.
- **Remarks**: Verify on different network conditions.

- **Test Case ID**: TC_INT_02
- **Title**: Verify Website Performance
- **Description**: Test that the website's load time is optimized.
- **Preconditions**: The website is hosted and accessible.
- **Test Steps**:
    1. Launch the website in a browser.
    2. Use a tool to measure the website's load time.
    3. Verify that the load time is within the acceptable range (less than 3 seconds).
- **Test Data**: None
- **Expected Result**: The website's load time is optimized.
- **Remarks**: Verify on different network conditions.

### Edge/Boundary Test Cases
- **Test Case ID**: TC_EDGE_01
- **Title**: Verify Image Loading
- **Description**: Test that images load correctly on the website.
- **Preconditions**: The website is launched in a browser.
- **Test Steps**:
    1. Launch the website in a browser.
    2. Verify that images load correctly on the website.
- **Test Data**: None
- **Expected Result**: Images load correctly on the website.
- **Remarks**: Verify on different devices and browsers.

- **Test Case ID**: TC_EDGE_02
- **Title**: Verify Form Validation
- **Description**: Test that the contact form validates user input correctly.
- **Preconditions**: The website is launched in a browser.
- **Test Steps**:
    1. Launch the website in a browser.
    2. Navigate to the Contact section.
    3. Fill out the contact form with invalid data (e.g., invalid email address).
    4. Verify that the form displays an error message.
- **Test Data**: Invalid email address
- **Expected Result**: The form displays an error message for invalid input.
- **Remarks**: Verify on different devices and browsers.

### Negative Test Cases
- **Test Case ID**: TC_NEG_01
- **Title**: Verify Error Handling
- **Description**: Test that the website handles errors correctly (e.g., 404 error, broken link).
- **Preconditions**: The website is launched in a browser.
- **Test Steps**:
    1. Launch the website in a browser.
    2. Intentionally break a link or navigate to a non-existent page.
    3. Verify that the website displays a meaningful error message.
- **Test Data**: None
- **Expected Result**: The website displays a meaningful error message.
- **Remarks**: Verify on different devices and browsers.

- **Test Case ID**: TC_NEG_02
- **Title**: Verify Accessibility
- **Description**: Test that the website follows WCAG guidelines for accessibility.
- **Preconditions**: The website is launched in a browser.
- **Test Steps**:
    1. Launch the website in a browser.
    2. Use a tool to verify that the website follows WCAG guidelines.
    3. Verify that the website is accessible to users with disabilities.
- **Test Data**: None
- **Expected Result**: The website follows WCAG guidelines for accessibility.
- **Remarks**: Verify using different accessibility tools.

## 3. Requirements Traceability Matrix

| Requirement ID | Requirement Description | Test Case IDs | Priority |
|---|---|---|---|
| 1 | Navigation | TC_UI_01 | High |
| 2 | Hero Section | TC_UI_02 | Medium |
| 3 | About Section | TC_UI_03 | Medium |
| 4 | Projects Section | TC_UI_04 | High |
| 5 | Contact Section | TC_UI_05 | Medium |
| 6 | Footer | TC_UI_06 | Low |
| 7 | Styling | TC_UI_07 | Medium |
| 8 | Responsive Design | TC_INT_01 | High |
| 9 | Performance | TC_INT_02 | Medium |
| 10 | Accessibility | TC_NEG_02 | High |

## 4. Test Summary
- Total number of test cases: 15
- Breakdown by category:
  - UI/Functional: 7
  - API: 0
  - Integration: 2
  - Edge/Boundary: 2
  - Negative: 4
- Coverage notes: The test cases cover all the requirements specified in the SRS document, including performance, accessibility, and styling. Additional test cases may be needed to cover more scenarios and edge cases.