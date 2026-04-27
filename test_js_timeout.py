"""Test JS safety timeout — long-running code should auto-exit, not hang at 180s."""
import asyncio, sys, os, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from dev_pilot.execution.sandbox_runner import SandboxRunner

# --- Simulates the user's actual code: product catalog with setInterval ---
JS_LONG_RUNNING = '''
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

class ProductSearch {
  render() {
    console.log("Rendering product search...");
    console.log("Product search rendered successfully");
  }
}

class ProductAvailability {
  render() {
    console.log("Rendering product availability...");
    console.log("Product availability rendered successfully");
  }
}

class ProductPricing {
  render() {
    console.log("Rendering product pricing...");
    console.log("Product pricing rendered successfully");
  }
}

// Render all components
const catalog = new ProductCatalog();
catalog.render();
const details = new ProductDetails();
details.render();
const search = new ProductSearch();
search.render();
const avail = new ProductAvailability();
avail.render();
const pricing = new ProductPricing();
pricing.render();

// This is the problem: setInterval keeps node alive forever
console.log("Loading 3D models...");
let modelCount = 0;
const loader = setInterval(() => {
  modelCount++;
  if (modelCount >= 3) {
    console.log("3D models loaded successfully");
    // BUG: never calls clearInterval(loader) so node hangs forever
  }
}, 1000);
'''

# --- Simple server-like pattern ---
JS_SERVER_LIKE = '''
import http from 'http';

const server = http.createServer((req, res) => {
  res.writeHead(200, {'Content-Type': 'text/plain'});
  res.end('Hello World');
});

server.listen(3000, () => {
  console.log('Server running on port 3000');
});
'''

# --- Short script (should NOT get safety timeout) ---
JS_SHORT = '''
const x = [1, 2, 3].map(n => n * 2);
console.log("Result:", x);
'''


async def main():
    SandboxRunner.reset_docker_cache()
    ready = await SandboxRunner._is_docker_ready()
    print(f"Docker ready: {ready}\n")
    if not ready:
        print("ERROR: Docker daemon not running!")
        return

    tests = [
        ("JS with setInterval (hangs forever)", "index.js", JS_LONG_RUNNING, 45),
        ("JS with http.createServer (hangs)", "index.js", JS_SERVER_LIKE, 45),
        ("JS short script (no timeout needed)", "main.js", JS_SHORT, 10),
    ]

    results = []
    for name, filename, code, max_time in tests:
        print("=" * 60)
        print(f"TEST: {name}")
        print("=" * 60)
        t0 = time.perf_counter()
        runner = SandboxRunner(f"test_timeout_{filename.replace('.', '_')}")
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

        stdout_lines = stdout.splitlines()
        for line in stdout_lines[-8:]:
            print(f"  > {line}")

        timed_out = elapsed > max_time
        if timed_out:
            print(f"  ✗ TOO SLOW ({elapsed:.0f}s > {max_time}s limit)")
        else:
            print(f"  ✓ Fast enough ({elapsed:.1f}s < {max_time}s)")

        if stderr:
            print(f"  Stderr: {stderr[:200]}")

        results.append((name, status, elapsed, timed_out))
        print()

    print("=" * 60)
    passed = sum(1 for _, s, _, t in results if s == "success" and not t)
    print(f"RESULTS: {passed}/{len(results)} passed")
    for name, status, elapsed, timed_out in results:
        flag = "✓" if status == "success" and not timed_out else "✗"
        print(f"  {flag} {name}: {status} in {elapsed:.1f}s")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.get_event_loop().run_until_complete(main())
