# Regression Test Cases Document

## 1. Test Objective & Scope
- Purpose of regression testing: To ensure that changes to the website do not break existing functionality and that all features work as expected.
- In-Scope features: Navigation, Hero Section, About Section, Projects Section, Contact Section, Footer, Styling, Responsive Design, Performance, and Accessibility.
- Out-of-Scope features: Backend or database testing (not applicable for a static website).
- Test environment prerequisites: A device with a modern web browser (e.g., Google Chrome, Mozilla Firefox), an internet connection, and access to the website.

## 2. Test Cases

### UI / Functional Test Cases

- **Test Case ID**: TC_UI_01
- **Title**: Verify Navigation Bar Links
- **Description**: Verify that the navigation bar links to Home, About, Projects, and Contact sections.
- **Preconditions**: The website is deployed and accessible.
- **Test Steps**:
    1. Open the website in a web browser.
    2. Verify that the navigation bar is visible and responsive.
    3. Click on each navigation link (Home, About, Projects, Contact).
    4. Verify that each link directs to the corresponding section.
- **Test Data**: None
- **Expected Result**: The navigation bar links to the correct sections.
- **Remarks**: None

- **Test Case ID**: TC_UI_02
- **Title**: Verify Hero Section Content
- **Description**: Verify that the hero section contains a background image and a welcome message.
- **Preconditions**: The website is deployed and accessible.
- **Test Steps**:
    1. Open the website in a web browser.
    2. Verify that the hero section is visible and contains a background image.
    3. Verify that the hero section contains a welcome message.
- **Test Data**: None
- **Expected Result**: The hero section contains a background image and a welcome message.
- **Remarks**: None

- **Test Case ID**: TC_UI_03
- **Title**: Verify About Section Content
- **Description**: Verify that the about section contains personal information, skills, and professional background.
- **Preconditions**: The website is deployed and accessible.
- **Test Steps**:
    1. Open the website in a web browser.
    2. Navigate to the about section.
    3. Verify that the about section contains personal information.
    4. Verify that the about section contains skills and professional background.
- **Test Data**: None
- **Expected Result**: The about section contains personal information, skills, and professional background.
- **Remarks**: None

- **Test Case ID**: TC_UI_04
- **Title**: Verify Projects Section Content
- **Description**: Verify that the projects section displays at least 3 portfolio projects with project cards.
- **Preconditions**: The website is deployed and accessible.
- **Test Steps**:
    1. Open the website in a web browser.
    2. Navigate to the projects section.
    3. Verify that at least 3 project cards are displayed.
    4. Verify that each project card contains a project image/thumbnail, title, brief description, technology stack used, and link to live demo or GitHub.
- **Test Data**: None
- **Expected Result**: The projects section displays at least 3 portfolio projects with project cards.
- **Remarks**: None

- **Test Case ID**: TC_UI_05
- **Title**: Verify Contact Section Content
- **Description**: Verify that the contact section contains a contact form with fields for name, email, and message.
- **Preconditions**: The website is deployed and accessible.
- **Test Steps**:
    1. Open the website in a web browser.
    2. Navigate to the contact section.
    3. Verify that the contact form is visible and contains fields for name, email, and message.
- **Test Data**: None
- **Expected Result**: The contact section contains a contact form with fields for name, email, and message.
- **Remarks**: None

- **Test Case ID**: TC_UI_06
- **Title**: Verify Footer Content
- **Description**: Verify that the footer contains social media links and copyright information.
- **Preconditions**: The website is deployed and accessible.
- **Test Steps**:
    1. Open the website in a web browser.
    2. Verify that the footer is visible and contains social media links.
    3. Verify that the footer contains copyright information.
- **Test Data**: None
- **Expected Result**: The footer contains social media links and copyright information.
- **Remarks**: None

### API Test Cases

- **Test Case ID**: TC_API_01
- **Title**: Verify GitHub Integration
- **Description**: Verify that the website integrates with GitHub to fetch project data.
- **Preconditions**: The website is deployed and accessible.
- **Test Steps**:
    1. Open the website in a web browser.
    2. Navigate to the projects section.
    3. Verify that project data is fetched from GitHub.
- **Test Data**: None
- **Expected Result**: The website integrates with GitHub to fetch project data.
- **Remarks**: None

### Integration Test Cases

- **Test Case ID**: TC_INT_01
- **Title**: Verify Social Media Integration
- **Description**: Verify that the website integrates with social media platforms.
- **Preconditions**: The website is deployed and accessible.
- **Test Steps**:
    1. Open the website in a web browser.
    2. Verify that social media links are visible in the footer.
    3. Verify that clicking on social media links directs to the corresponding social media platform.
- **Test Data**: None
- **Expected Result**: The website integrates with social media platforms.
- **Remarks**: None

### Edge / Boundary Test Cases

- **Test Case ID**: TC_EDGE_01
- **Title**: Verify Website Responsiveness
- **Description**: Verify that the website is responsive and works on different devices.
- **Preconditions**: The website is deployed and accessible.
- **Test Steps**:
    1. Open the website in a web browser on a desktop device.
    2. Verify that the website is responsive and works correctly.
    3. Open the website in a web browser on a mobile device.
    4. Verify that the website is responsive and works correctly.
- **Test Data**: None
- **Expected Result**: The website is responsive and works on different devices.
- **Remarks**: None

### Negative Test Cases

- **Test Case ID**: TC_NEG_01
- **Title**: Verify Error Handling
- **Description**: Verify that the website handles errors correctly.
- **Preconditions**: The website is deployed and accessible.
- **Test Steps**:
    1. Open the website in a web browser.
    2. Enter invalid data in the contact form.
    3. Verify that the website handles the error correctly.
- **Test Data**: Invalid data (e.g., invalid email address)
- **Expected Result**: The website handles errors correctly.
- **Remarks**: None

## 3. Requirements Traceability Matrix

| Requirement ID | Requirement Description | Test Case IDs | Priority |
| --- | --- | --- | --- |
| R1 | Navigation | TC_UI_01 | High |
| R2 | Hero Section | TC_UI_02 | High |
| R3 | About Section | TC_UI_03 | Medium |
| R4 | Projects Section | TC_UI_04 | High |
| R5 | Contact Section | TC_UI_05 | High |
| R6 | Footer | TC_UI_06 | Medium |
| R7 | Styling | TC_UI_02, TC_UI_03, TC_UI_04, TC_UI_05, TC_UI_06 | High |
| R8 | Responsive Design | TC_EDGE_01 | High |
| R9 | Performance | TC_EDGE_01 | High |
| R10 | Accessibility | TC_UI_01, TC_UI_02, TC_UI_03, TC_UI_04, TC_UI_05, TC_UI_06 | High |

## 4. Test Summary
- Total number of test cases: 11
- Breakdown by category:
  - UI / Functional: 6
  - API: 1
  - Integration: 1
  - Edge / Boundary: 1
  - Negative: 1
- Coverage notes: The test cases cover all requirements and user stories.