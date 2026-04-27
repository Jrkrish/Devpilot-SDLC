"""
Test: Go dependency handling — cloud→local fallback + error detection.
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from dev_pilot.execution.sandbox_runner import SandboxRunner


def test_extract_go_external_imports():
    """Test detection of external Go imports."""
    code_with_externals = '''
package main

import (
    "fmt"
    "os"
    "github.com/nsf/termbox-go"
    "golang.org/x/crypto/bcrypt"
)

func main() {
    fmt.Println("Hello")
}
'''
    imports = SandboxRunner._extract_go_external_imports(code_with_externals)
    assert "github.com/nsf/termbox-go" in imports, f"Missing termbox-go: {imports}"
    assert "golang.org/x/crypto/bcrypt" in imports, f"Missing crypto: {imports}"
    assert "fmt" not in imports, f"stdlib 'fmt' should not be in external imports: {imports}"
    assert "os" not in imports, f"stdlib 'os' should not be in external imports: {imports}"
    print(f"  ✓ Detected {len(imports)} external imports: {imports}")


def test_extract_go_single_import():
    """Test single-line Go import detection."""
    code = 'import "github.com/gorilla/mux"'
    imports = SandboxRunner._extract_go_external_imports(code)
    assert "github.com/gorilla/mux" in imports
    print(f"  ✓ Single import detected: {imports}")


def test_extract_go_no_externals():
    """Test that stdlib-only Go code has no external imports."""
    code = '''
package main

import (
    "fmt"
    "os"
    "strings"
)

func main() { fmt.Println("hello") }
'''
    imports = SandboxRunner._extract_go_external_imports(code)
    assert len(imports) == 0, f"Should be empty: {imports}"
    print("  ✓ Correctly found 0 external imports for stdlib-only code")


def test_generate_go_mod_content():
    """Test go.mod content generation for Piston files."""
    files_with_deps = [
        {"filename": "main.go", "code": '''package main
import "github.com/nsf/termbox-go"
func main() {}
'''}
    ]
    content = SandboxRunner._generate_go_mod_content(files_with_deps)
    assert content is not None, "Should generate go.mod content"
    assert "module devpilot-preview" in content
    assert "go 1.16" in content
    print(f"  ✓ Generated go.mod content for Piston: {repr(content[:50])}")


def test_generate_go_mod_content_no_deps():
    """Test that go.mod is NOT generated when no external deps."""
    files_no_deps = [
        {"filename": "main.go", "code": '''package main
import "fmt"
func main() { fmt.Println("hi") }
'''}
    ]
    content = SandboxRunner._generate_go_mod_content(files_no_deps)
    assert content is None, "Should be None for stdlib-only code"
    print("  ✓ Correctly skipped go.mod for stdlib-only code")


def test_detect_dependency_error_go():
    """Test dependency error detection for Go."""
    cloud_err = (
        "go: github.com/nsf/termbox-go@v0.0.0-20210113053113-2f1c00b0cfa5: "
        "missing go.sum entry; to add it:\n"
        "go mod download github.com/nsf/termbox-go"
    )
    local_err = "⚠️ Runtime not found: 'go' is not installed or not on PATH."
    result = SandboxRunner._detect_dependency_error("go", cloud_err, local_err)
    assert result is not None, "Should detect Go dependency error"
    assert "external packages" in result
    assert "Cloud error" in result
    assert "go.dev/dl" in result
    print(f"  ✓ Dependency error detected, hint includes install URL")


def test_detect_dependency_error_python():
    """Test dependency error detection for Python."""
    result = SandboxRunner._detect_dependency_error(
        "python",
        "ModuleNotFoundError: No module named 'pandas'",
        ""
    )
    assert result is not None
    assert "pip install" in result
    print("  ✓ Python dependency error detected")


def test_detect_no_dependency_error():
    """Test that non-dep errors return None."""
    result = SandboxRunner._detect_dependency_error(
        "python",
        "SyntaxError: invalid syntax",
        "SyntaxError: invalid syntax"
    )
    assert result is None, "Syntax errors should not be treated as dep errors"
    print("  ✓ Correctly returned None for non-dependency error")


async def test_cloud_fallback_go_simple():
    """Test that simple Go code (no deps) executes via cloud."""
    runner = SandboxRunner("test_go_simple")
    files = [
        {"filename": "main.go", "code": '''package main

import "fmt"

func main() {
    fmt.Println("Hello from Go!")
}
'''}
    ]
    result = await runner.execute(files=files, language="go", entry_point="main.go")
    print(f"  Status: {result['execution_status']}")
    print(f"  Stdout: {result['logs']['stdout'][:200]}")
    if result['logs']['stderr']:
        print(f"  Stderr: {result['logs']['stderr'][:200]}")
    # Simple Go should work in cloud
    assert result["execution_status"] == "success", f"Simple Go should succeed: {result['logs']['stderr'][:200]}"
    assert "Hello from Go!" in result["logs"]["stdout"]
    print("  ✓ Simple Go executed successfully via cloud")


async def test_cloud_fallback_go_deps():
    """Test that Go code with external deps falls back gracefully."""
    runner = SandboxRunner("test_go_deps")
    files = [
        {"filename": "main.go", "code": '''package main

import (
    "fmt"
    "github.com/nsf/termbox-go"
)

func main() {
    err := termbox.Init()
    if err != nil {
        fmt.Println("termbox init failed:", err)
        return
    }
    defer termbox.Close()
    fmt.Println("termbox initialized!")
}
'''}
    ]
    result = await runner.execute(files=files, language="go", entry_point="main.go")
    print(f"  Status: {result['execution_status']}")
    if result['logs']['stderr']:
        print(f"  Stderr: {result['logs']['stderr'][:300]}")

    # This will likely fail (cloud can't download deps, local may not have Go)
    # but the error message should be helpful, not a raw crash
    if result["execution_status"] == "failure":
        stderr = result["logs"]["stderr"]
        # Should have our enhanced error message
        has_useful_info = (
            "external packages" in stderr
            or "go.dev" in stderr
            or "Cloud error" in stderr
            or "missing go.sum" in stderr
            or "not installed" in stderr
        )
        assert has_useful_info, f"Error should be helpful: {stderr[:300]}"
        print("  ✓ Go with deps: graceful failure with helpful error message")
    else:
        print("  ✓ Go with deps: somehow succeeded! (unexpected but fine)")


if __name__ == "__main__":
    print("=" * 60)
    print("Go Dependency Handling Tests")
    print("=" * 60)

    # Sync unit tests
    tests = [
        ("1. Extract Go external imports (grouped)", test_extract_go_external_imports),
        ("2. Extract Go external imports (single)", test_extract_go_single_import),
        ("3. No external imports for stdlib", test_extract_go_no_externals),
        ("4. Generate go.mod content (with deps)", test_generate_go_mod_content),
        ("5. Skip go.mod (no deps)", test_generate_go_mod_content_no_deps),
        ("6. Detect Go dep error", test_detect_dependency_error_go),
        ("7. Detect Python dep error", test_detect_dependency_error_python),
        ("8. No false positive dep error", test_detect_no_dependency_error),
    ]

    passed = 0
    for name, fn in tests:
        print(f"\n{name}")
        try:
            fn()
            passed += 1
        except Exception as e:
            print(f"  ✗ FAILED: {e}")

    # Async integration tests
    async_tests = [
        ("9. Cloud: simple Go (no deps)", test_cloud_fallback_go_simple),
        ("10. Cloud→local: Go with ext deps", test_cloud_fallback_go_deps),
    ]

    for name, fn in async_tests:
        print(f"\n{name}")
        try:
            asyncio.run(fn())
            passed += 1
        except Exception as e:
            print(f"  ✗ FAILED: {e}")

    total = len(tests) + len(async_tests)
    print(f"\n{'=' * 60}")
    print(f"Results: {passed}/{total} passed")
    print("=" * 60)
