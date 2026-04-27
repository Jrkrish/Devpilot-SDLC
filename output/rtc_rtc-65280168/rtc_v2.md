# Regression Test Cases Document

## 1. Test Objective & Scope
- **Purpose of regression testing**: Ensure that new changes or deployments do not break the existing static portfolio website functionality, particularly the responsive UI, core web vitals, accessibility standards, and external Formspree API integration.
- **In-Scope features**: Static asset delivery, semantic HTML5 structure, responsive CSS media queries, image loading/WebP optimization, client-side HTML5 form validation, HTTP POST payload creation, WCAG 2.1 Level AA compliance, Lighthouse performance metrics (LCP $ < 1.5 $ seconds), and successful form routing to Formspree.
- **Out-of-Scope features**: Dynamic database queries, backend routing paths, SMTP server infrastructure testing, Formspree internal server validations, admin authentication mechanisms.
- **Test environment prerequisites**: Deployed site on GitHub Pages (HTTPS/TLS 1.3 enforced), Chrome/Firefox/Edge browsers, screen reader software, Lighthouse extension, and mobile device emulators.

## 2. Test Cases

### UI / Functional
- **Test Case ID**: TC_UI_01
- **Title**: Verify Navigation Bar and Smooth Scrolling
- **Description**: Ensure the navigation bar links are functional and trigger smooth scrolling to the respective sections.
- **Preconditions**: Website is loaded successfully on a modern browser.
- **Test Steps**:
    1. Navigate to the portfolio homepage (`/index.html`).
    2. Click on the "About" link in the navigation bar.
    3. Observe the page scroll behavior.
    4. Click on the "Projects" and "Contact" links successively.
- **Test Data**: None
- **Expected Result**: Page smoothly scrolls to the correct semantic sections (About, Projects, Contact) without hard jumping.
- **Remarks**: Validates US-001.

- **Test Case ID**: TC_UI_02
- **Title**: Verify Projects Showcase Container
- **Description**: Validate that at least 3 project cards render correctly with required metadata.
- **Preconditions**: Website is loaded successfully.
- **Test Steps**:
    1. Navigate to the homepage and scroll to the "Projects" section.
    2. Count the number of project cards displayed.
    3. Inspect each card for a thumbnail/image, title, brief description, technical stack, and a functioning Live Demo/GitHub link.
    4. Click on the Live Demo/GitHub links.
- **Test Data**: None
- **Expected Result**: Exactly 3 or more project cards are displayed. All cards contain the required data and valid external links.
- **Remarks**: Validates US-002.

- **Test Case ID**: TC_UI_03
- **Title**: Verify Accessibility via Keyboard Navigation
- **Description**: Ensure the entire site can be navigated using only the keyboard, adhering to WCAG 2.1 Level AA.
- **Preconditions**: Website is loaded in a browser. User does not use a mouse.
- **Test Steps**:
    1. Navigate to the homepage.
    2. Press the `Tab` key repeatedly to traverse through navigation links, project links, and the contact form elements.
    3. Confirm focus indicators are visible on all interactive elements.
    4. Press `Enter` on a navigation link to verify activation.
- **Test Data**: None
- **Expected Result**: Focus indicators are clearly visible. All interactive elements are reachable via `Tab`.
- **Remarks**: Critical for Lighthouse accessibility score of 100.

- **Test Case ID**: TC_UI_04
- **Title**: Verify Visual Content and Responsive Mobile Layout
- **Description**: Ensure the Hero, About, and Footer sections render correctly across desktop and mobile viewports.
- **Preconditions**: Website loaded in Chrome DevTools.
- **Test Steps**:
    1. Verify Hero section contains a background image and welcome message.
    2. Verify About section contains skills, personal information, and professional background text.
    3. Verify Footer contains working social links and copyright text.
    4. Toggle device toolbar (e.g., iPhone 12 Pro, iPad Air, 1080p desktop) and verify the layout adapts sequentially without horizontal scrolling.
- **Test Data**: Viewports: 390x844 (Mobile), 820x1180 (Tablet), 1920x1080 (Desktop).
- **Expected Result**: Proper content is present in Hero, About, and Footer. Media queries successfully restructure the layout for mobile and tablet breakpoints.
- **Remarks**: Addresses missing SRS alignment for Hero content, detailed About details, Footer layout, and responsiveness requirements (US-001, US-003).

### API
- **Test Case ID**: TC_API_01
- **Title**: Verify Synthetic Health Check Endpoint
- **Description**: Ensure the `/health` endpoint is reachable and returns a successful response from the CDN edge.
- **Preconditions**: Site is deployed to the production CDN (GitHub Pages).
- **Test Steps**:
    1. Open a terminal or API client.
    2. Send a `GET` request to `https://[portfolio-domain]/health`.
    3. Inspect the HTTP response status code.
- **Test Data**: None
- **Expected Result**: The endpoint returns an HTTP 200 OK status.
- **Remarks**: Verifies CDN edge availability.

- **Test Case ID**: TC_API_02
- **Title**: Verify 404 Error Routing
- **Description**: Validate that non-existent paths redirect to the custom 404 error page.
- **Preconditions**: Website is deployed.
- **Test Steps**:
    1. Navigate to a non-existent URL (e.g., `https://[portfolio-domain]/invalidpath`).
    2. Verify the rendered page.
