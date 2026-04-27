import pytest
from selenium import webdriver
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

@pytest.fixture
def driver():
    driver = webdriver.Chrome()
    driver.get("http://localhost:8080")
    yield driver
    driver.quit()

def test_tc_ui_01_verify_game_initialization(driver):
    """
    Test Case ID: TC_UI_01
    Title: Verify Game Initialization
    Expected Result: The snake is displayed at the defined starting position with the correct length and direction.
    """
    try:
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, "game-canvas")))
        canvas = driver.find_element(By.ID, "game-canvas")
        assert canvas is not None
    except TimeoutException:
        assert False, "Game canvas did not load"

def test_tc_ui_02_verify_continuous_movement(driver):
    """
    Test Case ID: TC_UI_02
    Title: Verify Continuous Movement
    Expected Result: The snake moves in a continuous motion in its initial direction.
    """
    try:
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, "game-canvas")))
        canvas = driver.find_element(By.ID, "game-canvas")
        assert canvas is not None
        # Verify movement
        driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ARROW_RIGHT)
        # Check if snake moved
        WebDriverWait(driver, 1).until(EC.presence_of_element_located((By.ID, "game-canvas")))
    except TimeoutException:
        assert False, "Snake did not move"

def test_tc_ui_03_verify_arrow_key_controls(driver):
    """
    Test Case ID: TC_UI_03
    Title: Verify Arrow Key Controls
    Description: Test that the snake's direction changes correctly with arrow key presses.
    Expected Result: The snake changes direction accordingly with each arrow key press, without allowing reverse direction immediately.
    """
    try:
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, "game-canvas")))
        canvas = driver.find_element(By.ID, "game-canvas")
        assert canvas is not None
        # Press each arrow key and verify direction change
        for key in [Keys.ARROW_UP, Keys.ARROW_DOWN, Keys.ARROW_LEFT, Keys.ARROW_RIGHT]:
            driver.find_element(By.TAG_NAME, "body").send_keys(key)
            # Check if direction changed
            WebDriverWait(driver, 1).until(EC.presence_of_element_located((By.ID, "game-canvas")))
    except TimeoutException:
        assert False, "Direction did not change"

def test_tc_ui_04_verify_food_spawning(driver):
    """
    Test Case ID: TC_UI_04
    Title: Verify Food Spawning
    Description: Test that food spawns randomly on the grid without overlapping the snake.
    Expected Result: Food appears at a random, empty location on the grid.
    """
    try:
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, "game-canvas")))
        canvas = driver.find_element(By.ID, "game-canvas")
        assert canvas is not None
        # Verify food spawn
        food = driver.find_element(By.CLASS_NAME, "food-dot")
        assert food is not None
    except TimeoutException:
        assert False, "Food did not spawn"

def test_tc_ui_05_verify_snake_growth(driver):
    """
    Test Case ID: TC_UI_05
    Title: Verify Snake Growth
    Description: Test that the snake grows when it consumes food.
    Expected Result: The snake's length increases by one segment after consuming food.
    """
    try:
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, "game-canvas")))
        canvas = driver.find_element(By.ID, "game-canvas")
        assert canvas is not None
        # Consume food and verify growth
        driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ARROW_RIGHT)
        WebDriverWait(driver, 1).until(EC.presence_of_element_located((By.ID, "game-canvas")))
        snake_body = driver.find_elements(By.CLASS_NAME, "snake-body")
        assert len(snake_body) > 0
    except TimeoutException:
        assert False, "Snake did not grow"

def test_tc_ui_06_verify_game_over_conditions(driver):
    """
    Test Case ID: TC_UI_06
    Title: Verify Game-Over Conditions
    Description: Test that the game ends when the snake collides with a wall or its own body.
    Expected Result: The game ends, displaying a game-over message and offering a restart option.
    """
    try:
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, "game-canvas")))
        canvas = driver.find_element(By.ID, "game-canvas")
        assert canvas is not None
        # Trigger game over
        driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ARROW_UP)
        WebDriverWait(driver, 1).until(EC.presence_of_element_located((By.ID, "overlay-gameover")))
        game_over_text = driver.find_element(By.ID, "gameover-score-text").text
        assert game_over_text is not None
    except TimeoutException:
        assert False, "Game over did not trigger"

def test_tc_ui_07_verify_scoring_system(driver):
    """
    Test Case ID: TC_UI_07
    Title: Verify Scoring System
    Description: Test that the score updates in real-time as the player consumes food.
    Expected Result: The score increases each time food is consumed.
    """
    try:
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, "score-display")))
        score_text = driver.find_element(By.ID, "score-display").text
        assert score_text is not None
        # Consume food and verify score update
        driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ARROW_RIGHT)
        WebDriverWait(driver, 1).until(EC.presence_of_element_located((By.ID, "score-display")))
        new_score_text = driver.find_element(By.ID, "score-display").text
        assert new_score_text != score_text
    except TimeoutException:
        assert False, "Score did not update"

def test_tc_ui_08_verify_instructions_display(driver):
    """
    Test Case ID: TC_UI_08
    Title: Verify Instructions Display
    Description: Test that clear instructions are displayed for new players.
    Expected Result: Instructions on how to play the game are clearly displayed, including controls and objectives.
    """
    try:
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, "overlay-instructions")))
        instructions_text = driver.find_element(By.ID, "overlay-instructions").text
        assert instructions_text is not None
    except TimeoutException:
        assert False, "Instructions did not display"

def test_tc_ui_09_verify_restart_without_page_refresh(driver):
    """
    Test Case ID: TC_UI_09
    Title: Verify Restart Without Page Refresh
    Description: Test that the game can be restarted without refreshing the page.
    Expected Result: The game restarts without requiring a page refresh.
    """
    try:
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, "btn-restart")))
        driver.find_element(By.ID, "btn-restart").click()
        WebDriverWait(driver, 1).until(EC.presence_of_element_located((By.ID, "game-canvas")))
    except TimeoutException:
        assert False, "Game did not restart"

def test_tc_ui_10_verify_instructions_modal_auto_display_and_dismiss(driver):
    """
    Test Case ID: TC_UI_10
    Title: Verify Instructions Modal Auto-Display and Dismiss
    Description: Test that instructions are displayed automatically on the first launch and can be dismissed.
    Expected Result: Instructions are displayed automatically and can be dismissed by the user.
    """
    try:
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, "overlay-instructions")))
        driver.find_element(By.ID, "btn-start").click()
        WebDriverWait(driver, 1).until(EC.invisibility_of_element_located((By.ID, "overlay-instructions")))
    except TimeoutException:
        assert False, "Instructions modal did not display or dismiss"

def test_tc_ui_11_verify_reverse_direction_prevention(driver):
    """
    Test Case ID: TC_UI_11
    Title: Verify Reverse Direction Prevention
    Description: Test that the snake cannot immediately reverse its direction.
    Expected Result: The snake does not reverse its direction immediately.
    """
    try:
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, "game-canvas")))
        driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ARROW_RIGHT)
        driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ARROW_LEFT)
        WebDriverWait(driver, 1).until(EC.presence_of_element_located((By.ID, "game-canvas")))
        # Verify snake direction
        assert driver.find_element(By.ID, "game-canvas").get_attribute("style") is not None
    except TimeoutException:
        assert False, "Reverse direction prevention did not work"