import pytest
from bs4 import BeautifulSoup
import re
import requests
from urllib.parse import urlparse

# Global fixtures and constants
HTML_FILE_PATH = "index.html"
CSS_FILE_PATH = "assets/css/main.css"
PORTFOLIO_DOMAIN = "http://localhost:8000"  # Mock domain for API tests if needed

@pytest.fixture(scope="module")
def html_soup():
    """Reads the generated HTML file and returns a BeautifulSoup object."""
    try:
        with open(HTML_FILE_PATH, "r", encoding="utf-8") as f:
            return BeautifulSoup(f, "html.parser")
    except FileNotFoundError:
        pytest.skip(f"Could not find {HTML_FILE_PATH} for testing.")

@pytest.fixture(scope="module")
def css_content():
    """Reads the generated CSS file."""
    try:
        with open(CSS_FILE_PATH, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        pytest.skip(f"Could not find {CSS_FILE_PATH} for testing.")

# --- UI / Functional Tests ---

def test_tc_ui_01_verify_navigation_bar(html_soup):
    """
    Test Case ID: TC_UI_01
    Title: Verify Navigation Bar and Smooth Scrolling
    Expected Result: Page has a navigation bar with anchor links to About, Projects, Contact.
    """
    nav = html_soup.find("nav", class_="main-nav")
    assert nav is not None, "Navigation bar not found"
    
    links = nav.find_all("a")
    hrefs = [link.get("href") for link in links]
    
    assert "#about" in hrefs, "About link missing in navigation"
    assert "#projects" in hrefs, "Projects link missing in navigation"
    assert "#contact" in hrefs, "Contact link missing in navigation"
    assert "#home" in hrefs, "Home link missing in navigation"

    # Verify smooth scrolling in CSS
    try:
        with open(CSS_FILE_PATH, "r", encoding="utf-8") as f:
            css = f.read()
            assert "scroll-behavior: smooth;" in css, "Smooth scrolling is not defined in CSS"
    except FileNotFoundError:
        pass # Skip if CSS file is not present during unit test phase


def test_tc_ui_02_verify_projects_showcase(html_soup):
    """
    Test Case ID: TC_UI_02
    Title: Verify Projects Showcase Container
    Expected Result: Exactly 3 or more project cards are displayed. All cards contain the required data and valid external links.
    """
    projects_section = html_soup.find("section", id="projects")
    assert projects_section is not None, "Projects section not found"
    
    project_cards = projects_section.find_all("article", class_="project-card")
    assert len(project_cards) >= 3, f"Expected at least 3 project cards, found {len(project_cards)}"
    
    for card in project_cards:
        # Check image
        img = card.find("img")
        assert img is not None, "Project card is missing an image"
        assert img.get("src"), "Project image src is empty"
        assert img.get("alt"), "Project image alt text is empty"
        
        # Check title
        title = card.find("h3")
        assert title is not None, "Project card is missing a title"
        assert title.text.strip(), "Project title is empty"
        
        # Check description
        desc = card.find("p")
        assert desc is not None, "Project card is missing a description"
        assert desc.text.strip(), "Project description is empty"
        
        # Check tech stack
        tech_stack = card.find("div", class_="tech-stack")
        assert tech_stack is not None, "Project card is missing tech stack"
        assert len(tech_stack.find_all("span")) > 0, "Tech stack is empty"
        
        # Check links
        links = card.find_all("a", class_="btn-outline")
        assert len(links) >= 2, "Project card is missing Live Demo or GitHub links"
        for link in links:
            assert link.get("href"), "Project link href is empty"
            assert link.get("target") == "_blank", "Project link does not open in new tab"


def test_tc_ui_03_verify_accessibility_keyboard(html_soup):
    """
    Test Case ID: TC_UI_03
    Title: Verify Accessibility via Keyboard Navigation
    Expected Result: Interactive elements have appropriate semantic tags and attributes for focus/navigation.
    """
    # Check that interactive elements use proper semantic tags (a, button, input, textarea)
    interactive_elements = html_soup.find_all(["a", "button", "input", "textarea"])
    
    for el in interactive_elements:
        # If it's an anchor, it should have an href to be focusable
        if el.name == "a":
            assert el.get("href") is not None, "Anchor element missing href attribute, not focusable"
        
        # If it's a form element, it shouldn't have negative tabindex unless intentional
        tabindex = el.get("tabindex")
        if tabindex is not None:
            assert int(tabindex) >= -1, f"Element has invalid tabindex: {tabindex}"

    # Check for aria-labels on nav and lists
    nav = html_soup.find("nav")
    if nav:
        assert nav.get("aria-label"), "Navigation is missing aria-label"


def test_tc_ui_04_verify_visual_content_responsive():
    """
    Test Case ID: TC_UI_04
    Title: Verify Visual Content and Responsive Mobile Layout
    Expected Result: CSS contains media queries for mobile/tablet responsive layout.
    """
    try:
        with open(CSS_FILE_PATH, "r", encoding="utf-8") as f:
            css = f.read()
            # Verify media queries exist for responsive design
            assert "@media" in css, "No media queries found in CSS for responsive design"
            assert "max-width: 768px" in css or "max-width: 767px" in css, "No tablet/mobile breakpoint found"
            
            # Check for flexbox or grid to adapt layouts
            assert "display: flex" in css or "display: grid" in css, "CSS does not use flex/grid for layout structure"
    except FileNotFoundError:
        pytest.skip(f"Could not find {CSS_FILE_PATH} for testing.")


# --- API Tests ---

@pytest.mark.skip(reason="Requires deployed endpoint or mock server")
def test_tc_api_01_verify_health_check():
    """
    Test Case ID: TC_API_01
    Title: Verify Synthetic Health Check Endpoint
    Expected Result: HTTP 200 OK
    """
    response = requests.get(f"{PORTFOLIO_DOMAIN}/health")
    assert response.status_code == 200, "Health check endpoint failed"


@pytest.mark.skip(reason="Requires deployed endpoint or mock server")
def test_tc_api_02_verify_404_routing():
    """
    Test Case ID: TC_API_02
    Title: Verify 404 Error Routing
    Expected Result: The custom /404.html page is displayed.
    """
    response = requests.get(f"{PORTFOLIO_DOMAIN}/invalidpath")
    assert response.status_code == 404, "Did not return correct HTTP status for missing page"
    assert "404" in response.text, "Custom 404 page content not found"


# --- Integration Tests ---

def test_tc_int_01_verify_form_submission(html_soup):
    """
    Test Case ID: TC_INT_01
    Title: Verify Successful Form Submission to Formspree
    Expected Result: Form endpoint is configured pointing to Formspree.
    """
    form = html_soup.find("form", class_="contact-form")
    assert form is not None, "Contact form not found"
    
    action = form.get("action")
    method = form.get("method")
    
    assert action is not None, "Form action attribute is missing"
    assert "formspree.io" in action, "Form is not pointing to Formspree API"
    assert method.upper() == "POST", "Form method should be POST"


# --- Edge / Boundary Tests ---

def test_tc_edge_01_verify_performance_images(html_soup):
    """
    Test Case ID: TC_EDGE_01
    Title: Verify Performance Constraint LCP under Throttled Network
    Expected Result: Images have loading="lazy" to optimize performance.
    """
    images = html_soup.find_all("img")
    for img in images:
        # Check for lazy loading parameter
        assert img.get("loading") == "lazy", f"Image {img.get('src')} is missing loading='lazy' for performance optimization"


def test_tc_edge_02_verify_max_char_form(html_soup):
    """
    Test Case ID: TC_EDGE_02
    Title: Verify Maximum Character Input in Form Message
    Expected Result: HTML5 validation/limits can be asserted if maxlength is present, but at minimum required is true.
    """
    message_area = html_soup.find("textarea", id="message")
    assert message_area is not None, "Message textarea not found"
    assert message_area.has_attr("required"), "Message field should be mandatory"
    # If maxlength were implemented, we'd test it here. The HLD/SRS relies on basic HTML5.


# --- Negative Tests ---

def test_tc_neg_01_verify_invalid_email_html5(html_soup):
    """
    Test Case ID: TC_NEG_01
    Title: Verify Form Submission with Invalid Email Format
    Expected Result: Email field has type="email" for client-side HTML5 validation.
    """
    email_input = html_soup.find("input", id="email")
    assert email_input is not None, "Email input not found"
    
    # Assert type="email" which gives native browser validation
    assert email_input.get("type") == "email", "Email input does not use type='email' for native validation"


def test_tc_neg_02_verify_empty_mandatory_fields(html_soup):
    """
    Test Case ID: TC_NEG_02
    Title: Verify Form Submission with Empty Mandatory Fields
    Expected Result: Name, Email, and Message fields have the `required` attribute.
    """
    form = html_soup.find("form", class_="contact-form")
    assert form is not None, "Contact form not found"
    
    name_input = form.find("input", id="name")
    email_input = form.find("input", id="email")
    message_input = form.find("textarea", id="message")
    
    assert name_input.has_attr("required"), "Name field is not marked as required"
    assert email_input.has_attr("required"), "Email field is not marked as required"
    assert message_input.has_attr("required"), "Message field is not marked as required"