- **Test Data**: URL path: `/invalidpath`
- **Expected Result**: The custom `/404.html` page is displayed.
- **Remarks**: Covers standard static site routing fallback.

### Integration
- **Test Case ID**: TC_INT_01
- **Title**: Verify Successful Form Submission to Formspree
- **Description**: Ensure that valid contact form details are successfully POSTed to the Formspree API.
- **Preconditions**: Network connection is active. Formspree endpoint is configured in the HTML form `action` attribute.
- **Test Steps**:
    1. Scroll to the Contact section.
    2. Enter a valid name in the Name field.
    3. Enter a valid email in the Email field.
    4. Enter a text message in the Message field.
    5. Click the "Submit" or "Send" button.
- **Test Data**: Name: Jane Doe; Email: test@example.com; Message: Hello, this is an integration test.
- **Expected Result**: Form data is sent via POST to Formspree, and the user is redirected to `/thanks.html`.
- **Remarks**: Validates US-004. Formspree free tier limit (50/month) applies.

### Edge / Boundary
- **Test Case ID**: TC_EDGE_01
- **Title**: Verify Performance Constraint LCP under Throttled Network
- **Description**: Ensure Largest Contentful Paint (LCP) is $ < 1.5 $ seconds on a 4G connection.
- **Preconditions**: Chrome DevTools open.
- **Test Steps**:
    1. Open Chrome DevTools and navigate to the "Network" tab.
    2. Set the throttling profile to "Fast 3G" or "4G".
    3. Reload the portfolio page without cache (`Ctrl+F5`).
    4. Open the "Lighthouse" or "Performance" tab and assess LCP.
- **Test Data**: None
- **Expected Result**: LCP remains $ < 1.5 $ seconds. Images load in WebP format.
- **Remarks**: Verifies ADR 001 performance tradeoffs.

- **Test Case ID**: TC_EDGE_02
- **Title**: Verify Maximum Character Input in Form Message
- **Description**: Validate behavior when a massively long string is entered into the contact form message body.
- **Preconditions**: Website is loaded.
- **Test Steps**:
    1. Navigate to the contact form.
    2. Fill out Name and Email with valid data.
    3. Paste a string of 10,000 characters into the Message text area.
    4. Click Submit.
- **Test Data**: Name: Tester; Email: test@test.com; Message: [10,000 character alphanumeric string]
- **Expected Result**: Payload is successfully created, or HTML5 attributes correctly restrict input length prior to submission.
- **Remarks**: Tests client-side browser handling limits.

### Negative
- **Test Case ID**: TC_NEG_01
- **Title**: Verify Form Submission with Invalid Email Format
- **Description**: Ensure client-side HTML5 validation prevents form submission when the email address is improperly formatted.
- **Preconditions**: Website is loaded.
- **Test Steps**:
    1. Navigate to the Contact section.
    2. Enter a valid name.
    3. Enter an invalid email address format.
    4. Enter a valid message.
    5. Click the "Submit" button.
- **Test Data**: Name: John; Email: plainaddress; Message: Testing invalid email.
- **Expected Result**: The browser prevents submission and displays an HTML5 validation error.
- **Remarks**: No HTTP POST request should be triggered.

- **Test Case ID**: TC_NEG_02
- **Title**: Verify Form Submission with Empty Mandatory Fields
- **Description**: Ensure the contact form cannot be submitted if mandatory fields are left blank.
- **Preconditions**: Website is loaded.
- **Test Steps**:
    1. Navigate to the Contact section.
    2. Leave Name, Email, and Message fields completely blank.
    3. Click the "Submit" button.
- **Test Data**: Name: [Blank]; Email: [Blank]; Message: [Blank]
- **Expected Result**: The browser triggers HTML5 validation for the `required` fields and prevents the POST request.
- **Remarks**: Tests client-side constraints.

## 3. Requirements Traceability Matrix

| Requirement ID | Requirement Description | Test Case IDs | Priority |
|---|---|---|---|
| US-001 | Responsive Navigation and Hero Layout | TC_UI_01, TC_UI_04 | High |
| US-002 | Projects Showcase | TC_UI_02 | High |
| US-003 | About Section and Footer | TC_UI_01, TC_UI_04 | Medium |
| US-004 | Functional Contact Form | TC_INT_01, TC_NEG_01, TC_NEG_02, TC_EDGE_02 | High |
| NFR-PERF | Core Web Vitals & LCP $ < 1.5 $s | TC_EDGE_01 | High |
| NFR-ACC | Accessibility WCAG 2.1 Level AA | TC_UI_03 | High |
| SYS-API | API Health Check Endpoint | TC_API_01 | Medium |
| SYS-ERR | Custom 404 Error Routing | TC_API_02 | Low |

## 4. Test Summary
- **Total number of test cases**: 11
- **Breakdown by category**: 
  - UI / Functional: 4
  - API: 2
  - Integration: 1
  - Edge / Boundary: 2
  - Negative: 2
- **Coverage notes**: The suite fully covers static views, critical user journeys, responsive/performance thresholds, accessibility mandates, and negative flows involving the third-party Formspree integration. Infrastructure/SMTP limits are considered external and out of scope. The addition of TC_UI_04 ensures 100% test coverage against missing structural and media query requirements defined in the SRS.