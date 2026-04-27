"""
Latency benchmark for CodingNode testing phase.

Compares normal mode (5 LLM calls) vs fast_testing mode (3 LLM calls)
using the real Groq LLM so timings reflect actual API round-trips.

Usage:
    python test_testing_latency.py

Requires: GROQ_API_KEY in .env or environment.
"""

import os
import sys
import time

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ── Sample state ──────────────────────────────────────────────────────────────

SAMPLE_CODE = """
# todo_api.py
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel
from typing import List, Optional
import uvicorn

app = FastAPI(title="TodoAPI", version="1.0.0")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

todos_db = {}
users_db = {}
_id_counter = 0

class UserCreate(BaseModel):
    email: str
    password: str

class TodoCreate(BaseModel):
    title: str
    description: Optional[str] = ""

class TodoResponse(BaseModel):
    id: int
    title: str
    description: str
    status: str

@app.get("/health")
def health():
    return {"status": "ok", "version": "1.0.0"}

@app.post("/auth/register", status_code=201)
def register(user: UserCreate):
    if user.email in users_db:
        raise HTTPException(status_code=400, detail="Email already registered")
    users_db[user.email] = user.password
    return {"message": "User registered"}

@app.post("/auth/login")
def login(user: UserCreate):
    if users_db.get(user.email) != user.password:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return {"access_token": f"token_{user.email}"}

@app.get("/todos", response_model=List[TodoResponse])
def list_todos(token: str = Depends(oauth2_scheme)):
    return list(todos_db.values())

@app.post("/todos", response_model=TodoResponse, status_code=201)
def create_todo(todo: TodoCreate, token: str = Depends(oauth2_scheme)):
    global _id_counter
    _id_counter += 1
    item = {"id": _id_counter, "title": todo.title,
            "description": todo.description, "status": "pending"}
    todos_db[_id_counter] = item
    return item

@app.put("/todos/{todo_id}", response_model=TodoResponse)
def update_todo(todo_id: int, todo: TodoCreate, token: str = Depends(oauth2_scheme)):
    if todo_id not in todos_db:
        raise HTTPException(status_code=404, detail="Todo not found")
    todos_db[todo_id].update({"title": todo.title, "description": todo.description})
    return todos_db[todo_id]

@app.delete("/todos/{todo_id}", status_code=204)
def delete_todo(todo_id: int, token: str = Depends(oauth2_scheme)):
    if todo_id not in todos_db:
        raise HTTPException(status_code=404, detail="Todo not found")
    del todos_db[todo_id]

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
"""

def _make_state():
    return {
        "project_name": "TodoAPI",
        "requirements": [
            "User registration and login with JWT auth",
            "CRUD operations for todos per authenticated user",
            "PostgreSQL persistence",
            "Paginated todo listing (max 20 per page)",
            "Health check endpoint",
        ],
        "user_stories": [
            "As a user I want to register so I can manage my todos",
            "As a user I want to create todos with a title and description",
            "As a user I want to mark todos as done",
            "As a user I want to delete todos I no longer need",
        ],
        "design_documents": {
            "functional": "REST API with auth, CRUD todos, pagination",
            "technical": "FastAPI + PostgreSQL + JWT + Docker",
        },
        "code_generated": SAMPLE_CODE,
        "requirement_analysis": "",
        "test_cases": "",
        "manual_testing_results": "",
        "automation_testing_results": "",
        "qa_testing_comments": "",
        "bug_report": "",
        "qa_testing_status": "",
    }


# ── Runner ────────────────────────────────────────────────────────────────────

