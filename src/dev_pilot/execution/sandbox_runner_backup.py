"""
Sandbox Runner Module

Executes code in isolated subprocess sandboxes with resource limits.
Supports Python, JavaScript/TypeScript, Java, Go, Rust, C/C++, Shell, SQL,
and web projects (HTML/React/Next.js via dev-server).

Returns a structured preview payload conforming to the Execution Contract.
"""

import asyncio
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from loguru import logger


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
MAX_TIMEOUT_SECONDS = 60
MAX_OUTPUT_BYTES = 512_000  # 500 KB
WEB_SERVER_STARTUP_WAIT = 5  # seconds to wait for dev servers

# Standard-library modules (Python 3.9+) – imports from these never need pip
_STDLIB_MODULES: set = {
    "abc", "aifc", "argparse", "array", "ast", "asynchat", "asyncio",
    "asyncore", "atexit", "audioop", "base64", "bdb", "binascii",
    "binhex", "bisect", "builtins", "bz2", "calendar", "cgi", "cgitb",
    "chunk", "cmath", "cmd", "code", "codecs", "codeop", "collections",
    "colorsys", "compileall", "concurrent", "configparser", "contextlib",
    "contextvars", "copy", "copyreg", "cProfile", "crypt", "csv",
    "ctypes", "curses", "dataclasses", "datetime", "dbm", "decimal",
    "difflib", "dis", "distutils", "doctest", "email", "encodings",
    "enum", "errno", "faulthandler", "fcntl", "filecmp", "fileinput",
    "fnmatch", "formatter", "fractions", "ftplib", "functools", "gc",
    "getopt", "getpass", "gettext", "glob", "grp", "gzip", "hashlib",
    "heapq", "hmac", "html", "http", "idlelib", "imaplib", "imghdr",
    "imp", "importlib", "inspect", "io", "ipaddress", "itertools",
    "json", "keyword", "lib2to3", "linecache", "locale", "logging",
    "lzma", "mailbox", "mailcap", "marshal", "math", "mimetypes",
    "mmap", "modulefinder", "multiprocessing", "netrc", "nis", "nntplib",
    "numbers", "operator", "optparse", "os", "ossaudiodev", "parser",
    "pathlib", "pdb", "pickle", "pickletools", "pipes", "pkgutil",
    "platform", "plistlib", "poplib", "posix", "posixpath", "pprint",
    "profile", "pstats", "pty", "pwd", "py_compile", "pyclbr",
    "pydoc", "queue", "quopri", "random", "re", "readline",
    "reprlib", "resource", "rlcompleter", "runpy", "sched", "secrets",
    "select", "selectors", "shelve", "shlex", "shutil", "signal",
    "site", "smtpd", "smtplib", "sndhdr", "socket", "socketserver",
    "spwd", "sqlite3", "ssl", "stat", "statistics", "string",
    "stringprep", "struct", "subprocess", "sunau", "symtable", "sys",
    "sysconfig", "syslog", "tabnanny", "tarfile", "telnetlib", "tempfile",
    "termios", "test", "textwrap", "threading", "time", "timeit",
    "tkinter", "token", "tokenize", "trace", "traceback", "tracemalloc",
    "tty", "turtle", "turtledemo", "types", "typing", "unicodedata",
    "unittest", "urllib", "uu", "uuid", "venv", "warnings", "wave",
    "weakref", "webbrowser", "winreg", "winsound", "wsgiref", "xdrlib",
    "xml", "xmlrpc", "zipapp", "zipfile", "zipimport", "zlib",
    # common internal / special
    "_thread", "__future__", "typing_extensions",
}

# Map import names that differ from their PyPI package name
_IMPORT_TO_PACKAGE: Dict[str, str] = {
    "cv2": "opencv-python",
    "PIL": "Pillow",
    "sklearn": "scikit-learn",
    "skimage": "scikit-image",
    "bs4": "beautifulsoup4",
    "yaml": "pyyaml",
    "attr": "attrs",
    "gi": "PyGObject",
    "wx": "wxPython",
    "Crypto": "pycryptodome",
    "serial": "pyserial",
    "usb": "pyusb",
    "dateutil": "python-dateutil",
    "dotenv": "python-dotenv",
    "jose": "python-jose",
    "magic": "python-magic",
    "docx": "python-docx",
    "pptx": "python-pptx",
    "lxml": "lxml",
    "soupsieve": "soupsieve",
}

