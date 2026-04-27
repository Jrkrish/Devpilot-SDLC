"""Test Piston cloud execution fallback."""
import asyncio
import sys
sys.path.insert(0, ".")

from src.dev_pilot.execution.sandbox_runner import SandboxRunner


async def test_language(name, language, filename, code, expected_output):
    """Generic test for any language — verifies it produces expected output."""
    runner = SandboxRunner("piston_test")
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
    else:
        print(f"  [LOCAL] Executed via local runtime")
    if expected_output in stdout:
        print(f"  Output: {expected_output}")
        print(f"  ✓ PASS\n")
        return True
    else:
        print(f"  Stdout: {stdout[:200]}")
        if stderr:
            print(f"  Stderr: {stderr[:200]}")
        print(f"  ✗ FAIL — expected '{expected_output}' in stdout\n")
        return False


async def main():
    print("Testing Universal Code Execution (Local + Piston Cloud Fallback)")
    print("=" * 60)

    results = []

    # Python — always local
    results.append(await test_language(
        "Python", "python", "main.py",
        'print("Hello from Python!")',
        "Hello from Python!",
    ))

    # Go — likely cloud
    results.append(await test_language(
        "Go", "go", "main.go",
        'package main\n\nimport "fmt"\n\nfunc main() {\n\tfmt.Println("Hello from Go!")\n}',
        "Hello from Go!",
    ))

    # Java — local or cloud
    results.append(await test_language(
        "Java", "java", "Main.java",
        'public class Main {\n    public static void main(String[] args) {\n        System.out.println("Hello from Java!");\n    }\n}',
        "Hello from Java!",
    ))

    # Rust — local or cloud
    results.append(await test_language(
        "Rust", "rust", "main.rs",
        'fn main() {\n    println!("Hello from Rust!");\n}',
        "Hello from Rust!",
    ))

    # C — local or cloud
    results.append(await test_language(
        "C", "c", "main.c",
        '#include <stdio.h>\nint main() {\n    printf("Hello from C!\\n");\n    return 0;\n}',
        "Hello from C!",
    ))

    # C++ — local or cloud
    results.append(await test_language(
        "C++", "cpp", "main.cpp",
        '#include <iostream>\nint main() {\n    std::cout << "Hello from C++!" << std::endl;\n    return 0;\n}',
        "Hello from C++!",
    ))

    # Shell — local or cloud
    results.append(await test_language(
        "Shell", "shell", "main.sh",
        '#!/bin/bash\necho "Hello from Shell!"',
        "Hello from Shell!",
    ))

    # JavaScript — local or cloud
    results.append(await test_language(
        "JavaScript", "javascript", "main.js",
        'console.log("Hello from JavaScript!");',
        "Hello from JavaScript!",
    ))

    print("=" * 60)
    passed = sum(results)
    total = len(results)
    print(f"Results: {passed}/{total} passed")
    if passed == total:
        print("ALL TESTS PASSED — universal execution works!")
    else:
        print(f"WARNING: {total - passed} test(s) failed")


if __name__ == "__main__":
    asyncio.run(main())
