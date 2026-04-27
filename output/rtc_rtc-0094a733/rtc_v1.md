# Regression Test Cases Document

## 1. Test Objective & Scope
- **Purpose**: Verify the structural integrity, visual regression, functional integration, and performance of the Personal Portfolio website following recent updates.
- **In-Scope**: Cross-browser UI rendering, CSS Grid/Flexbox responsiveness, Core Web Vitals ($ LCP < 2.5s $, $ FID < 100ms $, $ CLS < 0.1 $), WCAG AA accessibility, Formspree API integration (status 200, 429, 500), and static asset delivery.
- **Out-of-Scope**: Server-side compute performance, mailbox delivery configurations, and external SMTP routing.
- **Test Environment**: Any modern browser (Chrome, Firefox, Safari) simulating Mobile, Tablet, and Desktop viewports.

## 2. Test Cases

- **Test Case ID**: TC_UI_01
- **Title**: Verify Core Web Vitals and Semantic Layout
- **Description**: Ensure the static site meets established performance thresholds and strict semantic HTML structural requirements.
- **Preconditions**: Portfolio site is deployed on GitHub pages. Lighthouse or Web Vitals testing tool is accessible.
- **Test Steps**:
    1. Open the portfolio homepage in Chrome.
    2. Open Lighthouse / Web Vitals extension.
    3. Generate a performance and accessibility report.
    4. Inspect the DOM for native semantic tags (`<header>`, `<nav>`, `<main>`, `<section>`, `<footer>`) and explicit `width`/`height` on `<img>` tags.
- **Test Data**: None
- **Expected Result**: Performance metrics satisfy mathematical constraints: $ LCP < 2.5s $, $ FID < 100ms $, and $ CLS < 0.1 $. WCAG AA accessibility checks pass, and all images below the fold contain `loading="lazy"`.
- **Remarks**: Direct validation of ADR-004 and performance constraints.

- **Test Case ID**: TC_UI_02
- **Title**: Verify Projects Grid Responsiveness
- **Description**: Validate that the CSS Grid constraint behaves correctly across viewports natively.
- **Preconditions**: Site is accessible in a modern desktop browser.
- **Test Steps**:
    1. Navigate to the Projects section.
    2. Verify at least 3 project cards are displayed with WebP/SVG thumbnails.
    3. Resize the viewport from Desktop (e.g., 1440px) down to Mobile (e.g., 375px).
    4. Verify that the grid collapses into a single column on mobile without overlapping.
- **Test Data**: Desktop width: 1440px; Mobile width: 375px.
- **Expected Result**: Native Flexbox/Grid applies smoothly. The layout gracefully shifts without horizontal scrolling or DOM clipping.
- **Remarks**: Validates ADR-002 constraints (No Bootstrap/Tailwind).

- **Test Case ID**: TC_API_01
- **Title**: Verify Static SEO Assets and Redirects
- **Description**: Test the availability of mandatory SEO assets and static PDF redirection.
- **Preconditions**: Deployment completed on GitHub Pages.
- **Test Steps**:
    1. Send a `GET` request to `/robots.txt`.
    2. Send a `GET` request to `/sitemap.xml`.
    3. Send a `GET` request to `/manifest.json`.
    4. Send a `GET` request to `/redirect/resume.pdf`.
- **Test Data**: Base URL of the deployed application.
- **Expected Result**: Endpoints return `200 OK` (or `301`/`302` for the redirect which then resolves to the PDF file). Valid formats for all static files.
- **Remarks**: Critical for search engine indexing requirements.

- **Test Case ID**: TC_INT_01
- **Title**: Verify Successful Formspree API Submission
- **Description**: Ensure seamless Formspree API interaction when providing valid contact inputs.
- **Preconditions**: A valid Formspree endpoint is configured in the HTML form. No ad-blockers blocking form submissions.
- **Test Steps**:
    1. Navigate to the Contact Section.
    2. Enter a valid name in the Name field.
    3. Enter a valid email in the Email field.
    4. Enter a text message in the Message field.
    5. Click the "Submit" button.
