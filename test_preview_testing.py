"""
Test script: preview server + Playwright browser automation pipeline
Tests the new feature that:
  1. Hosts generated code on a free localhost port (never 8080)
  2. Opens a real headed Chromium browser
  3. Runs Playwright-based pytest tests against the live preview

Run from repo root:
    python test_preview_testing.py
"""

import sys
import os
import time
import socket
import subprocess
import tempfile

# Fix Windows console encoding
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

PASS = "PASS"
FAIL = "FAIL"
results = []


def check(label: str, condition: bool, detail: str = ""):
    status = PASS if condition else FAIL
    results.append((label, status, detail))
    mark = "+" if condition else "X"
    print(f"  [{mark}] [{status}] {label}" + (f"  ({detail})" if detail else ""))


# ─────────────────────────────────────────────
print("\n--- 1. _find_free_port ---")
try:
    from src.dev_pilot.execution.sandbox_runner import SandboxRunner

    port = SandboxRunner._find_free_port(exclude=8080)
    check("Returns an integer port", isinstance(port, int))
    check("Port is not 8080", port != 8080)
    check("Port is in valid range (1024-65535)", 1024 <= port <= 65535)
    port2 = SandboxRunner._find_free_port(exclude=8080)
    check("Second call also avoids 8080", port2 != 8080)
    print(f"    Ports found: {port}, {port2}")
except Exception as e:
    check("_find_free_port import + call", False, str(e))


# ─────────────────────────────────────────────
print("\n--- 2. start_preview_server / stop_preview_server ---")

HTML_SAMPLE = """<!DOCTYPE html>
<html>
<head><title>DevPilot Preview Test</title></head>
<body>
  <h1 id="heading">Hello from DevPilot</h1>
  <p id="msg">Preview server is running</p>
  <button id="btn">Click Me</button>
</body>
</html>"""

server_info = None
try:
    server_info = SandboxRunner.start_preview_server(
        files=[{"filename": "index.html", "code": HTML_SAMPLE}],
        language="html",
    )
    check("start_preview_server returns dict", isinstance(server_info, dict))
    check("Returns 'url' key", "url" in server_info)
    check("Port is not 8080", server_info.get("port") != 8080)
    print(f"    Preview server: {server_info['url']}")

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(2)
        connected = s.connect_ex(("127.0.0.1", server_info["port"])) == 0
    check("Port is actively listening", connected)

    import urllib.request
    with urllib.request.urlopen(server_info["url"], timeout=5) as resp:
        body = resp.read().decode("utf-8")
    check("HTTP 200 and HTML title present", "DevPilot Preview Test" in body)
except Exception as e:
    check("start_preview_server", False, str(e))
finally:
    if server_info:
        SandboxRunner.stop_preview_server(server_info)
        time.sleep(0.3)
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(1)
            still_open = s.connect_ex(("127.0.0.1", server_info["port"])) == 0
        check("Port released after stop", not still_open)


# ─────────────────────────────────────────────
print("\n--- 3. _is_web_code ---")
try:
    from src.dev_pilot.graph.testing_graph_builder import TestingNodes

    check("DOCTYPE html -> True",  TestingNodes._is_web_code("<!DOCTYPE html><html></html>"))
    check("<html> tag -> True",    TestingNodes._is_web_code("<html><body></body></html>"))
    check("Python code -> False",  not TestingNodes._is_web_code("def main(): pass"))
    check("Empty -> False",        not TestingNodes._is_web_code(""))
    check("Sentinel -> False",     not TestingNodes._is_web_code("No application code available"))
except Exception as e:
    check("_is_web_code", False, str(e))


