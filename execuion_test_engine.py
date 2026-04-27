import requests, json

BASE = "http://localhost:8000/api/v1/execute"

# --- Test 1: Python snippet ---
print("=" * 60)
print("TEST 1: Python snippet")
r = requests.post(f"{BASE}/snippet", json={
    "code": """import math
for i in range(5):
    print(f"  sqrt({i}) = {math.sqrt(i):.4f}")""",
    "language": "python"
})
d = r.json()
print("  Status:", d["execution_status"])
print("  Preview type:", d["preview"]["type"])
print("  Output:", repr(d["preview"]["content"][:120]))

# --- Test 2: Multi-file project ---
print("=" * 60)
print("TEST 2: Multi-file Python project")
r2 = requests.post(f"{BASE}/run", json={
    "files": [
        {"filename": "utils.py", "code": "def add(a,b): return a+b\ndef mul(a,b): return a*b"},
        {"filename": "main.py", "code": """from utils import add, mul
print(f"3+4={add(3,4)}")
print(f"3*4={mul(3,4)}")"""}
    ],
    "language": "python",
    "entry_point": "main.py",
    "project_name": "calc_test"
})
d2 = r2.json()
print("  Status:", d2["execution_status"])
print("  Files:", d2["files_generated"])
print("  Output:", repr(d2["preview"]["content"][:120]))

# --- Test 3: Language detection ---
print("=" * 60)
print("TEST 3: Language detection")
r3 = requests.post(f"{BASE}/detect-language", json={
    "code": "public class Main { public static void main(String[] args) {} }",
    "filename": ""
})
d3 = r3.json()
print("  Detected:", d3["language"])

# --- Test 4: JSON output detection ---
print("=" * 60)
print("TEST 4: JSON output enrichment")
r4 = requests.post(f"{BASE}/snippet", json={
    "code": """import json
print(json.dumps({
  "name": "DevPilot",
  "version": "2.0",
  "features": ["execution", "preview"]
}))""",
    "language": "python"
})
d4 = r4.json()
print("  Preview type:", d4["preview"]["type"])
print("  Content:", d4["preview"]["content"][:120])

# --- Test 5: Error handling ---
print("=" * 60)
print("TEST 5: Error handling (syntax error)")
r5 = requests.post(f"{BASE}/snippet", json={
    "code": "def broken(\n  print(\"oops\"",
    "language": "python"
})
d5 = r5.json()
print("  Status:", d5["execution_status"])
print("  Stderr:", repr(d5["logs"]["stderr"][:120]))

print("=" * 60)
print("ALL TESTS COMPLETE")
