"""Test Docker speed + ESM warning fix."""
import asyncio, sys, os, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from dev_pilot.execution.sandbox_runner import SandboxRunner

# ESM-style JS (the code from the screenshot issue)
JS_ESM_CODE = '''
import { createRequire } from 'module';

class ProductCatalog {
  render() {
    console.log("Rendering product catalog...");
    console.log("Product catalog rendered successfully");
  }
}

class ProductDetails {
  render() {
    console.log("Rendering product details page...");
    console.log("Product details page rendered successfully");
  }
}

const catalog = new ProductCatalog();
catalog.render();
const details = new ProductDetails();
details.render();

console.log("All products loaded!");
'''

# Simple CJS-style JS (no imports/exports)
JS_SIMPLE_CODE = '''
const data = [1, 2, 3, 4, 5];
const sum = data.reduce((a, b) => a + b, 0);
console.log("Sum:", sum);
console.log("Platform:", process.platform);
'''

async def main():
    SandboxRunner.reset_docker_cache()
    ready = await SandboxRunner._is_docker_ready()
    print(f"Docker ready: {ready}\n")
    if not ready:
        print("ERROR: Docker daemon not running!")
        return

    tests = [
        ("JS ESM (import syntax)", "index.js", JS_ESM_CODE),
        ("JS Simple (no deps)", "main.js", JS_SIMPLE_CODE),
    ]

    for name, filename, code in tests:
        print("=" * 60)
        print(f"TEST: {name}")
        print("=" * 60)
        t0 = time.perf_counter()
        runner = SandboxRunner(f"test_speed_{filename}")
        result = await runner.execute(
            [{"filename": filename, "code": code}],
            "javascript", filename
        )
        elapsed = time.perf_counter() - t0
        status = result['execution_status']
        stdout = result["logs"]["stdout"].strip()
        stderr = result["logs"]["stderr"].strip()

        print(f"  Status: {status}  |  Time: {elapsed:.1f}s")
        print(f"  Type:   {result['execution_type']}")
        if stdout:
            for line in stdout.splitlines():
                print(f"  > {line}")
        if stderr:
            has_warning = "MODULE_TYPELESS" in stderr or "Warning" in stderr
            print(f"  Stderr: {stderr[:300]}")
            if has_warning:
                print("  ✗ ESM MODULE WARNING STILL PRESENT!")
            else:
                print("  ✓ No ESM warnings")
        else:
            print("  ✓ No stderr at all")
        print()

    print("Done!")

if __name__ == "__main__":
    asyncio.get_event_loop().run_until_complete(main())
