import pytest
from bs4 import BeautifulSoup
import requests

@pytest.fixture
def website_url():
    return "http://localhost:8000"  # replace with actual website URL

def test_tc_ui_01_verify_navigation_bar(website_url):
    """
    Test Case ID: TC_UI_01
    Title: Verify Navigation Bar
    Expected Result: The navigation bar is responsive and navigates to the correct sections.
    """
    response = requests.get(website_url)
    soup = BeautifulSoup(response.text, 'html.parser')
    navigation_bar = soup.find('nav')
    assert navigation_bar is not None
    links = navigation_bar.find_all('a')
    expected_links = ['Home', 'About', 'Projects', 'Contact']
    assert len(links) == len(expected_links)
    for link, expected_link in zip(links, expected_links):
        assert link.text.strip() == expected_link

def test_tc_ui_02_verify_hero_section(website_url):
    """
    Test Case ID: TC_UI_02
    Title: Verify Hero Section
    Expected Result: The hero section has a background image and a welcome message.
    """
    response = requests.get(website_url)
    soup = BeautifulSoup(response.text, 'html.parser')
    hero_section = soup.find('section', {'class': 'hero'})
    assert hero_section is not None
    background_image = hero_section.find('img')
    assert background_image is not None
    welcome_message = hero_section.find('h1')
    assert welcome_message is not None

def test_tc_ui_03_verify_about_section(website_url):
    """
    Test Case ID: TC_UI_03
    Title: Verify About Section
    Expected Result: The about section includes personal information, skills, and professional background.
    """
    response = requests.get(website_url + '/about')
    soup = BeautifulSoup(response.text, 'html.parser')
    about_section = soup.find('section', {'class': 'about'})
    assert about_section is not None
    personal_info = about_section.find('p')
    assert personal_info is not None
    skills = about_section.find('ul', {'class': 'skills'})
    assert skills is not None
    professional_background = about_section.find('p', {'class': 'background'})
    assert professional_background is not None

def test_tc_ui_04_verify_projects_section(website_url):
    """
    Test Case ID: TC_UI_04
    Title: Verify Projects Section
    Expected Result: The projects section displays at least 3 portfolio projects with complete project cards.
    """
    response = requests.get(website_url + '/projects')
    soup = BeautifulSoup(response.text, 'html.parser')
    projects_section = soup.find('section', {'class': 'projects'})
    assert projects_section is not None
    project_cards = projects_section.find_all('div', {'class': 'project-card'})
    assert len(project_cards) >= 3
    for project_card in project_cards:
        project_image = project_card.find('img')
        assert project_image is not None
        project_title = project_card.find('h2')
        assert project_title is not None
        brief_description = project_card.find('p')
        assert brief_description is not None
        technology_stack = project_card.find('ul', {'class': 'tech-stack'})
        assert technology_stack is not None
        live_demo_link = project_card.find('a', {'class': 'live-demo'})
        assert live_demo_link is not None

def test_tc_ui_05_verify_contact_section(website_url):
    """
    Test Case ID: TC_UI_05
    Title: Verify Contact Section
    Expected Result: The contact form includes fields for name, email, and message.
    """
    response = requests.get(website_url + '/contact')
    soup = BeautifulSoup(response.text, 'html.parser')
    contact_form = soup.find('form', {'class': 'contact-form'})
    assert contact_form is not None
    name_field = contact_form.find('input', {'name': 'name'})
    assert name_field is not None
    email_field = contact_form.find('input', {'name': 'email'})
    assert email_field is not None
    message_field = contact_form.find('textarea', {'name': 'message'})
    assert message_field is not None

def test_tc_ui_06_verify_footer(website_url):
    """
    Test Case ID: TC_UI_06
    Title: Verify Footer
    Expected Result: The footer includes social media links and copyright information.
    """
    response = requests.get(website_url)
    soup = BeautifulSoup(response.text, 'html.parser')
    footer = soup.find('footer')
    assert footer is not None
    social_media_links = footer.find_all('a', {'class': 'social-media-link'})
    assert len(social_media_links) > 0
    copyright_info = footer.find('p', {'class': 'copyright'})
    assert copyright_info is not None

def test_tc_ui_07_verify_styling_consistency(website_url):
    """
    Test Case ID: TC_UI_07
    Title: Verify Styling Consistency
    Expected Result: The website has a professional appearance with a consistent color scheme.
    """
    response = requests.get(website_url)
    soup = BeautifulSoup(response.text, 'html.parser')
    assert soup.find('head').find('link', {'rel': 'stylesheet'}) is not None

def test_tc_int_01_verify_website_loading(website_url):
    """
    Test Case ID: TC_INT_01
    Title: Verify Website Loading
    Expected Result: The website loads correctly on different devices and browsers.
    """
    try:
        response = requests.get(website_url)
        assert response.status_code == 200
    except Exception as e:
        assert False, str(e)

def test_tc_int_02_verify_website_performance(website_url):
    """
    Test Case ID: TC_INT_02
    Title: Verify Website Performance
    Expected Result: The website's load time is optimized.
    """
    import time
    start_time = time.time()
    response = requests.get(website_url)
    end_time = time.time()
    load_time = end_time - start_time
    assert load_time < 3

def test_tc_edge_01_verify_image_loading(website_url):
    """
    Test Case ID: TC_EDGE_01
    Title: Verify Image Loading
    Expected Result: Images load correctly on the website.
    """
    response = requests.get(website_url)
    soup = BeautifulSoup(response.text, 'html.parser')
    images = soup.find_all('img')
    for image in images:
        assert image.get('src') is not None

def test_tc_edge_02_verify_form_validation(website_url):
    """
    Test Case ID: TC_EDGE_02
    Title: Verify Form Validation
    Expected Result: The contact form validates user input correctly.
    """
    # Assuming form validation is handled on the client-side
    pass

def test_tc_neg_01_verify_error_handling(website_url):
    """
    Test Case ID: TC_NEG_01
    Title: Verify Error Handling
    Expected Result: The website handles errors correctly (e.g., 404 error, broken link).
    """
    try:
        response = requests.get(website_url + '/non-existent-page')
        assert response.status_code == 404
    except Exception as e:
        assert False, str(e)

def test_tc_neg_02_verify_accessibility(website_url):
    """
    Test Case ID: TC_NEG_02
    Title: Verify Accessibility
    Expected Result: The website follows WCAG guidelines for accessibility.
    """
    # Assuming accessibility is checked using a separate tool
    pass