LANGUAGE_RUNNERS: Dict[str, Dict[str, Any]] = {
    "python": {
        "cmd": [sys.executable, "{entry}"],
        "file_ext": ".py",
        "dep_file": "requirements.txt",
        "dep_install": [sys.executable, "-m", "pip", "install", "-r", "requirements.txt", "--quiet"],
    },
    "javascript": {
        "cmd": ["node", "{entry}"],
        "file_ext": ".js",
        "dep_file": "package.json",
        "dep_install": ["npm", "install", "--silent"],
    },
    "typescript": {
        "cmd": ["npx", "ts-node", "{entry}"],
        "file_ext": ".ts",
        "dep_file": "package.json",
        "dep_install": ["npm", "install", "--silent"],
    },
    "java": {
        "cmd": ["java", "{entry}"],
        "file_ext": ".java",
        "compile": ["javac", "{entry}"],
    },
    "go": {
        "cmd": ["go", "run", "."],
        "file_ext": ".go",
        "dep_file": "go.mod",
        "dep_install": ["go", "mod", "tidy"],
    },
    "rust": {
        "file_ext": ".rs",
        "compile": ["rustc", "-o", "a.exe" if os.name == "nt" else "a.out", "{entry}"],
        "cmd": [".\\a.exe" if os.name == "nt" else "./a.out"],
    },
    "c": {
        "file_ext": ".c",
        "compile": ["gcc", "-o", "a.exe" if os.name == "nt" else "a.out", "{entry}"],
        "cmd": [".\\a.exe" if os.name == "nt" else "./a.out"],
    },
    "cpp": {
        "file_ext": ".cpp",
        "compile": ["g++", "-o", "a.exe" if os.name == "nt" else "a.out", "{entry}"],
        "cmd": [".\\a.exe" if os.name == "nt" else "./a.out"],
    },
    "shell": {
        "cmd": ["bash", "{entry}"],
        "file_ext": ".sh",
    },
    "html": {
        "cmd": [sys.executable, "-m", "http.server", "8080", "--directory", "."],
        "file_ext": ".html",
        "is_web": True,
    },
}

# Friendly install hints per language runtime
_INSTALL_HINTS: Dict[str, str] = {
    "node": "Install Node.js from https://nodejs.org/",
    "npm": "Install Node.js (includes npm) from https://nodejs.org/",
    "npx": "Install Node.js (includes npx) from https://nodejs.org/",
    "go": "Install Go from https://go.dev/dl/",
    "java": "Install JDK from https://adoptium.net/",
    "javac": "Install JDK from https://adoptium.net/",
    "rustc": "Install Rust from https://rustup.rs/",
    "cargo": "Install Rust from https://rustup.rs/",
    "gcc": "Install GCC (MinGW on Windows, or build-essential on Linux)",
    "g++": "Install G++ (MinGW on Windows, or build-essential on Linux)",
    "bash": "Install Git Bash or WSL on Windows",
    "ts-node": "Run: npm install -g ts-node typescript",
}

# ---------------------------------------------------------------------------
# Piston Remote Execution API (fallback for missing local runtimes)
# Supports 50+ languages — see https://github.com/engineer-man/piston
# ---------------------------------------------------------------------------
_PISTON_API_URL = "https://emkc.org/api/v2/piston/execute"
_PISTON_FALLBACK_URLS = [
    "https://emkc.org/api/v2/piston/execute",
    "https://piston-api.fly.dev/api/v2/execute",
]
_PISTON_MAX_RETRIES = 3
_PISTON_RETRY_DELAY = 1.0  # seconds between retries
_PISTON_LANGUAGE_MAP: Dict[str, str] = {
    "python": "python",
    "javascript": "javascript",
    "typescript": "typescript",
    "java": "java",
    "go": "go",
    "rust": "rust",
    "c": "c",
    "cpp": "c++",
    "shell": "bash",
    "csharp": "csharp",
    "ruby": "ruby",
    "php": "php",
    "swift": "swift",
    "kotlin": "kotlin",
    "scala": "scala",
    "perl": "perl",
    "lua": "lua",
    "r": "r",
}


