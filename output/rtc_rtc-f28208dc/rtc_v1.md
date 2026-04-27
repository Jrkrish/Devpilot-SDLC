# Regression Test Cases Document

## 1. Test Objective & Scope
- **Purpose**: Validate the existing features of the static HTML/CSS portfolio website to ensure no regressions occur during updates.
- **In-Scope**: UI/UX rendering, responsive behavior, cross-browser compatibility, client-side form validation, accessibility (WCAG), and static frontend performance.
- **Out-of-Scope**: Server-side form processing, database integration, server hosting environment tests.
- **Test Environment**: Latest versions of Chrome, Firefox, Safari, and Edge. Devices: Desktop (1920x1080), Tablet (768x1024), Mobile (375x667).

## 2. Test Cases

- **Test Case ID**: TC_UI_01
- **Title**: Verify Main Navigation Bar Rendering and Links
- **Description**: Ensure the navigation bar displays correctly and links navigate to the appropriate sections.
- **Preconditions**: Website is deployed and accessible via a web browser.
- **Test Steps**:
    1. Navigate to the website entry page.
    2. Observe the navigation bar at the top of the page.
    3. Click on "About", "Projects", and "Contact" links sequentially.
- **Test Data**: None
- **Expected Result**: Navigation bar is visible. Clicking links scrolls or routes the user to the corresponding sections (Home, About, Projects, Contact).
- **Remarks**: Validates primary navigation functionality.

- **Test Case ID**: TC_UI_02
- **Title**: Verify Project Cards Content Rendering
- **Description**: Ensure the Projects section displays at least three project cards with all required elements.
- **Preconditions**: Website is loaded. User is on the Projects section.
- **Test Steps**:
    1. Scroll to the "Projects" section.
    2. Count the number of project cards.
    3. Inspect the first project card for an image, title, description, technology stack, and demo/GitHub link.
- **Test Data**: None
- **Expected Result**: At least 3 project cards are displayed. Each contains all specified elements and functional outbound links.
- **Remarks**: Links should ideally open in a new tab.

- **Test Case ID**: TC_API_01
- **Title**: Verify Contact Form Submission Endpoint (Client-Side)
- **Description**: Validate that the contact form triggers the correct frontend action since no backend is specified.
- **Preconditions**: Website is loaded.
- **Test Steps**:
    1. Navigate to the Contact section.
    2. Enter valid test data in all fields.
    3. Click the submit button.
    4. Inspect network requests or form action behavior.
- **Test Data**: Name: Jane Doe; Email: jane@example.com; Message: Test message.
- **Expected Result**: Form action triggers appropriately (e.g., `mailto:` or default `POST` to undefined endpoint) without causing page errors, as backend API is out of scope.
- **Remarks**: Backend is undefined; this focuses on client UI submission handling.

- **Test Case ID**: TC_INT_01
- **Title**: Verify Footer Social Media Link Integrations
- **Description**: Ensure footer social media links successfully redirect to external platforms.
- **Preconditions**: Website is loaded.
- **Test Steps**:
    1. Scroll to the bottom footer section.
    2. Click on the provided social media icons/links.
- **Test Data**: None
- **Expected Result**: User is redirected to the correct external social media profiles.
- **Remarks**: Ensures valid integration with third-party URLs.

- **Test Case ID**: TC_EDGE_01
- **Title**: Verify Responsive Design at Exact Breakpoints
- **Description**: Validate website layout at exact CSS media query boundaries (e.g., 768px).
- **Preconditions**: Website is loaded in a browser with developer tools open.
- **Test Steps**:
    1. Resize the browser window exactly to 768px width.
    2. Check the navigation menu state (e.g., hamburger menu vs. inline links).
    3. Check project cards layout (e.g., column stacking).
- **Test Data**: Viewport Width: $768px$
- **Expected Result**: Layout transitions smoothly without horizontal scrolling or overlapping elements.
- **Remarks**: Vital for mobile-friendly requirements.

- **Test Case ID**: TC_NEG_01
- **Title**: Verify Contact Form Validation with Invalid Email
- **Description**: Ensure the contact form rejects incorrectly formatted email addresses via HTML5 client-side validation.
- **Preconditions**: Website is loaded. User is on the Contact section.
- **Test Steps**:
    1. Enter a valid name.
    2. Enter an invalid email address (e.g., missing '@').
    3. Enter a valid message.
    4. Click the "Submit" button.
- **Test Data**: Name: John Doe; Email: invalid.email.com; Message: Hello.
- **Expected Result**: Form is not submitted. Browser displays an HTML5 validation error near the email input field requiring the '@' symbol.
- **Remarks**: Validates standard HTML/CSS form required states.

## 3. Requirements Traceability Matrix

| Requirement ID | Requirement Description | Test Case IDs | Priority |
|---|---|---|---|
| REQ-01 | Responsive navigation bar linking to sections | TC_UI_01, TC_EDGE_01 | High |
| REQ-02 | Projects section displaying at least 3 project cards | TC_UI_02 | High |
| REQ-03 | Contact form validation (name, email, message) | TC_API_01, TC_NEG_01 | High |
| REQ-04 | Footer rendering with functional social media links | TC_INT_01 | Medium |
| REQ-05 | Responsive Design / Mobile-friendly | TC_EDGE_01 | High |

## 4. Test Summary
- **Total number of test cases**: 6
- **Breakdown by category**: 
  - UI/Functional: 2
  - API: 1
  - Integration: 1
  - Edge/Boundary: 1
  - Negative: 1
- **Coverage notes**: Covers 100% of the priority UI/UX scenarios outlined in the SRS for a static site. Backend dependencies are excluded from API tests per architecture decisions.