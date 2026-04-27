# Regression Test Cases Document

## 1. Test Objective & Scope
- **Purpose**: Verify the structural integrity, visual regression, functional integration, content validation, and performance of the Personal Portfolio website following recent updates, including visual styling and zero-JS form submissions.
- **In-Scope**: Cross-browser UI rendering, CSS Grid/Flexbox responsiveness, Core Web Vitals ($ LCP < 2.5s $, $ FID < 100ms $, $ CLS < 0.1 $), WCAG AA accessibility, standardized typography and styling, Formspree API integration (status 200, 302, 429, 500) via native HTML redirection, static asset delivery (`/assets/img/*`), and structural content validation.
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
- **Title**: Verify Projects Grid Responsiveness and Card Constraints
- **Description**: Validate that the CSS Grid constraint behaves correctly across viewports natively, and project cards contain all required structural metadata.
- **Preconditions**: Site is accessible in a modern desktop browser.
- **Test Steps**:
    1. Navigate to the Projects section.
    2. Verify at least 3 project cards are displayed with WebP/SVG thumbnails.
    3. Verify each project card contains: a project image/thumbnail, project title, brief description, technology stack used, and functional links to a live demo or GitHub repository.
    4. Resize the viewport from Desktop (e.g., 1440px) down to Mobile (e.g., 375px).
    5. Verify that the grid collapses into a single column on mobile without overlapping.
- **Test Data**: Desktop width: 1440px; Mobile width: 375px.
- **Expected Result**: Native Flexbox/Grid applies smoothly without horizontal scrolling. Every project card accurately displays all mandatory metadata elements natively.
- **Remarks**: Validates ADR-002 constraints and US-003.

- **Test Case ID**: TC_UI_03
- **Title**: Verify Hero and About Section Content
- **Description**: Ensure the Hero and About sections render the mandatory visual and textual content elements.
- **Preconditions**: User is on the homepage.
- **Test Steps**:
    1. Navigate to the Hero section.
    2. Verify the presence of a background image and a welcome message.
    3. Scroll down to the About section.
    4. Verify the presence of personal information, a list of skills, and professional background text.
- **Test Data**: None 
- **Expected Result**: The Hero section displays an engaging background image and welcome text. The About section explicitly lists developer skills and background information seamlessly.
- **Remarks**: Direct validation of US-002.

- **Test Case ID**: TC_UI_04
- **Title**: Verify Navigation Bar and Footer Structure
- **Description**: Validate that global navigation links route correctly and the footer contains mandatory social and legal data.
- **Preconditions**: User is on the homepage.
- **Test Steps**:
    1. Inspect the Navigation bar.
    2. Click links for Home, About, Projects, and Contact, verifying correct anchor scrolling or routing.
    3. Scroll to the bottom of the page to view the Footer.
    4. Verify the presence of explicit social media links (e.g., LinkedIn, GitHub) and copyright information.
- **Test Data**: None
- **Expected Result**: The navigation bar successfully responds and links to the correct sections natively. The footer strictly contains working external social links and accurate copyright text.
- **Remarks**: Direct validation of US-001.

- **Test Case ID**: TC_UI_05
- **Title**: Verify Consistent Styling, CSS Variables, and Color Contrast
- **Description**: Validate that the external stylesheet (`/styles.css`) loads correctly, a consistent CSS variable-based color scheme is applied, and foreground/background contrast complies with WCAG standards.
- **Preconditions**: User is on the homepage.
- **Test Steps**:
    1. Verify the `GET` request for `/styles.css` succeeds (`200 OK`).
    2. Inspect the computed CSS styles for the presence of inherited CSS variables (e.g., `--primary-color`).
    3. Run a WCAG color contrast validation tool across the Hero, About, Projects, and Footer sections.
