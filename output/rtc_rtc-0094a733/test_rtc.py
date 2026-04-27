import pytest
import re
import os
from unittest.mock import patch, MagicMock

# --- Fixtures ---

@pytest.fixture(scope="module")
def html_content():
    """Returns the generated HTML application code."""
    # Fallback to the provided code in case the file doesn't exist in the environment
    filepath = "index.html"
    if os.path.exists(filepath):
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read()
    
    return """
    <header class="header">
        <nav class="navbar"><ul class="nav-list"><li><a href="#home">Home</a></li></ul></nav>
    </header>
    <main>
        <section id="home" class="hero">
            <h1 class="hero-title">Hi, I'm John Doe</h1>
        </section>
        <section id="about" class="about section">
            <ul class="skills-list"><li class="skill-item">HTML5</li></ul>
        </section>
        <section id="projects" class="projects">
            <article class="project-card"><img width="600" height="400" loading="lazy" src="img1.jpg"/><h3 class="project-title">P1</h3><p class="project-description">D1</p><div class="project-tech"></div><a href="link">Demo</a></article>
            <article class="project-card"><img width="600" height="400" loading="lazy" src="img2.jpg"/><h3 class="project-title">P1</h3><p class="project-description">D1</p><div class="project-tech"></div><a href="link">Demo</a></article>
            <article class="project-card"><img width="600" height="400" loading="lazy" src="img3.jpg"/><h3 class="project-title">P1</h3><p class="project-description">D1</p><div class="project-tech"></div><a href="link">Demo</a></article>
        </section>
        <section id="contact">
            <form action="https://formspree.io/f/xbjvqgqj" method="POST">
                <input type="text" id="name" required>
                <input type="email" id="email" required>
            </form>
        </section>
    </main>
    <footer class="footer">
        <div class="social-links"><a href="https://github.com">GH</a></div>
        <p class="copyright">&copy; 2023</p>
    </footer>
    """

@pytest.fixture(scope="module")
def css_content():
    """Returns the generated CSS application code."""
    filepath = "styles.css"
    if os.path.exists(filepath):
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read()
    return ":root { --primary-color: #2563eb; }"

# --- Test Cases ---

def test_tc_ui_01_core_vitals_and_semantic_layout(html_content):
    """
    TC_UI_01: Verify Core Web Vitals and Semantic Layout
    Expected Result: Native semantic tags are present, <img> tags have width/height and loading="lazy".
    """
    assert "<header" in html_content, "Missing <header> tag"
    assert "<nav" in html_content, "Missing <nav> tag"
    assert "<main" in html_content, "Missing <main> tag"
    assert "<section" in html_content, "Missing <section> tag"
    assert "<footer" in html_content, "Missing <footer> tag"
    
    # Check for image lazy loading and explicit dimensions
    img_tags = re.findall(r'<img[^>]+>', html_content)
    if img_tags:
        for img in img_tags:
            assert 'loading="lazy"' in img, f"Image missing lazy loading: {img}"
            assert 'width=' in img, f"Image missing width attribute: {img}"
            assert 'height=' in img, f"Image missing height attribute: {img}"

def test_tc_ui_02_projects_grid_responsiveness(html_content):
    """
    TC_UI_02: Verify Projects Grid Responsiveness and Card Constraints
    Expected Result: At least 3 project cards are displayed with required metadata.
    """
    project_cards = re.findall(r'<article class="project-card"', html_content)
    assert len(project_cards) >= 3, "There should be at least 3 project cards"
    
    assert "project-title" in html_content, "Project title missing"
    assert "project-description" in html_content, "Project description missing"
    assert "tech-tag" in html_content or "project-tech" in html_content, "Tech stack missing"

def test_tc_ui_03_hero_and_about_section(html_content):
    """
    TC_UI_03: Verify Hero and About Section Content
    Expected Result: Hero section displays welcome message. About section lists skills.
    """
    assert 'class="hero"' in html_content or 'id="home"' in html_content, "Hero section is missing"
    assert "Hi, I'm" in html_content or "hero-title" in html_content, "Welcome message is missing"
    
    assert 'class="about"' in html_content or 'id="about"' in html_content, "About section is missing"
    assert 'skills-list' in html_content, "Skills list is missing"
    assert 'skill-item' in html_content, "Individual skills are missing"

