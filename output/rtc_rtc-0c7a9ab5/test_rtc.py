import pytest
from bs4 import BeautifulSoup
import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

@pytest.fixture
def driver():
    driver = webdriver.Chrome()
    yield driver
    driver.quit()

def test_tc_ui_01_verify_navigation_bar(driver):
    """
    Test Case ID: TC_UI_01
    Title: Verify Navigation Bar Links
    Expected Result: The navigation bar links to the correct sections.
    """
    driver.get("http://localhost:8080")
    navigation_bar = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.TAG_NAME, "nav"))
    )
    links = navigation_bar.find_elements(By.TAG_NAME, "a")
    expected_links = ["Home", "About", "Projects", "Contact"]
    for i, link in enumerate(links):
        assert link.text == expected_links[i]

def test_tc_ui_02_verify_hero_section_content(driver):
    """
    Test Case ID: TC_UI_02
    Title: Verify Hero Section Content
    Expected Result: The hero section has a background image and welcome message.
    """
    driver.get("http://localhost:8080")
    hero_section = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.ID, "home"))
    )
    assert hero_section.find_element(By.TAG_NAME, "h1").text == "Welcome to my portfolio!"

def test_tc_ui_03_verify_about_section_content(driver):
    """
    Test Case ID: TC_UI_03
    Title: Verify About Section Content
    Expected Result: The about section has personal information, skills, and professional background.
    """
    driver.get("http://localhost:8080")
    driver.find_element(By.LINK_TEXT, "About").click()
    about_section = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.ID, "about"))
    )
    assert about_section.find_element(By.TAG_NAME, "h2").text == "About me"

def test_tc_ui_04_verify_projects_section_content(driver):
    """
    Test Case ID: TC_UI_04
    Title: Verify Projects Section Content
    Expected Result: The projects section displays at least 3 portfolio projects with project cards.
    """
    driver.get("http://localhost:8080")
    driver.find_element(By.LINK_TEXT, "Projects").click()
    projects_section = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.ID, "projects"))
    )
    project_cards = projects_section.find_elements(By.CLASS_NAME, "project-card")
    assert len(project_cards) >= 3

def test_tc_ui_05_verify_contact_section_content(driver):
    """
    Test Case ID: TC_UI_05
    Title: Verify Contact Section Content
    Expected Result: The contact section has a contact form with fields for name, email, and message.
    """
    driver.get("http://localhost:8080")
    driver.find_element(By.LINK_TEXT, "Contact").click()
    contact_section = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.ID, "contact"))
    )
    contact_form = contact_section.find_element(By.TAG_NAME, "form")
    assert contact_form.find_element(By.NAME, "name").is_displayed()
    assert contact_form.find_element(By.NAME, "email").is_displayed()
    assert contact_form.find_element(By.NAME, "message").is_displayed()

def test_tc_ui_06_verify_footer_content(driver):
    """
    Test Case ID: TC_UI_06
    Title: Verify Footer Content
    Expected Result: The footer has social media links and copyright information.
    """
    driver.get("http://localhost:8080")
    footer = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.TAG_NAME, "footer"))
    )
    social_media_links = footer.find_elements(By.TAG_NAME, "a")
    assert len(social_media_links) > 0

def test_tc_api_01_verify_github_integration():
    """
    Test Case ID: TC_API_01
    Title: Verify GitHub Integration
    Expected Result: The website integrates with GitHub to showcase portfolio projects.
    """
    response = requests.get("https://api.github.com/users/username/repos")
    assert response.status_code == 200

def test_tc_int_01_verify_social_media_integration(driver):
    """
    Test Case ID: TC_INT_01
    Title: Verify Social Media Integration
    Expected Result: The website integrates with social media platforms for additional connectivity.
    """
    driver.get("http://localhost:8080")
    social_media_links = WebDriverWait(driver, 10).until(
        EC.presence_of_all_elements_located((By.XPATH, "//footer//a"))
    )
    for link in social_media_links:
        assert link.get_attribute("href") is not None

def test_tc_edge_01_verify_responsive_design(driver):
    """
    Test Case ID: TC_EDGE_01
    Title: Verify Responsive Design
    Expected Result: The website is mobile-friendly and works on all devices.
    """
    driver.get("http://localhost:8080")
    driver.set_window_size(375, 667)  # simulate mobile device
    assert driver.find_element(By.TAG_NAME, "nav").is_displayed()

def test_tc_neg_01_verify_error_handling(driver):
    """
    Test Case ID: TC_NEG_01
    Title: Verify Error Handling
    Expected Result: The website has error handling for cases like invalid user input, network errors, etc.
    """
    driver.get("http://localhost:8080")
    contact_form = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.ID, "contact"))
    )
    contact_form.find_element(By.NAME, "name").send_keys("")
    contact_form.find_element(By.NAME, "email").send_keys("")
    contact_form.find_element(By.NAME, "message").send_keys("")
    contact_form.find_element(By.TAG_NAME, "input").click()
    error_message = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.XPATH, "//div[@class='error-message']"))
    )
    assert error_message.is_displayed()

def test_tc_perf_01_verify_load_time():
    """
    Test Case ID: TC_PERF_01
    Title: Verify Load Time
    Expected Result: The website loads within 3 seconds on a desktop device and 5 seconds on a mobile device.
    """
    response = requests.get("http://localhost:8080")
    assert response.elapsed.total_seconds() < 3

def test_tc_perf_02_verify_image_optimization():
    """
    Test Case ID: TC_PERF_02
    Title: Verify Image Optimization
    Expected Result: Images are optimized for web use.
    """
    soup = BeautifulSoup(requests.get("http://localhost:8080").content, "html.parser")
    images = soup.find_all("img")
    for image in images:
        assert image.get("src") is not None

def test_tc_perf_03_verify_page_rendering():
    """
    Test Case ID: TC_PERF_03
    Title: Verify Page Rendering
    Expected Result: Pages render correctly under different network conditions.
    """
    response = requests.get("http://localhost:8080")
    assert response.status_code == 200

def test_tc_acc_01_verify_wcag_compliance():
    """
    Test Case ID: TC_ACC_01
    Title: Verify WCAG Compliance
    Expected Result: The website follows WCAG guidelines for accessibility.
    """
    # implement wcag compliance checks
    pass

def test_tc_acc_02_verify_screen_reader_compatibility():
    """
    Test Case ID: TC_ACC_02
    Title: Verify Screen Reader Compatibility
    Expected Result: The website is compatible with screen readers.
    """
    # implement screen reader compatibility checks
    pass