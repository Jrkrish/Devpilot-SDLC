"""
Test suite for Docker-first sandbox execution engine.

Tests:
  1. requirements.txt bug fix (no empty strings/"")
  2. Python import extraction
  3. Python execution (local fallback when Docker unavailable)
  4. JavaScript execution
  5. Web/HTML preview
  6. Browser JS detection
  7. Go execution
  8. Docker readiness check
"""

import asyncio
import os
import sys
import tempfile

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from dev_pilot.execution.sandbox_runner import SandboxRunner


def run(coro):
    """Helper to run async coroutines."""
    return asyncio.get_event_loop().run_until_complete(coro)


# ==================================================================
# 1. requirements.txt bug fix — no empty strings
# ==================================================================
def test_requirements_no_empty_strings():
    """The '""' bug: _auto_generate_requirements must never write empty package names."""
    runner = SandboxRunner("test_req_bug")
    sandbox = tempfile.mkdtemp(prefix="test_req_bug_")

    files = [
        {"filename": "main.py", "code": """
import pygame
import sys
import os
import requests
from datetime import datetime

print("hello")
"""},
    ]

    runner._auto_generate_requirements(sandbox, files)

    req_path = os.path.join(sandbox, "requirements.txt")
    assert os.path.exists(req_path), "requirements.txt should be generated"

    with open(req_path, "r") as f:
        content = f.read()
        lines = [l.strip() for l in content.strip().split("\n") if l.strip()]

    print(f"  Generated requirements.txt:\n    {lines}")

    # Must not have empties, '""', or stdlib modules
    for line in lines:
        assert line != "", "Empty line in requirements.txt"
        assert line != '""', "'\"\"' found in requirements.txt — BUG"
        assert line not in ("sys", "os", "datetime"), f"stdlib '{line}' leaked into requirements.txt"

    # Must have the actual third-party packages
    assert "pygame" in lines, "pygame should be in requirements.txt"
    assert "requests" in lines, "requests should be in requirements.txt"

    print("  ✓ requirements.txt bug fix verified — no empty strings")
    import shutil
    shutil.rmtree(sandbox, ignore_errors=True)


# ==================================================================
# 2. Python import extraction
# ==================================================================
def test_extract_imports():
    """Verify _extract_imports extracts correct module names."""
    code = """
import os
import sys
import pygame
import numpy as np
from flask import Flask
from datetime import datetime
from PIL import Image
from . import local_module
"""
    imports = SandboxRunner._extract_imports(code)
    print(f"  Extracted: {imports}")

    assert "pygame" in imports
    assert "numpy" in imports
    assert "flask" in imports
    assert "PIL" in imports
    assert "os" in imports
    assert "sys" in imports
    # Relative imports should be excluded
    assert "" not in imports
    print("  ✓ Import extraction correct")


# ==================================================================
# 3. Python execution (will use local or Piston fallback)
# ==================================================================
def test_python_stdlib_execution():
    """Run a simple Python script with only stdlib."""
    runner = SandboxRunner("test_py_stdlib")
    files = [
        {"filename": "main.py", "code": """
import math
import json
result = {"pi": round(math.pi, 4), "e": round(math.e, 4)}
print(json.dumps(result))
"""},
    ]

    result = run(runner.execute(files, "python", "main.py"))
    print(f"  Status: {result['execution_status']}")
    print(f"  Type: {result.get('execution_type', 'unknown')}")
    print(f"  Stdout: {result['logs']['stdout'][:200]}")

    assert result["execution_status"] == "success", f"Failed: {result['logs']['stderr']}"
    assert "3.1416" in result["logs"]["stdout"]
    print("  ✓ Python stdlib execution works")


# ==================================================================
# 4. Web/HTML preview
# ==================================================================
def test_web_preview():
    """HTML file should produce inline preview without execution."""
    runner = SandboxRunner("test_web")
    files = [
        {"filename": "index.html", "code": """<!DOCTYPE html>
<html><head><title>Test</title></head>
<body><h1>Hello DevPilot</h1></body></html>"""},
    ]

    result = run(runner.execute(files, "html", "index.html"))
    print(f"  Status: {result['execution_status']}")
    print(f"  Type: {result.get('execution_type', 'unknown')}")
    print(f"  Preview size: {len(result['preview']['content'])} bytes")

    assert result["execution_status"] == "success"
    assert result["preview"]["type"] == "html"
    assert "Hello DevPilot" in result["preview"]["content"]
    assert result["execution_type"] == "web"
    print("  ✓ Web preview works")