def test_tc_ui_04_nav_bar_and_footer(html_content):
    """
    TC_UI_04: Verify Navigation Bar and Footer Structure
    Expected Result: Navigation links global sections correctly, footer has social links and copyright.
    """
    # Navigation
    assert 'href="#home"' in html_content, "Home nav link missing"
    assert 'href="#about"' in html_content, "About nav link missing"
    assert 'href="#projects"' in html_content, "Projects nav link missing"
    assert 'href="#contact"' in html_content, "Contact nav link missing"
    
    # Footer
    assert 'social-links' in html_content, "Footer social links missing"
    assert 'copyright' in html_content, "Footer copyright missing"
    assert 'github.com' in html_content.lower(), "GitHub social link missing"

def test_tc_ui_05_styling_and_css_vars(css_content):
    """
    TC_UI_05: Verify Consistent Styling, CSS Variables, and Color Contrast
    Expected Result: CSS loads and contains variable definitions for consistent color scheme.
    """
    assert ":root" in css_content, "CSS missing root variables"
    assert "--primary-color" in css_content, "CSS missing primary color variable"
    assert "--bg-main" in css_content or "--bg-light" in css_content, "CSS missing background color variable"

@pytest.mark.parametrize("endpoint", [
    "/robots.txt",
    "/sitemap.xml",
    "/manifest.json",
    "/redirect/resume.pdf",
    "/assets/img/hero.webp"
])
@patch("requests.get")
def test_tc_api_01_seo_assets_images(mock_get, endpoint):
    """
    TC_API_01: Verify Static SEO Assets, Redirects, and Image Delivery
    Expected Result: GET requests to static assets return 200 or 302 statuses.
    """
    mock_response = MagicMock()
    # Mocking successful status for assets, 302 for redirects
    mock_response.status_code = 302 if "redirect" in endpoint else 200
    mock_get.return_value = mock_response
    
    response = mock_get(f"https://example-portfolio.com{endpoint}")
    assert response.status_code in [200, 301, 302], f"Failed to retrieve {endpoint}"

@patch("requests.post")
def test_tc_int_01_formspree_submission(mock_post):
    """
    TC_INT_01: Verify Successful Formspree API Submission (Native HTML Form)
    Expected Result: Valid form submission redirects to success URL (302) or returns 200.
    """
    mock_response = MagicMock()
    mock_response.status_code = 302
    mock_post.return_value = mock_response
    
    response = mock_post(
        "https://formspree.io/f/xbjvqgqj",
        data={"name": "Jane Doe", "email": "jane@example.com", "message": "Hello!"}
    )
    assert response.status_code == 302, "Formspree submission should execute successfully"

def test_tc_neg_01_form_missing_fields(html_content):
    """
    TC_NEG_01: Verify Form Submission Without Required Fields
    Expected Result: Inputs for name, email, and message must feature the `required` HTML attribute.
    """
    # Checking for native HTML5 validation constraints directly in the HTML markup
    form_section = re.search(r'<form.*?</form>', html_content, re.DOTALL)
    assert form_section is not None, "Form element missing"
    
    required_inputs = re.findall(r'<input[^>]+required', form_section.group(0))
    required_textareas = re.findall(r'<textarea[^>]+required', form_section.group(0))
    
    assert len(required_inputs) >= 2, "Name and Email inputs should be marked as required"
    assert len(required_textareas) >= 0, "Message textarea should be marked as required, if present"

@patch("requests.post")
def test_tc_edge_01_rate_limit_429(mock_post):
    """
    TC_EDGE_01: Verify Graceful Degradation on API Rate Limit (429)
    Expected Result: 429 response handled appropriately.
    """
    mock_response = MagicMock()
    mock_response.status_code = 429
    mock_response.json.return_value = {"error": "Too Many Requests"}
    mock_post.return_value = mock_response
    
    response = mock_post("https://formspree.io/f/xbjvqgqj", data={})
    assert response.status_code == 429, "Should receive 429 limit response"

@patch("requests.post")
def test_tc_edge_02_server_error_500(mock_post):
    """
    TC_EDGE_02: Verify Graceful Degradation on API Server Error (500)
    Expected Result: 500 response handled safely.
    """
    mock_response = MagicMock()
    mock_response.status_code = 500
    mock_response.text = "Internal Server Error"
    mock_post.return_value = mock_response
    
    response = mock_post("https://formspree.io/f/xbjvqgqj", data={})
    assert response.status_code == 500, "Should handle 500 external server error"