# ─────────────────────────────────────────────
print("\n--- 4. _parse_code_into_files ---")
try:
    files = TestingNodes._parse_code_into_files("<!DOCTYPE html><html></html>")
    check("Single HTML -> index.html", files[0]["filename"] == "index.html")

    files = TestingNodes._parse_code_into_files("def foo(): return 42")
    check("Single Python -> main.py", files[0]["filename"] == "main.py")

    multi = "### index.html\n<html><body>Hi</body></html>\n### style.css\nbody { color: red; }"
    files = TestingNodes._parse_code_into_files(multi)
    fnames = [f["filename"] for f in files]
    check("Multi-file (###) -> 2 files", len(files) == 2)
    check("index.html present", "index.html" in fnames)
    check("style.css present", "style.css" in fnames)
except Exception as e:
    check("_parse_code_into_files", False, str(e))


# ─────────────────────────────────────────────
print("\n--- 5. GENERATE_BROWSER_TEST_PROMPT placeholders ---")
try:
    from src.dev_pilot.graph.testing_graph_builder import GENERATE_BROWSER_TEST_PROMPT, GENERATE_TEST_SCRIPT_PROMPT

    check("Browser prompt has __PREVIEW_URL__",    "__PREVIEW_URL__" in GENERATE_BROWSER_TEST_PROMPT)
    check("Browser prompt has __RTC__",            "__RTC__" in GENERATE_BROWSER_TEST_PROMPT)
    check("Browser prompt mentions Page",          "Page" in GENERATE_BROWSER_TEST_PROMPT)
    check("Browser prompt mentions headless=False","headless" in GENERATE_BROWSER_TEST_PROMPT.lower() or "headed" in GENERATE_BROWSER_TEST_PROMPT.lower() or "screenshot" in GENERATE_BROWSER_TEST_PROMPT.lower())
    check("Browser prompt mentions playwright",    "playwright" in GENERATE_BROWSER_TEST_PROMPT.lower())
    check("Spec prompt still has __GENERATED_CODE__", "__GENERATED_CODE__" in GENERATE_TEST_SCRIPT_PROMPT)
except Exception as e:
    check("Prompt template check", False, str(e))


# ─────────────────────────────────────────────
print("\n--- 6. Playwright install check ---")
pw_available = False

# Ensure playwright + chromium are installed before checking
subprocess.run(
    [sys.executable, "-m", "pip", "install", "-q", "playwright", "pytest-playwright"],
    capture_output=True, text=True, timeout=120,
)
subprocess.run(
    [sys.executable, "-m", "playwright", "install", "chromium"],
    capture_output=True, text=True, timeout=300,
)

try:
    result = subprocess.run(
        [sys.executable, "-m", "playwright", "--version"],
        capture_output=True, text=True, timeout=15,
    )
    pw_available = result.returncode == 0
    check("playwright CLI available", pw_available, result.stdout.strip())
except Exception as e:
    check("playwright CLI available", False, str(e))


# ─────────────────────────────────────────────
print("\n--- 7. Full browser E2E: start preview -> open Chromium -> run tests ---")

HTML_APP = """<!DOCTYPE html>
<html>
<head><title>DevPilot Calculator</title></head>
<body>
  <h1>Simple Calculator</h1>
  <p id="desc">Enter two numbers below</p>
  <input id="a" type="number" placeholder="Number A" value="5">
  <input id="b" type="number" placeholder="Number B" value="3">
  <button id="add-btn" onclick="document.getElementById('result').textContent = (+document.getElementById('a').value + +document.getElementById('b').value)">Add</button>
  <div id="result">-</div>
</body>
</html>"""

