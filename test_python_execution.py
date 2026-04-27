"""
Test: Python local execution with dep install — pygame, requests, etc.
Also verify other languages still work via cloud.
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from dev_pilot.execution.sandbox_runner import SandboxRunner


async def test_python_pygame():
    """Python with pygame import should install + run locally."""
    print("  Running pygame test (may take a moment for pip install)...")
    runner = SandboxRunner("test_pygame")
    files = [
        {"filename": "main.py", "code": """import os
import sys
import pygame

print("pygame version:", pygame.ver)
print("Python version:", sys.version.split()[0])
print("SUCCESS: pygame imported and initialized!")
"""}
    ]
    result = await runner.execute(files=files, language="python", entry_point="main.py")
    print(f"  Status: {result['execution_status']}")
    stdout = result['logs']['stdout']
    stderr = result['logs']['stderr']
    if stdout:
        print(f"  Stdout: {stdout[:300]}")
    if stderr:
        print(f"  Stderr: {stderr[:300]}")

    # Should NOT contain cloud/fallback messages
    assert "cloud sandbox" not in stdout.lower(), "Should not mention cloud sandbox"
    assert "fallback" not in stdout.lower(), "Should not mention fallback"
    assert "Executed locally" not in stdout, "Should not have local execution tag"
    assert "☁️" not in stdout, "Should not have cloud emoji in stdout"

    # Run command should be clean
    assert result['run_command'] == "python main.py", f"Clean run_command expected, got: {result['run_command']}"

    # Should succeed (pygame is installable via pip)
    assert result["execution_status"] == "success", f"Should succeed: {stderr[:300]}"
    assert "pygame" in stdout.lower(), f"Should mention pygame: {stdout[:200]}"
    assert "SUCCESS" in stdout, f"Should contain SUCCESS marker: {stdout[:200]}"
    print("  OK Python + pygame: installed + ran successfully, clean output")


async def test_python_requests():
    """Python with requests should work too."""
    runner = SandboxRunner("test_requests")
    files = [
        {"filename": "main.py", "code": """import requests
print("requests version:", requests.__version__)
print("SUCCESS: requests imported!")
"""}
    ]
    result = await runner.execute(files=files, language="python", entry_point="main.py")
    print(f"  Status: {result['execution_status']}")
    stdout = result['logs']['stdout']
    if stdout:
        print(f"  Stdout: {stdout[:200]}")
    assert result["execution_status"] == "success", f"Should succeed: {result['logs']['stderr'][:300]}"
    assert "requests" in stdout.lower()
    print("  OK Python + requests: works")


async def test_python_stdlib_only():
    """Python with stdlib only — should run directly, no pip install needed."""
    runner = SandboxRunner("test_stdlib")
    files = [
        {"filename": "main.py", "code": """import math
import json
import os

data = {"pi": math.pi, "cwd": os.getcwd()}
print(json.dumps(data, indent=2))
print("SUCCESS: stdlib-only code works!")
"""}
    ]
    result = await runner.execute(files=files, language="python", entry_point="main.py")
    print(f"  Status: {result['execution_status']}")
    stdout = result['logs']['stdout']
    if stdout:
        print(f"  Stdout: {stdout[:200]}")
    assert result["execution_status"] == "success"
    assert "3.14159" in stdout
    assert "cloud" not in stdout.lower()
    print("  OK Python stdlib: clean local execution")


async def test_python_error_handling():
    """Python with a real syntax error should show the actual error."""
    runner = SandboxRunner("test_syntax_err")
    files = [
        {"filename": "main.py", "code": """def foo(
    # Missing closing paren
    print("hello")
"""}
    ]
    result = await runner.execute(files=files, language="python", entry_point="main.py")
    print(f"  Status: {result['execution_status']}")
    stderr = result['logs']['stderr']
    if stderr:
        print(f"  Stderr: {stderr[:200]}")
    assert result["execution_status"] == "failure"
    assert "SyntaxError" in stderr or "invalid syntax" in stderr.lower()
    assert "cloud" not in stderr.lower(), "Should not mention cloud for syntax errors"
    print("  OK Python syntax error: shows real error, no cloud noise")


async def test_go_simple_cloud():
    """Go without deps should still work via cloud."""
    runner = SandboxRunner("test_go_cloud")
    files = [
        {"filename": "main.go", "code": """package main

import "fmt"

func main() {
    fmt.Println("Hello from Go!")
}
"""}
    ]
    result = await runner.execute(files=files, language="go", entry_point="main.go")
    print(f"  Status: {result['execution_status']}")
    stdout = result['logs']['stdout']
    if stdout:
        print(f"  Stdout: {stdout[:200]}")
    assert result["execution_status"] == "success"
    assert "Hello from Go!" in stdout
    print("  OK Go (no deps): cloud execution succeeded")


async def test_javascript_cloud():
    """JavaScript should still work via cloud."""
    runner = SandboxRunner("test_js_cloud")
    files = [
        {"filename": "main.js", "code": """const greeting = "Hello from JavaScript!";
console.log(greeting);
console.log("Node version:", process.version);
"""}
    ]
    result = await runner.execute(files=files, language="javascript", entry_point="main.js")
    print(f"  Status: {result['execution_status']}")
    stdout = result['logs']['stdout']
    if stdout:
        print(f"  Stdout: {stdout[:200]}")
    assert result["execution_status"] == "success"
    assert "Hello from JavaScript!" in stdout
    print("  OK JavaScript: cloud execution succeeded")


async def test_python_multiple_deps():
    """Python with multiple third-party imports."""
    runner = SandboxRunner("test_multi_deps")
    files = [
        {"filename": "main.py", "code": """import numpy as np

arr = np.array([1, 2, 3, 4, 5])
print("numpy version:", np.__version__)
print("array:", arr)
print("sum:", np.sum(arr))
print("SUCCESS: numpy works!")
"""}
    ]
    result = await runner.execute(files=files, language="python", entry_point="main.py")
    print(f"  Status: {result['execution_status']}")
    stdout = result['logs']['stdout']
    if stdout:
        print(f"  Stdout: {stdout[:200]}")
    if result['logs']['stderr']:
        print(f"  Stderr: {result['logs']['stderr'][:200]}")
    assert result["execution_status"] == "success", f"Should succeed: {result['logs']['stderr'][:300]}"
    assert "numpy" in stdout.lower()
    print("  OK Python + numpy: installed + ran successfully")


if __name__ == "__main__":
    print("=" * 60)
    print("Python Local Execution + Dep Install Tests")
    print("=" * 60)

    tests = [
        ("1. Python + pygame (third-party dep)", test_python_pygame),
        ("2. Python + requests (third-party dep)", test_python_requests),
        ("3. Python stdlib only (no deps)", test_python_stdlib_only),
        ("4. Python syntax error (real error)", test_python_error_handling),
        ("5. Go simple (cloud, no deps)", test_go_simple_cloud),
        ("6. JavaScript (cloud)", test_javascript_cloud),
        ("7. Python + numpy (third-party dep)", test_python_multiple_deps),
    ]

    passed = 0
    for name, fn in tests:
        print(f"\n{name}")
        try:
            asyncio.run(fn())
            passed += 1
        except Exception as e:
            print(f"  ✗ FAILED: {e}")

    print(f"\n{'=' * 60}")
    print(f"Results: {passed}/{len(tests)} passed")
    print("=" * 60)
