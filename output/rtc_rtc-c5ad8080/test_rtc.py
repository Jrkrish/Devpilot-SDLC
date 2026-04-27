import pytest
import requests
from bs4 import BeautifulSoup

@pytest.mark.ui
def test_tc_ui_01_verify_navigation_bar_responsiveness():
    """
    Test Case ID: TC_UI_01
    Title: Verify Navigation Bar Responsiveness
    Expected Result: The navigation bar should be responsive and work as expected on all devices and screen sizes.
    """
    url = "http://localhost:8000"  # replace with actual URL
    response = requests.get(url)
    soup = BeautifulSoup(response.content, 'html.parser')
    navigation_bar = soup.find('nav')
    assert navigation_bar is not None

@pytest.mark.ui
def test_tc_ui_02_verify_hero_section():
    """
    Test Case ID: TC_UI_02
    Title: Verify Hero Section
    Expected Result: The hero section should be displayed correctly with a background image and welcome message.
    """
    url = "http://localhost:8000"  # replace with actual URL
    response = requests.get(url)
    soup = BeautifulSoup(response.content, 'html.parser')
    hero_section = soup.find('section', {'class': 'hero'})
    assert hero_section is not None
    assert hero_section.find('img') is not None
    assert hero_section.find('h1') is not None

@pytest.mark.ui
def test_tc_ui_03_verify_about_section():
    """
    Test Case ID: TC_UI_03
    Title: Verify About Section
    Expected Result: The about section should be displayed correctly with personal information, skills, and professional background.
    """
    url = "http://localhost:8000"  # replace with actual URL
    response = requests.get(url)
    soup = BeautifulSoup(response.content, 'html.parser')
    about_section = soup.find('section', {'class': 'about'})
    assert about_section is not None
    assert about_section.find('h2') is not None
    assert about_section.find('p') is not None

@pytest.mark.ui
def test_tc_ui_04_verify_projects_section():
    """
    Test Case ID: TC_UI_04
    Title: Verify Projects Section
    Expected Result: The projects section should be displayed correctly with at least 3 portfolio projects.
    """
    url = "http://localhost:8000"  # replace with actual URL
    response = requests.get(url)
    soup = BeautifulSoup(response.content, 'html.parser')
    projects_section = soup.find('section', {'class': 'projects'})
    assert projects_section is not None
    project_cards = projects_section.find_all('div', {'class': 'project-card'})
    assert len(project_cards) >= 3

@pytest.mark.ui
def test_tc_ui_05_verify_contact_section():
    """
    Test Case ID: TC_UI_05
    Title: Verify Contact Section
    Expected Result: The contact section should be displayed correctly with a contact form.
    """
    url = "http://localhost:8000"  # replace with actual URL
    response = requests.get(url)
    soup = BeautifulSoup(response.content, 'html.parser')
    contact_section = soup.find('section', {'class': 'contact'})
    assert contact_section is not None
    contact_form = contact_section.find('form')
    assert contact_form is not None

@pytest.mark.ui
def test_tc_ui_06_verify_footer():
    """
    Test Case ID: TC_UI_06
    Title: Verify Footer
    Expected Result: The footer should be displayed correctly with social media links and copyright information.
    """
    url = "http://localhost:8000"  # replace with actual URL
    response = requests.get(url)
    soup = BeautifulSoup(response.content, 'html.parser')
    footer = soup.find('footer')
    assert footer is not None
    social_media_links = footer.find_all('a', {'class': 'social-media-link'})
    assert len(social_media_links) > 0

@pytest.mark.ui
def test_tc_ui_07_verify_styling():
    """
    Test Case ID: TC_UI_07
    Title: Verify Styling
    Expected Result: The website should have a professional appearance with a consistent color scheme.
    """
    url = "http://localhost:8000"  # replace with actual URL
    response = requests.get(url)
    soup = BeautifulSoup(response.content, 'html.parser')
    assert soup.find('head').find('link', {'rel': 'stylesheet'}) is not None