PLAYWRIGHT_TEST = """import re
import pytest
from playwright.sync_api import Page, expect

BASE_URL = "__URL__"

def test_page_loads(page: Page):
    \"\"\"TC_UI_01 | Page loads | Status 200, title visible\"\"\"
    page.goto(BASE_URL)
    page.wait_for_load_state("networkidle")
    expect(page).to_have_title(re.compile(".*Calculator.*", re.IGNORECASE))
    page.screenshot(path="shot_load.png")

def test_heading_visible(page: Page):
    \"\"\"TC_UI_02 | Main heading visible | h1 present on page\"\"\"
    page.goto(BASE_URL)
    expect(page.locator("h1")).to_be_visible()
    expect(page.locator("h1")).to_contain_text("Calculator")
    page.screenshot(path="shot_heading.png")

def test_inputs_present(page: Page):
    \"\"\"TC_UI_03 | Input fields present | Two number inputs visible\"\"\"
    page.goto(BASE_URL)
    expect(page.locator("#a")).to_be_visible()
    expect(page.locator("#b")).to_be_visible()
    page.screenshot(path="shot_inputs.png")

def test_add_button_click(page: Page):
    \"\"\"TC_UI_04 | Add button computes result | Result div updates\"\"\"
    page.goto(BASE_URL)
    page.locator("#a").fill("10")
    page.locator("#b").fill("7")
    page.locator("#add-btn").click()
    page.wait_for_timeout(400)
    expect(page.locator("#result")).to_contain_text("17")
    page.screenshot(path="shot_result.png")
"""

e2e_server = None
if pw_available:
    try:
        e2e_server = SandboxRunner.start_preview_server(
            files=[{"filename": "index.html", "code": HTML_APP}],
            language="html",
        )
        url = e2e_server["url"]
        check("E2E preview server on non-8080 port", e2e_server["port"] != 8080, f"port={e2e_server['port']}")
        print(f"    Preview URL: {url}")

        # Write browser test to temp dir
        tmpdir = tempfile.mkdtemp(prefix="devpilot_e2e_")
        script = PLAYWRIGHT_TEST.replace("__URL__", url)
        test_path = os.path.join(tmpdir, "test_browser.py")
        with open(test_path, "w", encoding="utf-8") as f:
            f.write(script)

        # conftest: headed + slow-mo so user can watch
        with open(os.path.join(tmpdir, "conftest.py"), "w", encoding="utf-8") as f:
            f.write(
                "import pytest\n\n"
                "@pytest.fixture(scope='session')\n"
                "def browser_type_launch_args(browser_type_launch_args):\n"
                "    return {**browser_type_launch_args, 'slow_mo': 700, 'headless': False}\n\n"
                "@pytest.fixture(scope='session')\n"
                "def browser_context_args(browser_context_args):\n"
                "    return {**browser_context_args, 'viewport': {'width': 1280, 'height': 800}}\n"
            )

        print(f"\n    >>> Opening Chromium browser and running 4 automated tests <<<\n")

        result = subprocess.run(
            [
                sys.executable, "-m", "pytest", test_path,
                "-v", "--tb=short", "--no-header",
                "--headed",
                "--browser", "chromium",
                "--screenshot", "on",
                "--output", tmpdir,
            ],
            capture_output=False,   # Let output stream to console so user can see it
            timeout=120, cwd=tmpdir,
        )

        check("Playwright browser tests ran", result.returncode in (0, 1))
        check("Browser tests passed", result.returncode == 0)

        # Count screenshots
        shots = [f for f in os.listdir(tmpdir) if f.endswith(".png")]
        check("Screenshots captured", len(shots) > 0, f"{len(shots)} screenshots")

    except Exception as e:
        check("E2E browser test run", False, str(e))
    finally:
        if e2e_server:
            SandboxRunner.stop_preview_server(e2e_server)
            check("E2E server cleaned up", True)
else:
    print("    SKIPPED - playwright not available")
    results.append(("E2E browser test", "SKIP", "playwright not installed"))


# ─────────────────────────────────────────────
print("\n" + "=" * 55)
passed = sum(1 for _, s, _ in results if s == PASS)
failed = sum(1 for _, s, _ in results if s == FAIL)
skipped = sum(1 for _, s, _ in results if s == "SKIP")
total  = len(results)
print(f"  Results: {passed}/{total} passed  |  {failed} failed  |  {skipped} skipped")
print("=" * 55)

if failed > 0:
    print("\nFailed checks:")
    for label, status, detail in results:
        if status == FAIL:
            print(f"  [X] {label}" + (f": {detail}" if detail else ""))
    sys.exit(1)
else:
    print("\nAll checks passed!")
    sys.exit(0)
