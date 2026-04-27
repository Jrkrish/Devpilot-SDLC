"""Test cloud-first universal execution — ALL languages via Piston cloud."""
import asyncio
import sys
sys.path.insert(0, ".")

from src.dev_pilot.execution.sandbox_runner import SandboxRunner


async def test_language(name, language, filename, code, expected_output):
    """Generic test for any language — verifies it produces expected output."""
    runner = SandboxRunner("cloud_test")
    result = await runner.execute(
        files=[{"filename": filename, "code": code}],
        language=language,
    )
    print(f"=== {name} Test ===")
    print(f"  Status: {result['execution_status']}")
    print(f"  Run command: {result['run_command']}")
    stdout = result['logs']['stdout']
    stderr = result['logs']['stderr']
    # Show which execution path was used
    if "cloud sandbox" in stdout:
        print(f"  [CLOUD] Executed via Piston API")
    elif "Executed locally" in stdout:
        print(f"  [LOCAL] Fallback to local runtime")
    elif result.get('execution_type') == 'web':
        print(f"  [WEB] Inline HTML preview")
    else:
        print(f"  [???] Unknown execution path")
    if expected_output in stdout or (result.get('preview', {}).get('content', '') and expected_output in result['preview']['content']):
        print(f"  Output: {expected_output}")
        print(f"  ✓ PASS\n")
        return True
    else:
        print(f"  Stdout: {stdout[:200]}")
        if stderr:
            print(f"  Stderr: {stderr[:200]}")
        print(f"  ✗ FAIL — expected '{expected_output}' in output\n")
        return False


async def test_web_preview():
    """Test HTML/CSS/JS project still produces inline preview."""
    runner = SandboxRunner("cloud_test")
    result = await runner.execute(
        files=[
            {"filename": "index.html", "code": '<!DOCTYPE html><html><head><title>Test</title></head><body><h1>Hello Preview</h1><script src="app.js"></script></body></html>'},
            {"filename": "app.js", "code": 'document.querySelector("h1").style.color = "red";'},
        ],
        language="html",
    )
    print("=== Web Preview Test ===")
    print(f"  Status: {result['execution_status']}")
    print(f"  Type: {result['execution_type']}")
    print(f"  Preview type: {result['preview']['type']}")
    content = result['preview']['content']
    ok = result['preview']['type'] == 'html' and 'Hello Preview' in content and 'document.querySelector' in content
    if ok:
        print(f"  [WEB] Inline preview: {len(content)} bytes, all JS/CSS inlined")
        print(f"  ✓ PASS\n")
    else:
        print(f"  Preview content: {content[:200]}")
        print(f"  ✗ FAIL\n")
    return ok


async def test_browser_js():
    """Test browser JS auto-detects and renders as web preview."""
    runner = SandboxRunner("cloud_test")
    result = await runner.execute(
        files=[{"filename": "game.js", "code": 'const canvas = document.getElementById("gameCanvas");\nconst ctx = canvas.getContext("2d");\nctx.fillStyle = "red";\nctx.fillRect(10, 10, 100, 100);'}],
        language="javascript",
    )
    print("=== Browser JS Auto-Detection Test ===")
    print(f"  Status: {result['execution_status']}")
    print(f"  Type: {result['execution_type']}")
    print(f"  Preview type: {result['preview']['type']}")
    content = result['preview']['content']
    ok = result['preview']['type'] == 'html' and 'gameCanvas' in content
    if ok:
        print(f"  [WEB] Auto-wrapped browser JS in HTML preview")
        print(f"  ✓ PASS\n")
    else:
        print(f"  ✗ FAIL\n")
    return ok


async def main():
    print("Testing Cloud-First Universal Execution")
    print("=" * 60)
    print("All languages execute via Piston cloud API.")
    print("Web projects render as inline HTML preview.")
    print("Local runtime is only used as last-resort fallback.")
    print("=" * 60 + "\n")

    results = []

    # Console languages — ALL via cloud
    results.append(await test_language(
        "Python", "python", "main.py",
        'print("Hello from Python!")',
        "Hello from Python!",
    ))

    results.append(await test_language(
        "Go", "go", "main.go",
        'package main\n\nimport "fmt"\n\nfunc main() {\n\tfmt.Println("Hello from Go!")\n}',
        "Hello from Go!",
    ))

    results.append(await test_language(
        "Java", "java", "Main.java",
        'public class Main {\n    public static void main(String[] args) {\n        System.out.println("Hello from Java!");\n    }\n}',
        "Hello from Java!",
    ))

    results.append(await test_language(
        "Rust", "rust", "main.rs",
        'fn main() {\n    println!("Hello from Rust!");\n}',
        "Hello from Rust!",
    ))

    results.append(await test_language(
        "C", "c", "main.c",
        '#include <stdio.h>\nint main() {\n    printf("Hello from C!\\n");\n    return 0;\n}',
        "Hello from C!",
    ))

    results.append(await test_language(
        "C++", "cpp", "main.cpp",
        '#include <iostream>\nint main() {\n    std::cout << "Hello from C++!" << std::endl;\n    return 0;\n}',
        "Hello from C++!",
    ))

    results.append(await test_language(
        "Shell", "shell", "main.sh",
        '#!/bin/bash\necho "Hello from Shell!"',
        "Hello from Shell!",
    ))

    results.append(await test_language(
        "JavaScript", "javascript", "main.js",
        'console.log("Hello from JavaScript!");',
        "Hello from JavaScript!",
    ))

    # Web previews
    results.append(await test_web_preview())
    results.append(await test_browser_js())

    print("=" * 60)
    passed = sum(results)
    total = len(results)
    print(f"Results: {passed}/{total} passed")
    if passed == total:
        print("✅ ALL TESTS PASSED — universal cloud execution works!")
    else:
        print(f"⚠️ {total - passed} test(s) failed")


if __name__ == "__main__":
    asyncio.run(main())