class SandboxRunner:
    """
    Creates a temporary project directory, writes code files,
    installs dependencies, executes the project, captures stdout/stderr,
    and returns a structured preview payload.
    """

    def __init__(self, project_name: str = "devpilot_project"):
        self.project_name = project_name
        self._tmp_dir: Optional[str] = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    async def execute(
        self,
        files: List[Dict[str, Any]],
        language: str = "python",
        entry_point: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Cloud-first universal execution pipeline:
        1. Detect web projects → inline HTML preview (local)
        2. All other languages → execute via Piston cloud sandbox
        3. Fallback to local runtime only if cloud is unavailable
        """
        runner_cfg = LANGUAGE_RUNNERS.get(language, LANGUAGE_RUNNERS.get("python"))
        is_web = runner_cfg.get("is_web", False)

        # --- 1. Create sandbox and write files ---
        sandbox = self._create_sandbox()
        file_names = self._write_files(sandbox, files)

        # Resolve entry point
        if not entry_point:
            entry_point = self._resolve_entry_point(file_names, runner_cfg)

        entry_path = os.path.join(sandbox, entry_point) if entry_point else sandbox

        # --- 1b. Detect browser JS → switch to inline HTML preview ---
        if language in ("javascript", "typescript") and self._is_browser_js(files):
            html_entry = self._wrap_browser_js(sandbox, files, entry_point)
            language = "html"
            runner_cfg = LANGUAGE_RUNNERS["html"]
            is_web = True
            entry_point = html_entry
            entry_path = os.path.join(sandbox, entry_point)
            file_names.append(html_entry)
            logger.info("[Sandbox] Browser APIs detected — switched to HTML inline preview mode")

        # --- 2. Web projects → inline all assets and return HTML preview ---
        if is_web:
            inlined_html = self._inline_web_project(sandbox, entry_point)
            inlined_files = [f for f in file_names if f.endswith(('.js', '.ts', '.css', '.html'))]
            payload = self._build_payload(
                language=language,
                execution_type="web",
                files_generated=file_names,
                run_command=f"Inline preview ({len(inlined_files)} files, {len(inlined_html)} bytes)",
                preview_type="html",
                preview_content=inlined_html,
                status="success",
                stdout=f"\u2714 Web preview built successfully\nFiles inlined: {', '.join(inlined_files)}\nTotal size: {len(inlined_html)} bytes",
                stderr="",
            )
            self._cleanup(sandbox)
            return payload

        # --- 2b. Python → always run locally with automatic dep install ---
        # Piston cloud sandbox cannot install pip packages so Python with
        # third-party imports (pygame, requests, …) would always fail there.
        # Since the backend already runs Python, local execution is fastest
        # and most reliable for *all* Python code.
        if language == "python":
            self._auto_generate_requirements(sandbox, files)

            # Robust pip install with retry
            dep_path = os.path.join(sandbox, "requirements.txt")
            if os.path.exists(dep_path):
                dep_result = await self._subprocess_run(
                    [sys.executable, "-m", "pip", "install", "-r", dep_path, "--quiet"],
                    cwd=sandbox, timeout=120,
                )
                if dep_result.get("exit_code", 0) != 0:
                    logger.warning(
                        f"[Sandbox] pip install attempt 1 failed (exit {dep_result['exit_code']}): "
                        f"{dep_result.get('stderr', '')[:300]}"
                    )
                    # Retry verbose + no-cache for diagnostics
                    dep_result = await self._subprocess_run(
                        [sys.executable, "-m", "pip", "install", "-r", dep_path, "--no-cache-dir"],
                        cwd=sandbox, timeout=180,
                    )
                    if dep_result.get("exit_code", 0) != 0:
                        self._cleanup(sandbox)
                        pip_err = dep_result.get("stderr", "").strip()
                        return self._build_payload(
                            language=language,
                            execution_type="script",
                            files_generated=file_names,
                            run_command=f"pip install -r requirements.txt",
                            preview_type="text",
                            preview_content="",
                            status="failure",
                            stdout="",
                            stderr=(
                                f"⚠️ Failed to install required Python packages.\n\n"
                                f"{pip_err[:800]}\n\n"
                                f"💡 Try running manually:\n"
                                f"   pip install -r requirements.txt"
                            ),
                        )
                    logger.info("[Sandbox] pip install succeeded on retry")
                else:
                    logger.info("[Sandbox] pip install succeeded")

            # Execute the Python code
            result = await self._run_process(sandbox, runner_cfg, entry_path)
            status = "success" if result["exit_code"] == 0 else "failure"
            run_cmd = f"python {entry_point or 'main.py'}"

            payload = self._build_payload(
                language=language,
                execution_type="script",
                files_generated=file_names,
                run_command=run_cmd,
                preview_type="text",
                preview_content=result.get("stdout", ""),
                status=status,
                stdout=result.get("stdout", ""),
                stderr=result.get("stderr", ""),
            )
            self._cleanup(sandbox)
            return payload

        # --- 3. Non-web: execute via Piston cloud sandbox (universal) ---
        piston_result = await self._execute_via_piston(
            language, files, file_names, entry_point,
        )
        if piston_result and piston_result.get("execution_status") == "success":
            self._cleanup(sandbox)
            return piston_result

        # --- 4. Cloud failed or unavailable → try local runtime as fallback ---
        cloud_note = "failed" if piston_result else "unavailable"
        cloud_stderr = piston_result["logs"]["stderr"] if piston_result else ""
        logger.info(f"[Sandbox] Cloud {cloud_note}, falling back to local runtime for '{language}'")

        # Auto-generate dependency files if missing
        if language == "python":
            self._auto_generate_requirements(sandbox, files)
        elif language in ("javascript", "typescript"):
            self._auto_generate_package_json(sandbox, files)
        elif language == "go":
            go_mod_file = self._auto_generate_go_mod(sandbox, files)
            if go_mod_file and go_mod_file not in file_names:
                file_names.append(go_mod_file)

        # Install dependencies
        dep_log = await self._install_deps(sandbox, runner_cfg)

        # Check if local runtime is available
        missing = self._check_runtime(runner_cfg)
        if missing:
            # Try dependency error detection for cloud + local combo
            dep_hint = self._detect_dependency_error(
                language, cloud_stderr, missing["message"]
            ) if piston_result else None

            err_msg = dep_hint or (
                f"☁️ Cloud execution {'failed' if piston_result else 'is temporarily unavailable'}.\n"
                f"{missing['message']}"
            )
            if piston_result and not dep_hint and cloud_stderr:
                err_msg += f"\n\n☁️ Cloud error:\n{cloud_stderr.strip()[:500]}"

            self._cleanup(sandbox)
            return self._build_payload(
                language=language,
                execution_type="script",
                files_generated=file_names,
                run_command=missing["cmd"],
                preview_type="text",
                preview_content="",
                status="failure",
                stdout="",
                stderr=err_msg,
            )

        # Compile (if needed)
        compile_log = await self._compile(sandbox, entry_path, runner_cfg)
        if compile_log.get("exit_code", 0) != 0:
            self._cleanup(sandbox)
            return self._build_payload(
                language=language,
                execution_type="script",
                files_generated=file_names,
                run_command=" ".join(runner_cfg.get("compile", [])),
                preview_type="text",
                preview_content=compile_log.get("stderr", "Compilation failed"),
                status="failure",
                stdout=compile_log.get("stdout", ""),
                stderr=compile_log.get("stderr", ""),
            )

        # Run locally
        result = await self._run_process(sandbox, runner_cfg, entry_path)

        status = "success" if result["exit_code"] == 0 else "failure"
        run_cmd = self._format_run_cmd(runner_cfg, entry_point or "")
        stdout = result.get("stdout", "")
        stderr = result.get("stderr", "")

        # If both cloud AND local failed, provide enhanced dependency guidance
        if status == "failure" and piston_result:
            dep_hint = self._detect_dependency_error(
                language, cloud_stderr, stderr
            )
            if dep_hint:
                stderr = dep_hint

        # Tag local execution so user knows it ran locally
        if status == "success" and stdout:
            local_tag = f"\U0001f5a5\ufe0f Executed locally ({language})"
            separator = "\u2500" * 50
            stdout = f"{local_tag}\n{separator}\n{stdout}"

        payload = self._build_payload(
            language=language,
            execution_type="script",
            files_generated=file_names,
            run_command=run_cmd,
            preview_type="text",
            preview_content=result.get("stdout", ""),
            status=status,
            stdout=stdout,
            stderr=stderr,
        )

        self._cleanup(sandbox)
        return payload

    # ------------------------------------------------------------------
    # Sandbox helpers
    # ------------------------------------------------------------------
    def _create_sandbox(self) -> str:
        sandbox = tempfile.mkdtemp(prefix=f"devpilot_{self.project_name}_")
        logger.info(f"[Sandbox] Created: {sandbox}")
        return sandbox

    def _write_files(self, sandbox: str, files: List[Dict[str, Any]]) -> List[str]:
        names: List[str] = []
        for f in files:
            filename = f.get("filename", f"file_{uuid.uuid4().hex[:6]}.py")
            code = f.get("code", "")

            filepath = os.path.join(sandbox, filename)
            os.makedirs(os.path.dirname(filepath), exist_ok=True)

            with open(filepath, "w", encoding="utf-8") as fh:
                fh.write(code)

            names.append(filename)
            logger.debug(f"[Sandbox] Wrote {filename} ({len(code)} bytes)")
        return names

    def _resolve_entry_point(
        self, file_names: List[str], runner_cfg: Dict[str, Any]
    ) -> str:
        """Pick the best entry-point file."""
        # Priority order: main.*, app.*, index.*, first file
        preferred = ["main", "app", "index", "server"]
        ext = runner_cfg.get("file_ext", ".py")

        for prefix in preferred:
            candidate = f"{prefix}{ext}"
            if candidate in file_names:
                return candidate

        return file_names[0] if file_names else f"main{ext}"

    def _cleanup(self, sandbox: str):
        try:
            shutil.rmtree(sandbox, ignore_errors=True)
            logger.debug(f"[Sandbox] Cleaned up {sandbox}")
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Runtime availability check
    # ------------------------------------------------------------------
    @staticmethod
    def _check_runtime(runner_cfg: Dict[str, Any]) -> Optional[Dict[str, str]]:
        """Check if the required runtime binaries are available on PATH.
        Returns None if OK, or a dict with 'cmd' and 'message' if missing.
        Checks both the compile and run commands, skipping compiled outputs
        (paths starting with ./ or .\\) and the Python interpreter."""
        for key in ("compile", "cmd"):
            cmd_template = runner_cfg.get(key)
            if not cmd_template:
                continue

            binary = cmd_template[0]

            # Python is always available (we use sys.executable)
            if binary == sys.executable:
                continue

            # Skip compiled output binaries (./a.out, .\a.exe)
            if binary.startswith("./") or binary.startswith(".\\"):
                continue

            if shutil.which(binary) is not None:
                continue

            hint = _INSTALL_HINTS.get(binary, f"Please install '{binary}' and add it to your PATH")
            full_cmd = " ".join(part for part in cmd_template if "{entry}" not in part)
            return {
                "cmd": full_cmd,
                "message": (
                    f"⚠️ Runtime not found: '{binary}' is not installed or not on PATH.\n\n"
                    f"💡 {hint}\n\n"
                    f"After installing, restart the backend server and try again."
                ),
            }
        return None

    # ------------------------------------------------------------------
    # Piston cloud execution (universal fallback)
    # ------------------------------------------------------------------
    async def _execute_via_piston(
        self,
        language: str,
        files: List[Dict[str, Any]],
        file_names: List[str],
        entry_point: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Execute code via Piston cloud API when local runtime is unavailable.

        Returns a structured payload on success, or None if the API is
        unreachable or the language is unsupported.
        """
        piston_lang = _PISTON_LANGUAGE_MAP.get(language)
        if not piston_lang:
            logger.warning(f"[Piston] Language '{language}' not supported by cloud API")
            return None

        # Build file list — entry point first (Piston executes first file)
        piston_files: List[Dict[str, str]] = []
        for f in files:
            fn = f.get("filename", "")
            code = f.get("code", "")
            if code.strip():
                piston_files.append({"name": fn, "content": code})

        if not piston_files:
            return None

        if entry_point:
            piston_files.sort(key=lambda x: (0 if x["name"] == entry_point else 1))

        # For Go with external imports, include a go.mod so the sandbox
        # knows this is a module (may help with some runtimes).
        if piston_lang == "go":
            go_mod = self._generate_go_mod_content(files)
            if go_mod:
                piston_files.append({"name": "go.mod", "content": go_mod})
                logger.info("[Piston] Added go.mod for Go external imports")

        body = {
            "language": piston_lang,
            "version": "*",
            "files": piston_files,
        }

        try:
            import httpx  # lazy import — already in requirements.txt

            data = None
            last_error = None

            for attempt in range(_PISTON_MAX_RETRIES):
                for api_url in _PISTON_FALLBACK_URLS:
                    try:
                        async with httpx.AsyncClient(timeout=30.0) as client:
                            resp = await client.post(api_url, json=body)
                            if resp.status_code == 200:
                                data = resp.json()
                                break
                            else:
                                last_error = f"HTTP {resp.status_code}: {resp.text[:200]}"
                                logger.warning(f"[Piston] {api_url} → {last_error}")
                    except Exception as exc:
                        last_error = str(exc)
                        logger.debug(f"[Piston] {api_url} attempt {attempt + 1} failed: {exc}")
                        continue
                if data:
                    break
                # Wait before retrying (exponential backoff)
                if attempt < _PISTON_MAX_RETRIES - 1:
                    await asyncio.sleep(_PISTON_RETRY_DELAY * (attempt + 1))

            if not data:
                logger.warning(f"[Piston] All {_PISTON_MAX_RETRIES} attempts failed: {last_error}")
                return None

        except Exception as exc:
            logger.warning(f"[Piston] Request failed: {exc}")
            return None

        # --- Parse Piston response ---
        run_data = data.get("run", {})
        compile_data = data.get("compile")  # None for interpreted languages
        version = data.get("version", "")

        stdout = run_data.get("stdout", "") or ""
        stderr = run_data.get("stderr", "") or ""
        exit_code = run_data.get("code", 0)
        if exit_code is None:
            exit_code = 0

        # Prepend compile errors if compilation failed
        if compile_data and compile_data.get("code", 0) != 0:
            comp_err = compile_data.get("stderr", "") or compile_data.get("output", "")
            if comp_err:
                stderr = f"Compilation Error:\n{comp_err}\n{stderr}".strip()
            exit_code = compile_data["code"]

        status = "success" if exit_code == 0 else "failure"
        cloud_tag = f"\u2601\ufe0f Executed via cloud sandbox ({piston_lang} {version})".strip()
        run_cmd = f"piston run {piston_lang} {version}".strip()

        # Prepend a cloud label so the user knows it ran remotely
        separator = "\u2500" * 50
        display_stdout = (
            f"{cloud_tag}\n{separator}\n{stdout}" if stdout else cloud_tag
        )

        logger.info(f"[Piston] {piston_lang} {version} \u2192 exit {exit_code}")

        return self._build_payload(
            language=language,
            execution_type="script",
            files_generated=file_names,
            run_command=run_cmd,
            preview_type="text",
            preview_content=stdout if status == "success" else stderr,
            status=status,
            stdout=display_stdout,
            stderr=stderr,
        )

    # ------------------------------------------------------------------
    # Browser JS detection & HTML wrapping
    # ------------------------------------------------------------------
    _BROWSER_APIS = {
        "document.", "document,", "window.", "window,",
        "document[", "window[",
        "getElementById", "querySelector", "querySelectorAll",
        "createElement", "appendChild", "innerHTML", "textContent",
        "addEventListener", "removeEventListener",
        "getContext(", "requestAnimationFrame", "cancelAnimationFrame",
        "localStorage", "sessionStorage",
        "alert(", "confirm(", "prompt(",
        "new Image(", "new Audio(",
        "navigator.", "location.", "history.",
        "DOMContentLoaded", "getBoundingClientRect",
    }

    @classmethod
    def _is_browser_js(cls, files: List[Dict[str, Any]]) -> bool:
        """Return True if any JS file uses browser-specific DOM/Window APIs."""
        for f in files:
            fn = f.get("filename", "")
            if not (fn.endswith(".js") or fn.endswith(".ts") or fn.endswith(".jsx")):
                continue
            code = f.get("code", "")
            for api in cls._BROWSER_APIS:
                if api in code:
                    return True
        return False

    @staticmethod
    def _wrap_browser_js(
        sandbox: str, files: List[Dict[str, Any]], entry: str
    ) -> str:
        """Generate an index.html that loads the JS entry file via <script>."""
        # Collect all JS files as script tags
        js_files = [
            f.get("filename", "")
            for f in files
            if f.get("filename", "").endswith((".js", ".ts", ".jsx"))
        ]
        # Put entry file last so other modules are available
        if entry in js_files:
            js_files.remove(entry)
            js_files.append(entry)

        scripts = "\n    ".join(
            f'<script src="{fn}"></script>' for fn in js_files
        )

        # Collect CSS files
        css_files = [
            f.get("filename", "")
            for f in files
            if f.get("filename", "").endswith(".css")
        ]
        styles = "\n    ".join(
            f'<link rel="stylesheet" href="{fn}">' for fn in css_files
        )

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>DevPilot Preview</title>
    {styles}
    <style>
        body {{ margin: 0; overflow: hidden; background: #000; }}
        canvas {{ display: block; margin: 0 auto; }}
    </style>
</head>
<body>
    <canvas id="gameCanvas"></canvas>
    {scripts}
</body>
</html>"""
        html_path = os.path.join(sandbox, "index.html")
        with open(html_path, "w", encoding="utf-8") as fh:
            fh.write(html)
        logger.debug(f"[Sandbox] Generated HTML wrapper: index.html")
        return "index.html"

    # ------------------------------------------------------------------
    # Auto-generate package.json for Node.js ESM projects
    # ------------------------------------------------------------------
    @staticmethod
    def _auto_generate_package_json(
        sandbox: str, files: List[Dict[str, Any]]
    ) -> None:
        """Create a minimal package.json with type:module if ESM syntax is
        detected and no package.json was provided."""
        pkg_path = os.path.join(sandbox, "package.json")
        if os.path.exists(pkg_path):
            return  # Already provided

        esm_markers = ("import ", "export ", "export{", "from '",'from "')
        needs_esm = False
        for f in files:
            fn = f.get("filename", "")
            if fn.endswith((".js", ".mjs")):
                code = f.get("code", "")
                for marker in esm_markers:
                    if marker in code:
                        needs_esm = True
                        break
            if needs_esm:
                break

        if not needs_esm:
            return

        pkg = json.dumps(
            {"name": "devpilot-preview", "version": "1.0.0", "type": "module"},
            indent=2,
        )
        with open(pkg_path, "w", encoding="utf-8") as fh:
            fh.write(pkg + "\n")
        logger.info("[Sandbox] Auto-generated package.json with type:module")

    # ------------------------------------------------------------------
    # Go external import detection & go.mod generation
    # ------------------------------------------------------------------
    @staticmethod
    def _extract_go_external_imports(code: str) -> List[str]:
        """Extract external Go module import paths (github.com/..., golang.org/...)."""
        import re
        imports: List[str] = []
        # Single import: import "github.com/pkg"
        for m in re.finditer(r'import\s+"([^"]+)"', code):
            path = m.group(1)
            first_seg = path.split("/")[0]
            if "." in first_seg:  # domain-based = external
                imports.append(path)
        # Grouped import: import ( "github.com/pkg" )
        for block in re.finditer(r'import\s*\((.*?)\)', code, re.DOTALL):
            for m in re.finditer(r'"([^"]+)"', block.group(1)):
                path = m.group(1)
                first_seg = path.split("/")[0]
                if "." in first_seg:
                    imports.append(path)
        return list(set(imports))

    def _auto_generate_go_mod(
        self, sandbox: str, files: List[Dict[str, Any]]
    ) -> Optional[str]:
        """Generate go.mod for Go files if external imports are detected.
        Returns the filename ('go.mod') if created, else None."""
        go_mod_path = os.path.join(sandbox, "go.mod")
        if os.path.exists(go_mod_path):
            return None  # Already provided

        ext_imports: List[str] = []
        for f in files:
            if f.get("filename", "").endswith(".go"):
                ext_imports.extend(
                    self._extract_go_external_imports(f.get("code", ""))
                )

        if not ext_imports:
            return None

        # Minimal go.mod — `go mod tidy` (local) resolves exact versions
        go_mod = "module devpilot-preview\n\ngo 1.21\n"
        with open(go_mod_path, "w", encoding="utf-8") as fh:
            fh.write(go_mod)

        logger.info(
            f"[Sandbox] Generated go.mod — {len(ext_imports)} external import(s) detected: "
            f"{', '.join(ext_imports[:5])}"
        )
        return "go.mod"

    @staticmethod
    def _generate_go_mod_content(files: List[Dict[str, Any]]) -> Optional[str]:
        """Return go.mod content string for Piston file list, or None."""
        ext_imports: List[str] = []
        for f in files:
            if f.get("filename", "").endswith(".go"):
                ext_imports.extend(
                    SandboxRunner._extract_go_external_imports(f.get("code", ""))
                )
        if not ext_imports:
            return None
        return "module devpilot-preview\n\ngo 1.16\n"

    # ------------------------------------------------------------------
    # Dependency error detection
    # ------------------------------------------------------------------
    _DEPENDENCY_ERROR_PATTERNS: Dict[str, List[str]] = {
        "go": ["missing go.sum", "cannot find package", "no required module provides",
               "go mod download", "unrecognized import path"],
        "python": ["ModuleNotFoundError", "ImportError", "No module named"],
        "javascript": ["Cannot find module", "MODULE_NOT_FOUND", "ERR_MODULE_NOT_FOUND"],
        "typescript": ["Cannot find module", "MODULE_NOT_FOUND"],
        "java": ["package does not exist", "cannot find symbol"],
        "rust": ["could not find", "unresolved import", "perhaps a missing crate"],
        "csharp": ["The type or namespace", "are you missing"],
    }

    _DEPENDENCY_HINTS: Dict[str, str] = {
        "go": "Install Go from https://go.dev/dl/ — then run: go mod tidy && go run .",
        "python": "Run: pip install <package_name>",
        "javascript": "Run: npm install <package_name>",
        "typescript": "Run: npm install <package_name>",
        "java": "Add the missing dependency to your pom.xml or build.gradle",
        "rust": "Add the missing crate to Cargo.toml",
    }

    @classmethod
    def _detect_dependency_error(
        cls, language: str, cloud_stderr: str, local_stderr: str
    ) -> Optional[str]:
        """If both cloud and local failed due to missing packages, return
        a user-friendly explanation.  Otherwise return None."""
        combined = f"{cloud_stderr}\n{local_stderr}".lower()
        patterns = cls._DEPENDENCY_ERROR_PATTERNS.get(language, [])

        if not any(p.lower() in combined for p in patterns):
            return None

        hint = cls._DEPENDENCY_HINTS.get(
            language, "Install the required packages locally"
        )

        parts = [
            f"⚠️ This {language} program requires external packages that aren't "
            f"available in the cloud sandbox.\n",
        ]
        if cloud_stderr.strip():
            parts.append(f"☁️ Cloud error:\n{cloud_stderr.strip()[:500]}\n")
        if local_stderr.strip():
            parts.append(f"🖥️ Local error:\n{local_stderr.strip()[:500]}\n")
        parts.append(f"💡 To run locally: {hint}")
        return "\n".join(parts)

    # ------------------------------------------------------------------
    # Auto-detect third-party imports and generate requirements.txt
    # ------------------------------------------------------------------
    @staticmethod
    def _extract_imports(code: str) -> set:
        """Extract top-level module names from Python source code."""
        modules: set = set()
        for line in code.splitlines():
            stripped = line.strip()
            # import foo, bar
            if stripped.startswith("import ") and "from" not in stripped:
                parts = stripped[len("import "):].split(",")
                for p in parts:
                    mod = p.strip().split(".")[0].split(" as ")[0].strip()
                    if mod:
                        modules.add(mod)
            # from foo import bar
            elif stripped.startswith("from ") and "import" in stripped:
                mod = stripped[len("from "):].split("import")[0].strip().split(".")[0]
                if mod and not mod.startswith("."):
                    modules.add(mod)
        return modules

    def _auto_generate_requirements(self, sandbox: str, files: List[Dict[str, Any]]) -> None:
        """Scan Python files for third-party imports and write requirements.txt
        if one doesn't already exist in the sandbox."""
        req_path = os.path.join(sandbox, "requirements.txt")
        if os.path.exists(req_path):
            return  # User/LLM already provided one

        all_imports: set = set()
        for f in files:
            if f.get("filename", "").endswith(".py"):
                all_imports |= self._extract_imports(f.get("code", ""))

        # Filter out stdlib and local project files
        local_modules = {
            os.path.splitext(f.get("filename", ""))[0]
            for f in files
            if f.get("filename", "").endswith(".py")
        }
        third_party = all_imports - _STDLIB_MODULES - local_modules

        if not third_party:
            return

        # Map import names to pip package names
        packages = sorted(
            _IMPORT_TO_PACKAGE.get(mod, mod) for mod in third_party
        )

        with open(req_path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(packages) + "\n")

        logger.info(f"[Sandbox] Auto-generated requirements.txt: {packages}")

    # ------------------------------------------------------------------
    # Dependency installation
    # ------------------------------------------------------------------
    async def _install_deps(
        self, sandbox: str, runner_cfg: Dict[str, Any]
    ) -> Dict[str, Any]:
        dep_file = runner_cfg.get("dep_file")
        dep_install = runner_cfg.get("dep_install")

        if not dep_file or not dep_install:
            return {"exit_code": 0}

        dep_path = os.path.join(sandbox, dep_file)
        if not os.path.exists(dep_path):
            return {"exit_code": 0}

        logger.info(f"[Sandbox] Installing deps via: {' '.join(dep_install)}")
        return await self._subprocess_run(dep_install, cwd=sandbox, timeout=120)

    # ------------------------------------------------------------------
    # Compilation
    # ------------------------------------------------------------------
    async def _compile(
        self, sandbox: str, entry_path: str, runner_cfg: Dict[str, Any]
    ) -> Dict[str, Any]:
        compile_cmd_template = runner_cfg.get("compile")
        if not compile_cmd_template:
            return {"exit_code": 0}

        cmd = [
            part.replace("{entry}", entry_path) for part in compile_cmd_template
        ]
        logger.info(f"[Sandbox] Compiling: {' '.join(cmd)}")
        return await self._subprocess_run(cmd, cwd=sandbox)

    # ------------------------------------------------------------------
    # Process execution (scripts)
    # ------------------------------------------------------------------
    async def _run_process(
        self, sandbox: str, runner_cfg: Dict[str, Any], entry_path: str
    ) -> Dict[str, Any]:
        cmd_template = runner_cfg.get("cmd", ["echo", "no runner configured"])
        cmd = [part.replace("{entry}", entry_path) for part in cmd_template]

        # Windows resolves executable path BEFORE applying cwd to child;
        # expand relative executables (./a.out, .\a.exe) to absolute paths.
        if cmd and (cmd[0].startswith("./") or cmd[0].startswith(".\\")):
            cmd[0] = os.path.join(sandbox, cmd[0].lstrip("./\\"))

        logger.info(f"[Sandbox] Running: {' '.join(cmd)}")
        result = await self._subprocess_run(cmd, cwd=sandbox)
        return result

    # ------------------------------------------------------------------
    # Web project inliner — produces self-contained HTML for iframe preview
    # ------------------------------------------------------------------
    @staticmethod
    def _inline_web_project(sandbox: str, entry_point: str) -> str:
        """Read all files in the sandbox and produce a single self-contained
        HTML document with all JS/CSS inlined, suitable for iframe srcdoc."""
        html_file = entry_point if entry_point.endswith(".html") else "index.html"
        html_path = os.path.join(sandbox, html_file)

        if not os.path.exists(html_path):
            # Fallback: list what we have
            return f"<html><body><pre>No HTML entry ({html_file}) found.</pre></body></html>"

        with open(html_path, "r", encoding="utf-8") as fh:
            html = fh.read()

        # Inline <link rel="stylesheet" href="X"> → <style>...content...</style>
        import re
        def _inline_css(match: re.Match) -> str:
            href = match.group(1)
            css_path = os.path.join(sandbox, href)
            if os.path.exists(css_path):
                with open(css_path, "r", encoding="utf-8") as f:
                    return f"<style>\n{f.read()}\n</style>"
            return match.group(0)  # leave as-is if file missing

        html = re.sub(
            r'<link\s+rel=["\']stylesheet["\']\s+href=["\']([^"\'>]+)["\'][^>]*/?>',
            _inline_css, html, flags=re.IGNORECASE,
        )

        # Inline <script src="X"></script> → <script>...content...</script>
        def _inline_js(match: re.Match) -> str:
            src = match.group(1)
            js_path = os.path.join(sandbox, src)
            if os.path.exists(js_path):
                with open(js_path, "r", encoding="utf-8") as f:
                    return f"<script>\n{f.read()}\n</script>"
            return match.group(0)

        html = re.sub(
            r'<script\s+src=["\']([^"\'>]+)["\'][^>]*>\s*</script>',
            _inline_js, html, flags=re.IGNORECASE,
        )

        logger.info(f"[Sandbox] Inlined web project → {len(html)} bytes")
        return html

    # ------------------------------------------------------------------
    # Low-level subprocess helper (thread-based for Windows compatibility)
    # ------------------------------------------------------------------
    async def _subprocess_run(
        self,
        cmd: List[str],
        cwd: str,
        timeout: int = MAX_TIMEOUT_SECONDS,
    ) -> Dict[str, Any]:
        """Run a command via subprocess.run in a thread pool.

        Using subprocess.run instead of asyncio.create_subprocess_exec
        because the latter requires ProactorEventLoop on Windows, but
        uvicorn uses SelectorEventLoop which doesn't support subprocess.
        Running in a thread keeps the async server responsive.
        """
        def _run_sync() -> Dict[str, Any]:
            try:
                # Force UTF-8 encoding for subprocess output on Windows
                # (avoids cp1252 UnicodeEncodeError on emoji / non-ASCII chars)
                env = os.environ.copy()
                env["PYTHONUTF8"] = "1"
                env["PYTHONIOENCODING"] = "utf-8"
                result = subprocess.run(
                    cmd,
                    cwd=cwd,
                    capture_output=True,
                    timeout=timeout,
                    env=env,
                )
                return {
                    "exit_code": result.returncode,
                    "stdout": result.stdout.decode(errors="replace")[:MAX_OUTPUT_BYTES],
                    "stderr": result.stderr.decode(errors="replace")[:MAX_OUTPUT_BYTES],
                }
            except subprocess.TimeoutExpired:
                return {
                    "exit_code": -1,
                    "stdout": "",
                    "stderr": f"Execution timed out after {timeout}s",
                }
            except FileNotFoundError as e:
                return {
                    "exit_code": 127,
                    "stdout": "",
                    "stderr": f"Command not found: {cmd[0]} ({e})",
                }
            except Exception as e:
                return {"exit_code": 1, "stdout": "", "stderr": str(e)}

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, _run_sync)

    # ------------------------------------------------------------------
    # Payload builder
    # ------------------------------------------------------------------
    @staticmethod
    def _build_payload(
        language: str,
        execution_type: str,
        files_generated: List[str],
        run_command: str,
        preview_type: str,
        preview_content: str,
        status: str,
        stdout: str,
        stderr: str,
    ) -> Dict[str, Any]:
        return {
            "language": language,
            "execution_type": execution_type,
            "files_generated": files_generated,
            "run_command": run_command,
            "preview": {
                "type": preview_type,
                "content": preview_content,
            },
            "execution_status": status,
            "logs": {
                "stdout": stdout,
                "stderr": stderr,
            },
        }

    @staticmethod
    def _format_run_cmd(runner_cfg: Dict[str, Any], entry: str) -> str:
        cmd = runner_cfg.get("cmd", [])
        return " ".join(part.replace("{entry}", entry) for part in cmd)
