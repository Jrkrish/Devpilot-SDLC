"""Quick Docker execution test — Python + pygame"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from dev_pilot.execution.sandbox_runner import SandboxRunner


async def main():
    SandboxRunner.reset_docker_cache()

    ready = await SandboxRunner._is_docker_ready()
    print(f"Docker ready: {ready}")

    if not ready:
        print("ERROR: Docker daemon not running!")
        return

    # --- Test 1: Python + pygame in Docker ---
    print("\n" + "=" * 60)
    print("TEST 1: Python + pygame (Docker)")
    print("=" * 60)
    runner = SandboxRunner("docker_pygame_test")
    result = await runner.execute(
        [{"filename": "main.py", "code": (
            "import pygame\n"
            "pygame.init()\n"
            "print(f'pygame {pygame.ver} initialized')\n"
            "pygame.quit()\n"
            "print('Done - pygame works in Docker!')\n"
        )}],
        "python", "main.py"
    )
    print(f"  Status: {result['execution_status']}")
    print(f"  Type:   {result['execution_type']}")
    print(f"  Stdout: {result['logs']['stdout'][:300]}")
    if result["logs"]["stderr"]:
        print(f"  Stderr: {result['logs']['stderr'][:300]}")

    # --- Test 2: JavaScript in Docker ---
    print("\n" + "=" * 60)
    print("TEST 2: JavaScript (Docker)")
    print("=" * 60)
    runner2 = SandboxRunner("docker_js_test")
    result2 = await runner2.execute(
        [{"filename": "main.js", "code": (
            "const os = require('os');\n"
            "console.log('Node.js in Docker!');\n"
            "console.log('Platform:', os.platform());\n"
            "console.log('Arch:', os.arch());\n"
        )}],
        "javascript", "main.js"
    )
    print(f"  Status: {result2['execution_status']}")
    print(f"  Type:   {result2['execution_type']}")
    print(f"  Stdout: {result2['logs']['stdout'][:300]}")

    # --- Test 3: Go in Docker ---
    print("\n" + "=" * 60)
    print("TEST 3: Go (Docker)")
    print("=" * 60)
    runner3 = SandboxRunner("docker_go_test")
    result3 = await runner3.execute(
        [{"filename": "main.go", "code": (
            'package main\n\nimport "fmt"\n\n'
            'func main() {\n'
            '    fmt.Println("Hello from Go in Docker!")\n'
            '}\n'
        )}],
        "go", "main.go"
    )
    print(f"  Status: {result3['execution_status']}")
    print(f"  Type:   {result3['execution_type']}")
    print(f"  Stdout: {result3['logs']['stdout'][:300]}")

    # --- Test 4: Python + requests (deps via Docker) ---
    print("\n" + "=" * 60)
    print("TEST 4: Python + requests (Docker auto-install deps)")
    print("=" * 60)
    runner4 = SandboxRunner("docker_deps_test")
    result4 = await runner4.execute(
        [{"filename": "main.py", "code": (
            "import requests\n"
            "r = requests.get('https://httpbin.org/get')\n"
            "print(f'Status: {r.status_code}')\n"
            "print('requests works in Docker!')\n"
        )}],
        "python", "main.py"
    )
    print(f"  Status: {result4['execution_status']}")
    print(f"  Type:   {result4['execution_type']}")
    print(f"  Stdout: {result4['logs']['stdout'][:300]}")
    if result4["logs"]["stderr"]:
        print(f"  Stderr: {result4['logs']['stderr'][:200]}")

    # Summary
    tests = [
        ("Python+pygame Docker", result),
        ("JavaScript Docker", result2),
        ("Go Docker", result3),
        ("Python+requests Docker", result4),
    ]
    print("\n" + "=" * 60)
    passed = sum(1 for _, r in tests if r["execution_status"] == "success")
    docker_count = sum(1 for _, r in tests if r["execution_type"] == "docker")
    print(f"RESULTS: {passed}/{len(tests)} passed | {docker_count}/{len(tests)} ran in Docker")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.get_event_loop().run_until_complete(main())
