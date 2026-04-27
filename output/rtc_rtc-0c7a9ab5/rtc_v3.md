# Regression Test Cases Document

## 1. Test Objective & Scope
- Purpose of regression testing: To ensure that changes to the website have not introduced new bugs or broken existing functionality.
- In-Scope features: All user-facing features, including navigation, hero section, about section, projects section, contact section, footer, GitHub integration, social media integration, responsive design, and error handling.
- Out-of-Scope features: Backend or database testing (not applicable).
- Test environment prerequisites: A device with a web browser, internet connection, and a valid email address.

## 2. Test Cases

### UI / Functional Test Cases

- **Test Case ID**: TC_UI_01
- **Title**: Verify Navigation Bar Links
- **Description**: Verify that the navigation bar links to Home, About, Projects, and Contact sections.
- **Preconditions**: The website is deployed and accessible.
- **Test Steps**:
    1. Open the website in a web browser.
    2. Verify that the navigation bar is visible and responsive.
    3. Click on each link (Home, About, Projects, Contact) and verify that the corresponding section is displayed.
- **Test Data**: None
- **Expected Result**: The navigation bar links to the correct sections.
- **Remarks**: None

- **Test Case ID**: TC_UI_02
- **Title**: Verify Hero Section Content
- **Description**: Verify that the hero section has a background image and welcome message.
- **Preconditions**: The website is deployed and accessible.
- **Test Steps**:
    1. Open the website in a web browser.
    2. Verify that the hero section is displayed with a background image and welcome message.
- **Test Data**: None
- **Expected Result**: The hero section has a background image and welcome message.
- **Remarks**: None

- **Test Case ID**: TC_UI_03
- **Title**: Verify About Section Content
- **Description**: Verify that the about section has personal information, skills, and professional background.
- **Preconditions**: The website is deployed and accessible.
- **Test Steps**:
    1. Open the website in a web browser.
    2. Navigate to the About section.
    3. Verify that personal information, skills, and professional background are displayed.
- **Test Data**: None
- **Expected Result**: The about section has personal information, skills, and professional background.
- **Remarks**: None

- **Test Case ID**: TC_UI_04
- **Title**: Verify Projects Section Content
- **Description**: Verify that the projects section displays at least 3 portfolio projects with project cards.
- **Preconditions**: The website is deployed and accessible.
- **Test Steps**:
    1. Open the website in a web browser.
    2. Navigate to the Projects section.
    3. Verify that at least 3 portfolio projects are displayed with project cards containing project image/thumbnail, project title, brief description, technology stack used, and link to live demo or GitHub.
- **Test Data**: None
- **Expected Result**: The projects section displays at least 3 portfolio projects with project cards.
- **Remarks**: None

- **Test Case ID**: TC_UI_05
- **Title**: Verify Contact Section Content
- **Description**: Verify that the contact section has a contact form with fields for name, email, and message.
- **Preconditions**: The website is deployed and accessible.
- **Test Steps**:
    1. Open the website in a web browser.
    2. Navigate to the Contact section.
    3. Verify that a contact form is displayed with fields for name, email, and message.
- **Test Data**: None
- **Expected Result**: The contact section has a contact form with fields for name, email, and message.
- **Remarks**: None

- **Test Case ID**: TC_UI_06
- **Title**: Verify Footer Content
- **Description**: Verify that the footer has social media links and copyright information.
- **Preconditions**: The website is deployed and accessible.
- **Test Steps**:
    1. Open the website in a web browser.
    2. Verify that the footer is displayed with social media links and copyright information.
- **Test Data**: None
- **Expected Result**: The footer has social media links and copyright information.
- **Remarks**: None

### API Test Cases

- **Test Case ID**: TC_API_01
- **Title**: Verify GitHub Integration
- **Description**: Verify that the website integrates with GitHub to showcase portfolio projects.
- **Preconditions**: The website is deployed and accessible.
- **Test Steps**:
    1. Open the website in a web browser.
    2. Navigate to the Projects section.
    3. Verify that project data is fetched from GitHub.
- **Test Data**: None
- **Expected Result**: The website integrates with GitHub to showcase portfolio projects.
- **Remarks**: None