def run_mode(node, label: str) -> dict:
    state = _make_state()
    timings = {}
    total_start = time.perf_counter()

    steps = [
        ("Step 1 – requirement_analysis", node.requirement_analysis),
        ("Step 2 – write_test_cases",     node.write_test_cases),
        ("Step 3 – manual_testing",       node.manual_testing),
        ("Step 4 – automation_testing",   node.automation_testing),
        ("Step 5 – bug_reporting",        node.bug_reporting),
    ]

    print(f"\n{'=' * 65}")
    print(f"  MODE: {label}")
    print(f"{'=' * 65}")

    for step_name, fn in steps:
        t0 = time.perf_counter()
        try:
            result = fn(state)
            if result is not None:
                state = result
            elapsed = time.perf_counter() - t0
            timings[step_name] = elapsed
            print(f"  [OK]  {step_name:<40}  {elapsed:6.2f}s")
        except Exception as exc:
            elapsed = time.perf_counter() - t0
            timings[step_name] = None
            print(f"  [FAIL] {step_name:<40}  {elapsed:6.2f}s  ERROR: {exc}")

    total = time.perf_counter() - total_start
    timings["__total__"] = total
    print(f"  {'-' * 55}")
    print(f"  {'TOTAL':<44}  {total:6.2f}s")

    # Quick output sanity checks
    print(f"\n  Output checks:")
    checks = [
        ("requirement_analysis populated", bool(state.get("requirement_analysis"))),
        ("test_cases populated",           bool(state.get("test_cases"))),
        ("manual_testing_results populated", bool(state.get("manual_testing_results"))),
        ("automation_testing_results populated", bool(state.get("automation_testing_results"))),
        ("bug_report populated",           bool(state.get("bug_report"))),
        ("qa_testing_status set",          bool(state.get("qa_testing_status"))),
    ]
    for label_c, passed in checks:
        icon = "[OK]" if passed else "[MISS]"
        print(f"    {icon}  {label_c}")

    return timings


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        print("[FAIL] GROQ_API_KEY not found. Set it in .env or environment.")
        sys.exit(1)
    print(f"[OK]  GROQ_API_KEY found ({api_key[:8]}...)")

    try:
        from langchain_groq import ChatGroq
        llm = ChatGroq(
            api_key=api_key,
            model="llama-3.1-8b-instant",
            temperature=0,
            max_retries=2,
            timeout=90,
        )
        print("[OK]  Groq LLM ready (llama-3.1-8b-instant)")
    except Exception as exc:
        print(f"[FAIL] Could not initialise Groq LLM: {exc}")
        sys.exit(1)

    try:
        from src.dev_pilot.nodes.coding_node import CodingNode
        normal_node = CodingNode(llm, testing_llm=llm, fast_testing=False)
        fast_node   = CodingNode(llm, testing_llm=llm, fast_testing=True)
        print("[OK]  CodingNode imported\n")
    except Exception as exc:
        print(f"[FAIL] Could not import CodingNode: {exc}")
        sys.exit(1)

    # Run both modes
    normal_timings = run_mode(normal_node, "NORMAL (5 calls)")
    fast_timings   = run_mode(fast_node,   "FAST   (3 calls)")

    # ── Comparison table ──────────────────────────────────────────────────────
    print(f"\n{'=' * 65}")
    print("  LATENCY COMPARISON")
    print(f"{'=' * 65}")
    print(f"  {'Step':<40}  {'Normal':>8}  {'Fast':>8}  {'Saved':>8}")
    print(f"  {'-' * 62}")

    step_keys = [
        "Step 1 – requirement_analysis",
        "Step 2 – write_test_cases",
        "Step 3 – manual_testing",
        "Step 4 – automation_testing",
        "Step 5 – bug_reporting",
    ]

    total_saved = 0.0
    for key in step_keys:
        n = normal_timings.get(key)
        f = fast_timings.get(key)
        n_str = f"{n:6.2f}s" if n is not None else "  FAIL"
        f_str = f"{f:6.2f}s" if f is not None else "  FAIL"
        if n is not None and f is not None:
            saved = n - f
            total_saved += saved
            saved_str = f"{saved:+6.2f}s"
        else:
            saved_str = "   n/a"
        print(f"  {key:<40}  {n_str:>8}  {f_str:>8}  {saved_str:>8}")

    print(f"  {'-' * 62}")
    n_total = normal_timings.get("__total__", 0)
    f_total = fast_timings.get("__total__", 0)
    pct = ((n_total - f_total) / n_total * 100) if n_total else 0
    print(f"  {'TOTAL':<40}  {n_total:6.2f}s  {f_total:6.2f}s  {n_total - f_total:+6.2f}s")
    print(f"\n  Speed-up: {pct:.1f}% faster in fast mode")
    print(f"  LLM calls: Normal = 5,  Fast = 3  (saves 2 round-trips)\n")


if __name__ == "__main__":
    main()