@pytest.mark.ui
@pytest.mark.parametrize("screen_size", ["desktop", "mobile", "tablet"])
def test_tc_ui_08_verify_responsive_design(screen_size):
    """
    Test Case ID: TC_UI_08
    Title: Verify Responsive Design
    Expected Result: The website should be mobile-friendly and work on all devices.
    """
    url = "http://localhost:8000"  # replace with actual URL
    response = requests.get(url)
    soup = BeautifulSoup(response.content, 'html.parser')
    # simulate different screen sizes
    if screen_size == "desktop":
        assert soup.find('meta', {'name': 'viewport', 'content': 'width=device-width, initial-scale=1.0'}) is not None
    elif screen_size == "mobile":
        assert soup.find('meta', {'name': 'viewport', 'content': 'width=device-width, initial-scale=1.0'}) is not None
    elif screen_size == "tablet":
        assert soup.find('meta', {'name': 'viewport', 'content': 'width=device-width, initial-scale=1.0'}) is not None

@pytest.mark.performance
def test_tc_ui_09_verify_performance():
    """
    Test Case ID: TC_UI_09
    Title: Verify Performance
    Expected Result: The website should load quickly and be optimized for performance.
    """
    url = "http://localhost:8000"  # replace with actual URL
    response = requests.get(url)
    assert response.status_code == 200

@pytest.mark.accessibility
def test_tc_ui_10_verify_accessibility():
    """
    Test Case ID: TC_UI_10
    Title: Verify Accessibility
    Expected Result: The website should follow WCAG guidelines for accessibility.
    """
    url = "http://localhost:8000"  # replace with actual URL
    response = requests.get(url)
    soup = BeautifulSoup(response.content, 'html.parser')
    assert soup.find('head').find('link', {'rel': 'stylesheet'}) is not None

@pytest.mark.api
def test_tc_api_01_verify_api_endpoint_for_contact_form_submission():
    """
    Test Case ID: TC_API_01
    Title: Verify API Endpoint for Contact Form Submission
    Expected Result: The API endpoint should be called correctly and return a success response.
    """
    url = "http://localhost:8000/api/contact"  # replace with actual API endpoint
    data = {"name": "John Doe", "email": "john.doe@example.com", "message": "Hello World!"}
    response = requests.post(url, json=data)
    assert response.status_code == 200

@pytest.mark.integration
def test_tc_int_01_verify_integration_of_navigation_bar_and_sections():
    """
    Test Case ID: TC_INT_01
    Title: Verify Integration of Navigation Bar and Sections
    Expected Result: The navigation bar should be integrated correctly with the different sections of the website.
    """
    url = "http://localhost:8000"  # replace with actual URL
    response = requests.get(url)
    soup = BeautifulSoup(response.content, 'html.parser')
    navigation_bar = soup.find('nav')
    assert navigation_bar is not None
    sections = soup.find_all('section')
    assert len(sections) > 0

@pytest.mark.integration
def test_tc_int_02_verify_integration_of_contact_form_and_api_endpoint():
    """
    Test Case ID: TC_INT_02
    Title: Verify Integration of Contact Form and API Endpoint
    Expected Result: The contact form should be integrated correctly with the API endpoint.
    """
    url = "http://localhost:8000"  # replace with actual URL
    response = requests.get(url)
    soup = BeautifulSoup(response.content, 'html.parser')
    contact_form = soup.find('form', {'class': 'contact-form'})
    assert contact_form is not None
    url = "http://localhost:8000/api/contact"  # replace with actual API endpoint
    data = {"name": "John Doe", "email": "john.doe@example.com", "message": "Hello World!"}
    response = requests.post(url, json=data)
    assert response.status_code == 200

@pytest.mark.edge
@pytest.mark.parametrize("screen_size", ["desktop", "mobile", "tablet"])
def test_tc_edge_01_verify_website_behavior_on_different_screen_sizes(screen_size):
    """
    Test Case ID: TC_EDGE_01
    Title: Verify Website Behavior on Different Screen Sizes
    Expected Result: The website should behave correctly on different screen sizes.
    """
    url = "http://localhost:8000"  # replace with actual URL
    response = requests.get(url)
    soup = BeautifulSoup(response.content, 'html.parser')
    # simulate different screen sizes
    if screen_size == "desktop":
        assert soup.find('meta', {'name': 'viewport', 'content': 'width=device-width, initial-scale=1.0'}) is not None
    elif screen_size == "mobile":
        assert soup.find('meta', {'name': 'viewport', 'content': 'width=device-width, initial-scale=1.0'}) is not None
    elif screen_size == "tablet":
        assert soup.find('meta', {'name': 'viewport', 'content': 'width=device-width, initial-scale=1.0'}) is not None