- **Test Data**: None
- **Expected Result**: `/styles.css` successfully loads. The page visually matches the configured global color scheme. Contrast ratios mathematically exceed $ 4.5:1 $ for normal text and $ 3:1 $ for large text.
- **Remarks**: Validates SRS Styling requirement and addresses previous review mismatch.

- **Test Case ID**: TC_API_01
- **Title**: Verify Static SEO Assets, Redirects, and Image Delivery
- **Description**: Test the availability of mandatory SEO assets, static PDF redirection, and critical image delivery endpoints.
- **Preconditions**: Deployment completed on GitHub Pages.
- **Test Steps**:
    1. Send a `GET` request to `/robots.txt`.
    2. Send a `GET` request to `/sitemap.xml`.
    3. Send a `GET` request to `/manifest.json`.
    4. Send a `GET` request to `/redirect/resume.pdf`.
    5. Send a `GET` request to `/assets/img/` for a known image (e.g., hero background or project thumbnail).
- **Test Data**: Base URL of the deployed application.
- **Expected Result**: Endpoints return `200 OK` (or `301`/`302` for the redirect which then resolves to the PDF file). Image files return `200 OK` with appropriate `image/webp` or `image/svg+xml` headers. Valid formats for all static files.
- **Remarks**: Critical for search engine indexing requirements and HLD asset delivery paths.

- **Test Case ID**: TC_INT_01
- **Title**: Verify Successful Formspree API Submission (Native HTML Form)
- **Description**: Ensure seamless Formspree API interaction when providing valid contact inputs via baseline native HTML form submission (zero-JS constraint).
- **Preconditions**: A valid Formspree endpoint is configured in the HTML form. No ad-blockers blocking form submissions.
- **Test Steps**:
    1. Navigate to the Contact Section.
    2. Enter a valid name in the Name field.
    3. Enter a valid email in the Email field.
    4. Enter a text message in the Message field.
    5. Click the "Submit" button.
- **Test Data**: Name: Jane Doe; Email: jane.doe@example.com; Message: "Hello, I am interested in your portfolio."
- **Expected Result**: A `POST` request (`application/x-www-form-urlencoded`) is sent to the Formspree API. The browser performs a standard HTTP `302` redirect to the Formspree success page or a designated custom success URL, natively adhering to zero-JS baseline behavior.
- **Remarks**: Validates ADR-003, Priority Area 1, and aligns with HLD Section 5.3 baseline form behavior.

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
- **Expected Result**: An inline, visually cohesive error message gracefully advises the user to use alternative contact methods (e.g., LinkedIn/mailto links in footer), preserving UI state.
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
| US-001 | Responsive navigation bar and footer elements | TC_UI_01, TC_UI_04 | High |
| US-002 | Semantic Hero and About Sections structural content | TC_UI_01, TC_UI_03 | Medium |
| US-003 | Projects Section with 3+ responsive cards & metadata | TC_UI_02 | High |
| US-004 | Working Contact Form via baseline HTML submission | TC_INT_01, TC_NEG_01 | High |
| US-005 | Web Vitals ($ LCP < 2.5s $, $ CLS < 0.1 $), WCAG, Styling | TC_UI_01, TC_UI_05 | High |
| HLD-SEO | `/robots.txt`, `/sitemap`, `/redirect/resume.pdf`, `/assets/img/*` | TC_API_01 | Medium |
| HLD-DEP | Resiliency for `429` or `500` API errors | TC_EDGE_01, TC_EDGE_02 | High |

## 4. Test Summary
- **Total number of test cases**: 10
- **Breakdown by category**: 5 UI/Functional, 1 API, 1 Integration, 1 Negative, 2 Edge
- **Coverage notes**: Validates core static functionality, visual styling constraints (CSS structure, coloring, contrast), non-functional performance formulas, semantic HTML structure, native zero-JS form submissions mimicking actual HLD architecture, critical endpoint delivery including SEO and images, and dependency resiliency limits (Formspree). Addresses 100% of review mismatch items.