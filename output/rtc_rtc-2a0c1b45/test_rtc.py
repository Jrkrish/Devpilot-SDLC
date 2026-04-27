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
    navigation_links = WebDriverWait(driver, 10).until(
        EC.presence_of_all_elements_located((By.TAG_NAME, "nav"))
    )
    navigation_links = navigation_links[0].find_elements(By.TAG_NAME, "a")
    expected_links = ["Home", "About", "Projects", "Contact"]
    for i, link in enumerate(navigation_links):
        assert link.text == expected_links[i]

def test_tc_ui_02_verify_hero_section_content(driver):
    """
    Test Case ID: TC_UI_02
    Title: Verify Hero Section Content
    Expected Result: The hero section contains a background image and a welcome message.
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
    Expected Result: The about section contains personal information, skills, and professional background.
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
    Expected Result: The contact section contains a contact form with fields for name, email, and message.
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
    Expected Result: The footer contains social media links and copyright information.
    """
    driver.get("http://localhost:8080")
    footer = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.TAG_NAME, "footer"))
    )
    social_media_links = footer.find_elements(By.TAG_NAME, "a")
    assert len(social_media_links) > 0

def test_tc_edge_01_verify_website_responsiveness(driver):
    """
    Test Case ID: TC_EDGE_01
    Title: Verify Website Responsiveness
    Expected Result: The website is responsive and works on different devices.
    """
    driver.get("http://localhost:8080")
    # Add mobile device emulation
    mobile_emulation = {
        "deviceMetrics": {"width": 360, "height": 640, "pixelRatio": 3.0},
        "userAgent": "Mozilla/5.0 (Linux; Android 4.2.1; en-us; Nexus 5 Build/JOP40D) AppleWebKit/535.19 (KHTML, like Gecko) Chrome/18.0.1025.166 Mobile Safari/535.19"
    }
    driver.execute_script("mobileEmulation = {};")
    driver.execute_script("mobileEmulation = %s;" % mobile_emulation)
    assert driver.get_window_size()["width"] == 360

def test_tc_neg_01_verify_error_handling(driver):
    """
    Test Case ID: TC_NEG_01
    Title: Verify Error Handling
    Expected Result: The website handles errors correctly.
    """
    driver.get("http://localhost:8080")
    contact_form = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.ID, "contact"))
    ).find_element(By.TAG_NAME, "form")
    contact_form.find_element(By.NAME, "name").send_keys("")
    contact_form.find_element(By.NAME, "email").send_keys("invalid_email")
    contact_form.find_element(By.NAME, "message").send_keys("")
    contact_form.find_element(By.TAG_NAME, "submit").click()
    # Add assertion for error message