### Integration Test Cases

- **Test Case ID**: TC_INT_01
- **Title**: Verify Social Media Integration
- **Description**: Verify that the website integrates with social media platforms for additional connectivity.
- **Preconditions**: The website is deployed and accessible.
- **Test Steps**:
    1. Open the website in a web browser.
    2. Verify that social media links are displayed in the footer.
    3. Click on each social media link and verify that the corresponding social media platform is opened.
- **Test Data**: None
- **Expected Result**: The website integrates with social media platforms for additional connectivity.
- **Remarks**: None

### Edge / Boundary Test Cases

- **Test Case ID**: TC_EDGE_01
- **Title**: Verify Responsive Design
- **Description**: Verify that the website is mobile-friendly and works on all devices.
- **Preconditions**: The website is deployed and accessible.
- **Test Steps**:
    1. Open the website in a web browser on a desktop device.
    2. Verify that the website is displayed correctly.
    3. Open the website in a web browser on a mobile device.
    4. Verify that the website is displayed correctly.
- **Test Data**: None
- **Expected Result**: The website is mobile-friendly and works on all devices.
- **Remarks**: None

### Negative Test Cases

- **Test Case ID**: TC_NEG_01
- **Title**: Verify Error Handling
- **Description**: Verify that the website has error handling for cases like invalid user input, network errors, etc.
- **Preconditions**: The website is deployed and accessible.
- **Test Steps**:
    1. Open the website in a web browser.
    2. Enter invalid data in the contact form.
    3. Verify that an error message is displayed.
- **Test Data**: Invalid data (e.g., invalid email address)
- **Expected Result**: The website has error handling for cases like invalid user input, network errors, etc.
- **Remarks**: None

### Performance Test Cases

- **Test Case ID**: TC_PERF_01
- **Title**: Verify Load Time
- **Description**: Verify that the website loads within 3 seconds on a desktop device and 5 seconds on a mobile device.
- **Preconditions**: The website is deployed and accessible.
- **Test Steps**:
    1. Open the website in a web browser on a desktop device.
    2. Measure the load time.
    3. Open the website in a web browser on a mobile device.
    4. Measure the load time.
- **Test Data**: None
- **Expected Result**: The website loads within 3 seconds on a desktop device and 5 seconds on a mobile device.
- **Remarks**: None

- **Test Case ID**: TC_PERF_02
- **Title**: Verify Image Optimization
- **Description**: Verify that images are optimized for web use.
- **Preconditions**: The website is deployed and accessible.
- **Test Steps**:
    1. Open the website in a web browser.
    2. Verify that images are displayed correctly and are optimized for web use.
- **Test Data**: None
- **Expected Result**: Images are optimized for web use.
- **Remarks**: None

- **Test Case ID**: TC_PERF_03
- **Title**: Verify Page Rendering
- **Description**: Verify that pages render correctly under different network conditions.
- **Preconditions**: The website is deployed and accessible.
- **Test Steps**:
    1. Open the website in a web browser on a desktop device with a slow internet connection.
    2. Verify that pages render correctly.
    3. Open the website in a web browser on a mobile device with a slow internet connection.
    4. Verify that pages render correctly.
- **Test Data**: None
- **Expected Result**: Pages render correctly under different network conditions.
- **Remarks**: None

### Accessibility Test Cases

- **Test Case ID**: TC_ACC_01
- **Title**: Verify WCAG Compliance
- **Description**: Verify that the website follows WCAG guidelines for accessibility.
- **Preconditions**: The website is deployed and accessible.
- **Test Steps**:
    1. Open the website in a web browser.
    2. Verify that the website is accessible and follows WCAG guidelines.
- **Test Data**: None
- **Expected Result**: The website follows WCAG guidelines for accessibility.
- **Remarks**: None

- **Test Case ID**: TC_ACC_02
- **Title**: Verify Screen Reader Compatibility
- **Description**: Verify that the website is compatible with screen readers.
- **Preconditions**: The website is deployed and accessible.
- **Test Steps**:
    1. Open the website in a web browser with a screen reader.
    2. Verify that the website is displayed correctly and is