- **Test Data**: Name: Jane Doe; Email: jane.doe@example.com; Message: "Hello, I am interested in your portfolio."
- **Expected Result**: A `POST` request (`application/x-www-form-urlencoded`) is sent to the Formspree API. Assuming a `200 OK`, a seamless inline success message is displayed to the user without a page reload.
- **Remarks**: Validates ADR-003 and Priority Area 1.

- **Test Case ID**: TC_NEG_01
- **Title**: Verify Form Submission Without Required Fields
- **Description**: Validate frontend HTML5 validation handles missing data.
- **Preconditions**: User is on the homepage.
- **Test Steps**:
    1. Scroll to the Contact Section.
    2. Leave Name and Email fields blank.
    3. Click the "Submit" button.
- **Test Data**: Name: [Blank]; Email: [Blank]; Message: "Test message"
- **Expected Result**: The browser prevents form submission using native HTML5 validation. No external `POST` request is sent to Formspree.
- **Remarks**: Validates Zero-JS constraint handling of form integrity.

- **Test Case ID**: TC_EDGE_01
- **Title**: Verify Graceful Degradation on API Rate Limit (429)
- **Description**: Ensure the UI displays fallback contact methods when Formspree monthly limits are exhausted.
- **Preconditions**: The Formspree endpoint is mocked or configured to return a `429 Too Many Requests` status.
- **Test Steps**:
    1. Navigate to the Contact Section.
    2. Fill out all fields with valid data.
    3. Click the "Submit" button to trigger the mocked `429` response.
- **Test Data**: Name: Test User; Email: test@example.com
- **Expected Result**: An inline, visually cohesive error message replaces the form explicitly advising the user to use alternative contact methods (e.g., LinkedIn/mailto links in footer).
- **Remarks**: Addresses High Risk identified in Known Issues.

- **Test Case ID**: TC_EDGE_02
- **Title**: Verify Graceful Degradation on API Server Error (500)
- **Description**: Ensure the UI does not break during a third-party outage.
- **Preconditions**: Formspree endpoint is mocked to return `500 Internal Server Error`.
- **Test Steps**:
    1. Navigate to the Contact Section.
    2. Fill out all form fields.
    3. Click "Submit".
- **Test Data**: Name: Error Form; Email: error@example.com
- **Expected Result**: Same as TC_EDGE_01. An inline error notification gracefully advises the user of the outage and points to fallback methods.
- **Remarks**: Validates Priority Area 1 (Form Submission & Resiliency). 

## 3. Requirements Traceability Matrix

| Requirement ID | Requirement Description | Test Case IDs | Priority |
|---|---|---|---|
| US-001 | Responsive navigation bar and footer | TC_UI_01 | High |
| US-002 | Semantic Hero and About Sections | TC_UI_01 | Medium |
| US-003 | Projects Section with 3+ responsive cards | TC_UI_02 | High |
| US-004 | Working Contact Form without page reload | TC_INT_01, TC_NEG_01 | High |
| US-005 | Web Vitals ($ LCP < 2.5s $, $ CLS < 0.1 $) and WCAG | TC_UI_01 | High |
| HLD-SEO | `/robots.txt`, `/sitemap`, `/redirect/resume.pdf` | TC_API_01 | Medium |
| HLD-DEP | Resiliency for `429` or `500` API errors | TC_EDGE_01, TC_EDGE_02 | High |

## 4. Test Summary
- **Total number of test cases**: 7
- **Breakdown by category**: 2 UI/Functional, 1 API, 1 Integration, 1 Negative, 2 Edge
- **Coverage notes**: Validates core static functionality, non-functional performance formulas, semantic HTML structure, and dependency resiliency limits (Formspree) without invoking out-of-scope backend setups.