# ==================================================================
# 5. Browser JS detection
# ==================================================================
def test_browser_js_detection():
    """JS with DOM APIs should be detected as browser code."""
    browser_files = [
        {"filename": "game.js", "code": "const canvas = document.getElementById('c'); const ctx = canvas.getContext('2d');"},
    ]
    node_files = [
        {"filename": "server.js", "code": "const http = require('http'); http.createServer().listen(3000);"},
    ]

    assert SandboxRunner._is_browser_js(browser_files) is True
    assert SandboxRunner._is_browser_js(node_files) is False
    print("  ✓ Browser JS detection correct")


# ==================================================================
# 6. Browser JS → HTML wrapping
# ==================================================================
def test_browser_js_wraps_to_html():
    """Browser JS should auto-wrap into HTML preview."""
    runner = SandboxRunner("test_browser_wrap")
    files = [
        {"filename": "game.js", "code": """
const canvas = document.getElementById('gameCanvas');
const ctx = canvas.getContext('2d');
ctx.fillStyle = 'red';
ctx.fillRect(10, 10, 100, 100);
"""},
    ]

    result = run(runner.execute(files, "javascript", "game.js"))
    print(f"  Status: {result['execution_status']}")
    print(f"  Type: {result.get('execution_type', 'unknown')}")

    assert result["execution_status"] == "success"
    assert result["preview"]["type"] == "html"
    # After inlining, the JS source is embedded directly (not as <script src="">)
    assert "getContext" in result["preview"]["content"], "Inlined JS should contain the game code"
    print("  ✓ Browser JS wraps to HTML preview")


# ==================================================================
# 7. Docker readiness check
# ==================================================================
def test_docker_readiness():
    """Docker check should return boolean without crashing."""
    SandboxRunner.reset_docker_cache()
    is_ready = run(SandboxRunner._is_docker_ready())
    print(f"  Docker ready: {is_ready}")
    assert isinstance(is_ready, bool)
    print("  ✓ Docker readiness check works (no crash)")


# ==================================================================
# 8. Go execution (cloud or local fallback)
# ==================================================================
def test_go_execution():
    """Simple Go program should execute via available backend."""
    runner = SandboxRunner("test_go")
    files = [
        {"filename": "main.go", "code": """package main

import "fmt"

func main() {
    fmt.Println("Hello from Go!")
}
"""},
    ]

    result = run(runner.execute(files, "go", "main.go"))
    print(f"  Status: {result['execution_status']}")
    print(f"  Type: {result.get('execution_type', 'unknown')}")
    print(f"  Stdout: {result['logs']['stdout'][:200]}")

    # Don't assert success since Go/Docker may not be available
    if result["execution_status"] == "success":
        assert "Hello from Go!" in result["logs"]["stdout"]
        print("  ✓ Go execution succeeded")
    else:
        print(f"  ⚠ Go execution failed (expected if no Docker/Go): {result['logs']['stderr'][:100]}")


# ==================================================================
# Run all tests
# ==================================================================
if __name__ == "__main__":
    tests = [
        ("requirements.txt bug fix", test_requirements_no_empty_strings),
        ("Import extraction", test_extract_imports),
        ("Python stdlib execution", test_python_stdlib_execution),
        ("Web preview", test_web_preview),
        ("Browser JS detection", test_browser_js_detection),
        ("Browser JS → HTML wrap", test_browser_js_wraps_to_html),
        ("Docker readiness", test_docker_readiness),
        ("Go execution", test_go_execution),
    ]

    passed = 0
    failed = 0
    for name, fn in tests:
        print(f"\n{'='*60}")
        print(f"TEST: {name}")
        print(f"{'='*60}")
        try:
            fn()
            passed += 1
        except Exception as e:
            failed += 1
            print(f"  ✗ FAILED: {e}")
            import traceback
            traceback.print_exc()

    print(f"\n{'='*60}")
    print(f"RESULTS: {passed}/{passed+failed} passed, {failed} failed")
    print(f"{'='*60}")
