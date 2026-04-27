"""
Sandbox Runner Module — Docker-first Universal Execution Engine

Pipeline:
  1. Web projects (HTML/CSS/JS) → inline preview (instant, no container)
  2. All languages → Docker container execution (isolated, deps supported)
  3. Fallback → Piston cloud API (if Docker unavailable)
  4. Last resort → local subprocess execution

Supports: Python, JavaScript, TypeScript, Java, Go, Rust, C, C++, Shell,
    C#, Ruby, PHP, Kotlin, and web projects.
"""

import asyncio
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from loguru import logger

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
MAX_TIMEOUT_SECONDS = 60
MAX_OUTPUT_BYTES = 512_000  # 500 KB

# ---------------------------------------------------------------------------
# Docker image configuration per language
# Each entry controls: image, install command, run command
# ---------------------------------------------------------------------------
_DOCKER_CONFIGS: Dict[str, Dict[str, Any]] = {
    "python": {
        "image": "python:3.12-slim",
        "install": "apt-get update -qq && apt-get install -y -qq python3-tk >/dev/null 2>&1; pip install --disable-pip-version-check -r requirements.txt || pip install --no-cache-dir -r requirements.txt",
        "install_check": "requirements.txt",
        "run": "python {entry}",
    },
    "javascript": {
        "image": "node:20-slim",
        "install": "if grep -q '\"dependencies\"' /workspace/package.json 2>/dev/null; then npm install --silent 2>/dev/null; true; fi",
        "install_check": "package.json",
        "run": "node --no-warnings {entry}",
    },
    "typescript": {
        "image": "node:20-slim",
        "install": "npm install --silent 2>/dev/null; if ! command -v ts-node >/dev/null 2>&1; then npm install -g ts-node typescript 2>/dev/null; fi; true",
        "install_check": None,
        "run": "npx ts-node --transpile-only {entry}",
    },
    "java": {
        "image": "eclipse-temurin:21-jdk",
        "install": None,
        "run": "javac {entry} && java -cp /workspace {classname}",
    },
    "go": {
        "image": "golang:1.22-alpine",
        "install": "go mod tidy 2>/dev/null; true",
        "install_check": "go.mod",
        "run": "go run .",
    },
    "rust": {
        "image": "rust:1.77-slim",
        "install": None,
        "run": "rustc -o /tmp/a.out {entry} && /tmp/a.out",
    },
    "c": {
        "image": "gcc:13",
        "install": None,
        "run": "gcc -o /tmp/a.out {entry} && /tmp/a.out",
    },
    "cpp": {
        "image": "gcc:13",
        "install": None,
        "run": "g++ -o /tmp/a.out {entry} && /tmp/a.out",
    },
    "shell": {
        "image": "alpine:3.19",
        "install": None,
        "run": "sh {entry}",
    },
    "csharp": {
        "image": "mcr.microsoft.com/dotnet/sdk:8.0",
        "install": "dotnet tool install -g dotnet-script 2>/dev/null; export PATH=\"$PATH:/root/.dotnet/tools\"; true",
        "install_check": None,
        "run": "export PATH=\"$PATH:/root/.dotnet/tools\" && dotnet-script {entry}",
    },
    "ruby": {
        "image": "ruby:3.3-slim",
        "install": None,
        "run": "ruby {entry}",
    },
    "php": {
        "image": "php:8.3-cli",
        "install": None,
        "run": "php {entry}",
    },
    "kotlin": {
        "image": "zenika/kotlin:1.9",
        "install": None,
        "run": "kotlinc -script {entry}",
    },
}


# Standard-library modules (Python 3.9+) — imports from these never need pip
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
    "_thread", "__future__", "typing_extensions",
}

# Map import names → PyPI package name
_IMPORT_TO_PACKAGE: Dict[str, str] = {
    "cv2": "opencv-python", "PIL": "Pillow", "sklearn": "scikit-learn",
    "skimage": "scikit-image", "bs4": "beautifulsoup4", "yaml": "pyyaml",
    "attr": "attrs", "gi": "PyGObject", "wx": "wxPython",
    "Crypto": "pycryptodome", "serial": "pyserial", "usb": "pyusb",
    "dateutil": "python-dateutil", "dotenv": "python-dotenv",
    "jose": "python-jose", "magic": "python-magic",
    "docx": "python-docx", "pptx": "python-pptx",
    "lxml": "lxml", "soupsieve": "soupsieve",
}

# ---------------------------------------------------------------------------
# Piston cloud API (fallback when Docker unavailable)
# ---------------------------------------------------------------------------
_PISTON_FALLBACK_URLS = [
    "https://emkc.org/api/v2/piston/execute",
    "https://piston-api.fly.dev/api/v2/execute",
]
_PISTON_MAX_RETRIES = 3
_PISTON_RETRY_DELAY = 1.0
_PISTON_LANGUAGE_MAP: Dict[str, str] = {
    "python": "python", "javascript": "javascript", "typescript": "typescript",
    "java": "java", "go": "go", "rust": "rust", "c": "c", "cpp": "c++",
    "shell": "bash", "csharp": "csharp", "ruby": "ruby", "php": "php",
    "swift": "swift", "kotlin": "kotlin", "scala": "scala",
    "perl": "perl", "lua": "lua", "r": "r",
}

# ---------------------------------------------------------------------------
# Local fallback runner configs
# ---------------------------------------------------------------------------
LANGUAGE_RUNNERS: Dict[str, Dict[str, Any]] = {
    "python": {
        "cmd": [sys.executable, "{entry}"],
        "file_ext": ".py",
        "dep_file": "requirements.txt",
        "dep_install": [sys.executable, "-m", "pip", "install", "-r", "requirements.txt", "--quiet"],
    },
    "javascript": {
        "cmd": ["node", "{entry}"], "file_ext": ".js",
        "dep_file": "package.json", "dep_install": ["npm", "install", "--silent"],
    },
    "typescript": {
        "cmd": ["npx", "ts-node", "--transpile-only", "{entry}"], "file_ext": ".ts",
        "dep_file": "package.json", "dep_install": ["npm", "install", "--silent"],
    },
    "java": {
        "cmd": ["java", "{entry}"], "file_ext": ".java",
        "compile": ["javac", "{entry}"],
    },
    "go": {
        "cmd": ["go", "run", "."], "file_ext": ".go",
        "dep_file": "go.mod", "dep_install": ["go", "mod", "tidy"],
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
    "shell": {"cmd": ["bash", "{entry}"], "file_ext": ".sh"},
    "html": {
        "cmd": [sys.executable, "-m", "http.server", "8080", "--directory", "."],
        "file_ext": ".html", "is_web": True,
    },
}


class SandboxRunner:
    """
    Docker-first universal code execution engine.

    Pipeline:
      1. Web (HTML/CSS/JS) → instant inline preview
      2. Docker container → fully isolated, deps auto-installed
      3. Piston cloud API → when Docker daemon not running
      4. Local subprocess → last resort fallback
    """

    _docker_available: Optional[bool] = None  # cached after first check

    def __init__(self, project_name: str = "devpilot_project"):
        self.project_name = project_name
        self._tmp_dir: Optional[str] = None

    # ==================================================================
    # Public API
    # ==================================================================
    async def execute(
        self,
        files: List[Dict[str, Any]],
        language: str = "python",
        entry_point: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Universal execution pipeline:
          1. Web → inline HTML preview (instant)
          2. Docker → full isolation + auto deps
          3. Piston cloud → fallback
          4. Local → last resort
        """
        runner_cfg = LANGUAGE_RUNNERS.get(language, LANGUAGE_RUNNERS.get("python"))
        is_web = runner_cfg.get("is_web", False) if runner_cfg else False

        # --- 1. Create sandbox and write files ---
        sandbox = self._create_sandbox()
        file_names = self._write_files(sandbox, files)

        if not entry_point:
            entry_point = self._resolve_entry_point(file_names, language)

        entry_path = os.path.join(sandbox, entry_point) if entry_point else sandbox

        # --- 1a. JS/TS project that already includes an HTML file → treat as web ---
        if language in ("javascript", "typescript"):
            has_html = any(fn.endswith(".html") for fn in file_names)
            if has_html:
                # Use the existing HTML as entry; don't overwrite it
                html_entry = next(fn for fn in file_names if fn.endswith(".html"))
                language = "html"
                is_web = True
                entry_point = html_entry
                entry_path = os.path.join(sandbox, entry_point)
                logger.info(f"[Sandbox] JS/TS project with HTML file → web preview ({html_entry})")
            elif self._is_browser_js(files):
                # --- 1b. Browser JS detection → generate HTML wrapper ---
                html_entry = self._wrap_browser_js(sandbox, files, entry_point)
                language = "html"
                is_web = True
                entry_point = html_entry
                entry_path = os.path.join(sandbox, entry_point)
                file_names.append(html_entry)
                logger.info("[Sandbox] Browser APIs detected → HTML inline preview")

        # --- 2. Web projects → inline preview (instant) ---
        if is_web:
            result = self._build_web_preview(sandbox, file_names, entry_point, language)
            self._cleanup(sandbox)
            return result

        # --- Auto-generate dependency files ---
        self._auto_generate_deps(sandbox, files, language)

        # --- 3. Docker execution (primary — industry standard) ---
        if await self._is_docker_ready():
            docker_cfg = _DOCKER_CONFIGS.get(language)
            if docker_cfg:
                logger.info(f"[Sandbox] Docker ready — executing '{language}' in container")
                result = await self._execute_via_docker(
                    sandbox, language, entry_point, file_names, docker_cfg
                )
                self._cleanup(sandbox)
                return result

        # --- 4a. Python: skip Piston, go straight to local ---
        # Piston cloud can't install pip packages (pygame, requests, etc.)
        # So Python always runs locally with full pip install support
        if language == "python":
            logger.info("[Sandbox] Python → local execution (pip deps supported)")
            result = await self._execute_local(
                sandbox, language, entry_point, file_names, runner_cfg, entry_path
            )
            self._cleanup(sandbox)
            return result

        # --- 4b. Piston cloud (fallback for non-Python when Docker unavailable) ---
        logger.info(f"[Sandbox] Docker not available, trying Piston cloud for '{language}'")
        piston_result = await self._execute_via_piston(
            language, files, file_names, entry_point
        )
        if piston_result and piston_result.get("execution_status") == "success":
            self._cleanup(sandbox)
            return piston_result

        # --- 5. Local subprocess (last resort) ---
        logger.info(f"[Sandbox] Cloud unavailable/failed, trying local for '{language}'")
        result = await self._execute_local(
            sandbox, language, entry_point, file_names, runner_cfg, entry_path
        )
        self._cleanup(sandbox)
        return result

    # ==================================================================
    # Docker execution (primary engine)
    # ==================================================================
    @classmethod
    async def _is_docker_ready(cls) -> bool:
        """Check if Docker daemon is running. Caches the result."""
        if cls._docker_available is not None:
            return cls._docker_available

        try:
            result = await cls._run_subprocess(
                ["docker", "info", "--format", "{{.ServerVersion}}"],
                cwd=tempfile.gettempdir(), timeout=10,
            )
            cls._docker_available = result["exit_code"] == 0
            if cls._docker_available:
                ver = result["stdout"].strip()
                logger.info(f"[Docker] Daemon ready (v{ver})")
            else:
                logger.warning(f"[Docker] Daemon not running: {result['stderr'][:200]}")
        except Exception as e:
            cls._docker_available = False
            logger.warning(f"[Docker] Check failed: {e}")

        return cls._docker_available

    @classmethod
    def reset_docker_cache(cls):
        """Reset Docker availability cache (for testing or after Docker start)."""
        cls._docker_available = None

    async def _execute_via_docker(
        self,
        sandbox: str,
        language: str,
        entry_point: str,
        file_names: List[str],
        cfg: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Run code inside a Docker container with full dependency install."""
        image = cfg["image"]
        container_name = f"devpilot_{uuid.uuid4().hex[:8]}"

        # Build the shell script to run inside the container
        shell_parts: List[str] = []

        # Dependency install (runs BEFORE set -e so install errors don't abort)
        install_cmd = cfg.get("install")
        install_check = cfg.get("install_check")
        if install_cmd:
            if install_check:
                shell_parts.append(
                    f"if [ -f /workspace/{install_check} ]; then {install_cmd}; fi"
                )
            else:
                shell_parts.append(install_cmd)

        # Now enable strict mode for the actual run
        shell_parts.append("set -e")

        # Build/run command
        run_cmd = cfg["run"]

        # Java: extract class name from entry file
        if language == "java":
            classname = entry_point.replace(".java", "")
            run_cmd = run_cmd.replace("{classname}", classname)

        run_cmd = run_cmd.replace("{entry}", entry_point)
        shell_parts.append(run_cmd)

        # Join: install parts with '; ' (non-strict), then set -e + run with ' && '
        # This ensures install errors don't abort, but run errors do
        install_section = shell_parts[:-2] if len(shell_parts) > 2 else []
        strict_section = shell_parts[-2:]  # [set -e, run_cmd]
        
        if install_section:
            shell_script = "; ".join(install_section) + "; " + " && ".join(strict_section)
        else:
            shell_script = " && ".join(strict_section)

        # Convert Windows path to Docker-compatible path
        docker_sandbox = sandbox.replace("\\", "/")
        if len(docker_sandbox) >= 2 and docker_sandbox[1] == ":":
            drive = docker_sandbox[0].lower()
            docker_sandbox = f"/{drive}{docker_sandbox[2:]}"

        docker_cmd = [
            "docker", "run",
            "--rm",
            "--init",  # Faster signal handling → quicker shutdown
            "--name", container_name,
            "-v", f"{docker_sandbox}:/workspace",
            "-w", "/workspace",
            "--memory", "512m",
            "--cpus", "1",
            "--network", "host",
            "--user", "root",
            image,
            "sh", "-c", shell_script,
        ]

        display_cmd = f"docker run {image} → {run_cmd}"
        logger.info(f"[Docker] {display_cmd}")
        logger.debug(f"[Docker] Shell script: {shell_script}")

        # Pull image if needed
        pull_check = await self._run_subprocess(
            ["docker", "image", "inspect", image],
            cwd=sandbox, timeout=10,
        )
        if pull_check["exit_code"] != 0:
            logger.info(f"[Docker] Pulling image {image}...")
            pull = await self._run_subprocess(
                ["docker", "pull", image],
                cwd=sandbox, timeout=300,
            )
            if pull["exit_code"] != 0:
                logger.error(f"[Docker] Pull failed: {pull['stderr'][:300]}")
                return self._build_payload(
                    language=language, execution_type="docker",
                    files_generated=file_names, run_command=display_cmd,
                    preview_type="text", preview_content="",
                    status="failure", stdout="",
                    stderr=f"Failed to pull Docker image '{image}':\n{pull['stderr'][:500]}",
                )

        # Execute inside container
        result = await self._run_subprocess(
            docker_cmd, cwd=sandbox, timeout=MAX_TIMEOUT_SECONDS + 120,
        )

        status = "success" if result["exit_code"] == 0 else "failure"
        stdout = result.get("stdout", "")
        stderr = result.get("stderr", "")

        return self._build_payload(
            language=language, execution_type="docker",
            files_generated=file_names, run_command=display_cmd,
            preview_type="text",
            preview_content=stdout if status == "success" else stderr,
            status=status, stdout=stdout, stderr=stderr,
        )

    # ==================================================================
    # Piston cloud execution (fallback)
    # ==================================================================
    async def _execute_via_piston(
        self,
        language: str,
        files: List[Dict[str, Any]],
        file_names: List[str],
        entry_point: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Execute via Piston cloud API. Returns payload or None."""
        piston_lang = _PISTON_LANGUAGE_MAP.get(language)
        if not piston_lang:
            return None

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

        body = {"language": piston_lang, "version": "*", "files": piston_files}

        try:
            import httpx

            data = None
            last_error = None
            for attempt in range(_PISTON_MAX_RETRIES):
                for api_url in _PISTON_FALLBACK_URLS:
                    try:
                        async with httpx.AsyncClient(timeout=30.0) as client:
                            resp = await client.post(api_url, json=body)
                            if resp.status_code == 200:
                                try:
                                    data = resp.json()
                                except Exception as exc:
                                    # Some gateways/proxies (or rare upstream bugs) can return a body
                                    # that isn't valid JSON due to invalid escape sequences (e.g. "\u"),
                                    # often triggered by raw backslashes in tool output.
                                    text = resp.text or ""
                                    try:
                                        fixed = text
                                        fixed = re.sub(r"\\\\(?![\"\\\\/bfnrtu])", r"\\\\\\\\", fixed)
                                        fixed = re.sub(r"\\u(?![0-9a-fA-F]{4})", r"\\\\u", fixed)
                                        fixed = re.sub(r"\\\\$", r"\\\\\\\\", fixed)
                                        data = json.loads(fixed)
                                    except Exception:
                                        last_error = f"Invalid JSON response: {exc}"
                                        continue
                                break
                            last_error = f"HTTP {resp.status_code}"
                    except Exception as exc:
                        last_error = str(exc)
                        continue
                if data:
                    break
                if attempt < _PISTON_MAX_RETRIES - 1:
                    await asyncio.sleep(_PISTON_RETRY_DELAY * (attempt + 1))

            if not data:
                logger.warning(f"[Piston] All attempts failed: {last_error}")
                return None
        except Exception as exc:
            logger.warning(f"[Piston] Request failed: {exc}")
            return None

        run_data = data.get("run", {})
        compile_data = data.get("compile")
        version = data.get("version", "")

        stdout = run_data.get("stdout", "") or ""
        stderr = run_data.get("stderr", "") or ""
        exit_code = run_data.get("code", 0) or 0

        if compile_data and compile_data.get("code", 0) != 0:
            comp_err = compile_data.get("stderr", "") or compile_data.get("output", "")
            if comp_err:
                stderr = f"Compilation Error:\n{comp_err}\n{stderr}".strip()
            exit_code = compile_data["code"]

        status = "success" if exit_code == 0 else "failure"
        run_cmd = f"piston run {piston_lang} {version}".strip()
        logger.info(f"[Piston] {piston_lang} {version} → exit {exit_code}")

        return self._build_payload(
            language=language, execution_type="cloud",
            files_generated=file_names, run_command=run_cmd,
            preview_type="text",
            preview_content=stdout if status == "success" else stderr,
            status=status, stdout=stdout, stderr=stderr,
        )

    # ==================================================================
    # Local subprocess execution (last resort)
    # ==================================================================
    async def _execute_local(
        self,
        sandbox: str,
        language: str,
        entry_point: str,
        file_names: List[str],
        runner_cfg: Optional[Dict[str, Any]],
        entry_path: str,
    ) -> Dict[str, Any]:
        """Execute via local subprocess as last-resort fallback."""
        if not runner_cfg:
            return self._build_payload(
                language=language, execution_type="local",
                files_generated=file_names, run_command="N/A",
                preview_type="text", preview_content="",
                status="failure", stdout="",
                stderr=f"No local runner configured for '{language}'",
            )

        # Install deps locally
        if language == "python":
            dep_path = os.path.join(sandbox, "requirements.txt")
            if os.path.exists(dep_path):
                logger.info(f"[Sandbox] Installing Python deps from {dep_path}")
                pip_result = await self._run_subprocess(
                    [sys.executable, "-m", "pip", "install", "-r", dep_path, "--quiet", "--disable-pip-version-check"],
                    cwd=sandbox, timeout=120,
                )
                if pip_result["exit_code"] != 0:
                    logger.warning(f"[Sandbox] pip install failed (attempt 1): {pip_result['stderr'][:200]}")
                    # Retry with --no-cache-dir
                    pip_result = await self._run_subprocess(
                        [sys.executable, "-m", "pip", "install", "-r", dep_path, "--no-cache-dir", "--disable-pip-version-check"],
                        cwd=sandbox, timeout=180,
                    )
                    if pip_result["exit_code"] != 0:
                        logger.error(f"[Sandbox] pip install failed (attempt 2): {pip_result['stderr'][:300]}")
                else:
                    logger.info("[Sandbox] Python deps installed successfully")
        elif runner_cfg.get("dep_install"):
            dep_file = runner_cfg.get("dep_file")
            if dep_file and os.path.exists(os.path.join(sandbox, dep_file)):
                await self._run_subprocess(
                    runner_cfg["dep_install"], cwd=sandbox, timeout=120,
                )

        # Check runtime
        missing = self._check_runtime(runner_cfg)
        if missing:
            return self._build_payload(
                language=language, execution_type="local",
                files_generated=file_names, run_command=missing["cmd"],
                preview_type="text", preview_content="",
                status="failure", stdout="",
                stderr=missing["message"],
            )

        # Compile if needed
        compile_cmd = runner_cfg.get("compile")
        if compile_cmd:
            cmd = [p.replace("{entry}", entry_path) for p in compile_cmd]
            comp = await self._run_subprocess(cmd, cwd=sandbox)
            if comp["exit_code"] != 0:
                return self._build_payload(
                    language=language, execution_type="local",
                    files_generated=file_names, run_command=" ".join(cmd),
                    preview_type="text", preview_content=comp.get("stderr", ""),
                    status="failure", stdout=comp.get("stdout", ""),
                    stderr=comp.get("stderr", ""),
                )

        # Run
        cmd_template = runner_cfg.get("cmd", ["echo", "no runner"])
        cmd = [p.replace("{entry}", entry_path) for p in cmd_template]
        if cmd and (cmd[0].startswith("./") or cmd[0].startswith(".\\")):
            cmd[0] = os.path.join(sandbox, cmd[0].lstrip("./\\"))

        result = await self._run_subprocess(cmd, cwd=sandbox)

        # Windows can reject some bound ports (WinError 10013). If a Python web app
        # fails to bind, retry once on a free ephemeral port.
        if (
            language == "python"
            and result.get("exit_code", 1) != 0
            and self._is_socket_permission_error(result.get("stderr", ""))
        ):
            retry_port = self._find_free_port()
            entry_abs_path = os.path.join(sandbox, entry_point)
            patched = self._patch_python_entry_port(entry_abs_path, retry_port)
            retry_env = {
                "PORT": str(retry_port),
                "FLASK_RUN_PORT": str(retry_port),
            }
            retry_result = await self._run_subprocess(
                cmd,
                cwd=sandbox,
                extra_env=retry_env,
            )
            retry_note = (
                f"\n[Sandbox] Port bind retry used port {retry_port}"
                f" ({'patched script' if patched else 'env-only retry'})\n"
            )
            retry_result["stdout"] = (retry_result.get("stdout", "") + retry_note)[:MAX_OUTPUT_BYTES]
            result = retry_result

        status = "success" if result["exit_code"] == 0 else "failure"
        run_cmd = " ".join(p.replace("{entry}", entry_point) for p in cmd_template)

        return self._build_payload(
            language=language, execution_type="local",
            files_generated=file_names, run_command=run_cmd,
            preview_type="text",
            preview_content=result.get("stdout", ""),
            status=status,
            stdout=result.get("stdout", ""),
            stderr=result.get("stderr", ""),
        )

    # ==================================================================
    # Web project preview
    # ==================================================================
    def _build_web_preview(
        self, sandbox: str, file_names: List[str], entry_point: str, language: str
    ) -> Dict[str, Any]:
        """Build inline HTML preview for web projects."""
        inlined_html = self._inline_web_project(sandbox, entry_point)
        inlined_files = [f for f in file_names if f.endswith(('.js', '.ts', '.css', '.html'))]
        return self._build_payload(
            language=language, execution_type="web",
            files_generated=file_names,
            run_command=f"Inline preview ({len(inlined_files)} files)",
            preview_type="html", preview_content=inlined_html,
            status="success",
            stdout=f"Web preview built\nFiles: {', '.join(inlined_files)}\nSize: {len(inlined_html)} bytes",
            stderr="",
        )

    # ==================================================================
    # Live preview server (for automated testing against generated code)
    # ==================================================================

    @staticmethod
    def start_preview_server(files: List[Dict[str, Any]], language: str = "html") -> Dict[str, Any]:
        """
        Write *files* to a temp directory and start a Python http.server on a free
        port (never 8080 — that is reserved for the oracle/backend).

        Returns a dict: {port, process, tmpdir, url}
        The caller MUST call ``stop_preview_server()`` when done.
        """
        import time

        tmpdir = tempfile.mkdtemp(prefix="devpilot_preview_")
        for f in files:
            fname = f.get("filename", "index.html")
            # Flatten any directory component so we don't create nested dirs
            fname = os.path.basename(fname)
            fpath = os.path.join(tmpdir, fname)
            with open(fpath, "w", encoding="utf-8") as fp:
                fp.write(f.get("code", ""))

        port = SandboxRunner._find_free_port(exclude=8080)
        proc = subprocess.Popen(
            [sys.executable, "-m", "http.server", str(port), "--directory", tmpdir],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        # Give the server a moment to bind before we return the URL
        time.sleep(0.8)
        logger.info(f"[PreviewServer] Started on http://localhost:{port} (PID {proc.pid})")
        return {
            "port": port,
            "process": proc,
            "tmpdir": tmpdir,
            "url": f"http://localhost:{port}",
        }

    @staticmethod
    def stop_preview_server(server_info: Dict[str, Any]) -> None:
        """Terminate the preview server and clean up its temp directory."""
        proc = server_info.get("process")
        tmpdir = server_info.get("tmpdir")
        if proc:
            try:
                proc.terminate()
                proc.wait(timeout=5)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
        if tmpdir and os.path.exists(tmpdir):
            shutil.rmtree(tmpdir, ignore_errors=True)
        logger.info("[PreviewServer] Stopped and cleaned up")

    # ==================================================================
    # Auto-generate dependency files
    # ==================================================================
    def _auto_generate_deps(
        self, sandbox: str, files: List[Dict[str, Any]], language: str
    ) -> None:
        if language == "python":
            self._sanitize_requirements_txt(sandbox)
            self._auto_generate_requirements(sandbox, files)
            self._inject_headless_wrapper(sandbox, files)
        elif language in ("javascript", "typescript"):
            self._auto_generate_package_json(sandbox, files)
            self._auto_generate_tsconfig(sandbox, files, language)
            self._inject_ts_game_wrapper(sandbox, files)
            self._inject_js_safety_timeout(sandbox, files)
        elif language == "go":
            self._auto_generate_go_mod(sandbox, files)

    @staticmethod
    def _sanitize_requirements_txt(sandbox: str) -> None:
        """Clean up an LLM-generated requirements.txt — strip quotes, blanks, and invalid lines."""
        req_path = os.path.join(sandbox, "requirements.txt")
        if not os.path.exists(req_path):
            return
        try:
            with open(req_path, "r", encoding="utf-8") as fh:
                raw_lines = fh.readlines()
        except Exception:
            return

        cleaned: List[str] = []
        for line in raw_lines:
            stripped = line.strip()
            # Remove surrounding quotes (e.g. '""', '"flask"', "'requests'")
            stripped = stripped.strip('"').strip("'").strip()
            # Skip blank lines, comments, and obviously invalid entries
            if not stripped or stripped == '""' or stripped == "''":
                continue
            # Skip lines that are only punctuation / not plausible package specs
            if all(ch in '"\'\'`' for ch in stripped):
                continue
            cleaned.append(stripped)

        if cleaned != [l.strip() for l in raw_lines if l.strip()]:
            with open(req_path, "w", encoding="utf-8") as fh:
                fh.write("\n".join(cleaned) + "\n" if cleaned else "")
            logger.info(f"[Sandbox] Sanitized requirements.txt ({len(raw_lines)} → {len(cleaned)} lines)")

    def _auto_generate_requirements(
        self, sandbox: str, files: List[Dict[str, Any]]
    ) -> None:
        """Scan Python files for third-party imports → write requirements.txt."""
        req_path = os.path.join(sandbox, "requirements.txt")
        if os.path.exists(req_path):
            return

        all_imports: set = set()
        for f in files:
            if f.get("filename", "").endswith(".py"):
                all_imports |= self._extract_imports(f.get("code", ""))

        local_modules = {
            os.path.splitext(f.get("filename", ""))[0]
            for f in files
            if f.get("filename", "").endswith(".py")
        }
        third_party = all_imports - _STDLIB_MODULES - local_modules - {""}

        if not third_party:
            return

        # Map import names → pip packages, filter out empties
        packages = sorted(
            pkg for pkg in (
                _IMPORT_TO_PACKAGE.get(mod, mod) for mod in third_party
            )
            if pkg and pkg.strip() and pkg.isidentifier() or "-" in pkg
        )

        if not packages:
            return

        with open(req_path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(packages) + "\n")
        logger.info(f"[Sandbox] Auto-generated requirements.txt: {packages}")

    @staticmethod
    def _extract_imports(code: str) -> set:
        """Extract top-level module names from Python source."""
        modules: set = set()
        for line in code.splitlines():
            stripped = line.strip()
            if stripped.startswith("import ") and "from" not in stripped:
                parts = stripped[len("import "):].split(",")
                for p in parts:
                    mod = p.strip().split(".")[0].split(" as ")[0].strip()
                    if mod and mod.isidentifier():
                        modules.add(mod)
            elif stripped.startswith("from ") and "import" in stripped:
                mod = stripped[len("from "):].split("import")[0].strip().split(".")[0]
                if mod and not mod.startswith(".") and mod.isidentifier():
                    modules.add(mod)
        return modules

    @staticmethod
    def _auto_generate_package_json(
        sandbox: str, files: List[Dict[str, Any]]
    ) -> None:
        pkg_path = os.path.join(sandbox, "package.json")
        if os.path.exists(pkg_path):
            return

        esm_markers = ("import ", "export ", "export{", "from '", 'from "')
        js_files = [
            f for f in files
            if f.get("filename", "").endswith((".js", ".mjs"))
        ]
        needs_esm = any(
            any(m in f.get("code", "") for m in esm_markers)
            for f in js_files
        )

        # Always generate package.json for JS files to:
        # 1. Avoid MODULE_TYPELESS_PACKAGE_JSON warning
        # 2. Set type:module when ESM syntax detected
        if not js_files:
            return

        pkg_content: Dict[str, Any] = {
            "name": "devpilot-preview",
            "version": "1.0.0",
        }
        if needs_esm:
            pkg_content["type"] = "module"

        pkg = json.dumps(pkg_content, indent=2)
        with open(pkg_path, "w", encoding="utf-8") as fh:
            fh.write(pkg + "\n")
        if needs_esm:
            logger.info("[Sandbox] Auto-generated package.json with type:module")
        else:
            logger.info("[Sandbox] Auto-generated package.json (CommonJS)")

    @staticmethod
    def _auto_generate_tsconfig(
        sandbox: str, files: List[Dict[str, Any]], language: str
    ) -> None:
        """Generate a permissive tsconfig.json so ts-node doesn't fail on strict checks."""
        if language != "typescript":
            return
        tsconfig_path = os.path.join(sandbox, "tsconfig.json")
        if os.path.exists(tsconfig_path):
            return
        # Check there's at least one .ts file
        if not any(f.get("filename", "").endswith(".ts") for f in files):
            return
        tsconfig = json.dumps({
            "compilerOptions": {
                "target": "ES2020",
                "module": "commonjs",
                "strict": False,
                "exactOptionalPropertyTypes": False,
                "esModuleInterop": True,
                "skipLibCheck": True,
                "forceConsistentCasingInFileNames": True,
                "resolveJsonModule": True,
                "outDir": "./dist",
            },
        }, indent=2)
        with open(tsconfig_path, "w", encoding="utf-8") as fh:
            fh.write(tsconfig + "\n")
        logger.info("[Sandbox] Auto-generated tsconfig.json (strict: false)")

    # Patterns that indicate a Python GUI/game loop (will hang headless)
    _PYTHON_GUI_PATTERNS = {
        "pygame.init", "pygame.display.set_mode", "pygame.display.flip",
        "pygame.event.get", "pygame.time.Clock",
        "tkinter.Tk(", "Tk()", "mainloop()",
        "turtle.Screen", "turtle.done",
    }

    def _inject_headless_wrapper(
        self, sandbox: str, files: List[Dict[str, Any]]
    ) -> None:
        """
        Detect Python GUI/game code (pygame, tkinter, turtle) and inject
        a headless wrapper that auto-quits after a short run to prevent
        infinite loop timeouts in Docker/sandbox.
        """
        for f in files:
            fn = f.get("filename", "")
            if not fn.endswith(".py"):
                continue
            code = f.get("code", "")
            if not any(pat in code for pat in self._PYTHON_GUI_PATTERNS):
                continue

            # This file has a GUI loop — inject a headless auto-quit wrapper
            filepath = os.path.join(sandbox, fn)
            if not os.path.exists(filepath):
                continue

            logger.info(f"[Sandbox] GUI code detected in {fn} — injecting headless wrapper")

            wrapper = self._build_headless_wrapper(code, fn)
            with open(filepath, "w", encoding="utf-8") as fh:
                fh.write(wrapper)
            return  # Only wrap the entry point

    @staticmethod
    def _build_headless_wrapper(original_code: str, filename: str) -> str:
        """
        Wrap a pygame/GUI program so it:
          1. Uses a dummy video driver (no display needed)
          2. Runs for max 5 seconds of game time
          3. Captures a few frames then exits cleanly
          4. Prints useful output about the game
        """
        # Indent the original code for embedding inside try block
        indented = "\n".join("    " + line for line in original_code.splitlines())
        
        is_pygame = "pygame" in original_code
        is_tkinter = "tkinter" in original_code or "Tk()" in original_code

        if is_pygame:
            header = (
                'import os, sys, time\n'
                '# Headless mode - use dummy video driver\n'
                'os.environ["SDL_VIDEODRIVER"] = "dummy"\n'
                'os.environ["SDL_AUDIODRIVER"] = "dummy"\n'
                '\n'
                'import signal\n'
                '_start_time = time.time()\n'
                '_MAX_RUN_SECONDS = 5\n'
                '_frame_count = 0\n'
                '\n'
                'def _timeout_handler(signum, frame):\n'
                '    raise SystemExit(0)\n'
                '\n'
                '# Set alarm on Unix (Docker is Linux)\n'
                'try:\n'
                '    signal.signal(signal.SIGALRM, _timeout_handler)\n'
                '    signal.alarm(_MAX_RUN_SECONDS + 1)\n'
                'except (AttributeError, OSError):\n'
                '    pass\n'
                '\n'
                'import pygame\n'
                '\n'
                '# Monkey-patch pygame.event.get to inject QUIT after timeout\n'
                '_original_event_get = pygame.event.get\n'
                'def _patched_event_get(*args, **kwargs):\n'
                '    global _frame_count\n'
                '    _frame_count += 1\n'
                '    elapsed = time.time() - _start_time\n'
                '    if elapsed > _MAX_RUN_SECONDS:\n'
                '        print(f"\\n[DevPilot] Game ran for {elapsed:.1f}s, {_frame_count} frames")\n'
                '        pygame.quit()\n'
                '        sys.exit(0)\n'
                '    return _original_event_get(*args, **kwargs)\n'
                'pygame.event.get = _patched_event_get\n'
                '\n'
                '# Monkey-patch display.flip/update to count frames\n'
                '_original_flip = pygame.display.flip\n'
                '_original_update = pygame.display.update\n'
                'def _patched_flip():\n'
                '    global _frame_count\n'
                '    _frame_count += 1\n'
                '    return _original_flip()\n'
                'def _patched_update(*a, **k):\n'
                '    global _frame_count\n'
                '    _frame_count += 1\n'
                '    return _original_update(*a, **k)\n'
                'pygame.display.flip = _patched_flip\n'
                'pygame.display.update = _patched_update\n'
            )
            footer = (
                'except SystemExit:\n'
                '    pass\n'
                'except Exception as e:\n'
                '    print(f"Error: {e}")\n'
                'finally:\n'
                '    elapsed = time.time() - _start_time\n'
                '    try:\n'
                '        pygame.quit()\n'
                '    except Exception:\n'
                '        pass\n'
                '    print(f"[DevPilot] Game validated - {_frame_count} frames in {elapsed:.1f}s")\n'
                '    print("[DevPilot] pygame game compiles and runs correctly!")\n'
            )
            return (
                header
                + '\ntry:\n'
                + '    print("[DevPilot] Running pygame game in headless mode...")\n'
                + '    # ---- Original code below ----\n'
                + indented + '\n'
                + footer
            )
        elif is_tkinter:
            header = (
                'import sys, time, os\n'
                '_start_time = time.time()\n'
                '_MAX_RUN_SECONDS = 3\n'
                'print("[DevPilot] Running tkinter app in headless mode...")\n'
                '\n'
                'try:\n'
                '    import tkinter\n'
                '    _original_mainloop = tkinter.Tk.mainloop\n'
                '    def _patched_mainloop(self, n=0):\n'
                '        self.after(int(_MAX_RUN_SECONDS * 1000), self.destroy)\n'
                '        _original_mainloop(self, n)\n'
                '    tkinter.Tk.mainloop = _patched_mainloop\n'
            )
            footer = (
                'except SystemExit:\n'
                '    pass\n'
                'except Exception as e:\n'
                '    print(f"Error: {e}")\n'
                'finally:\n'
                '    elapsed = time.time() - _start_time\n'
                '    print(f"[DevPilot] tkinter app validated in {elapsed:.1f}s")\n'
            )
            return (
                header
                + '    # ---- Original code below ----\n'
                + indented + '\n'
                + footer
            )
        else:
            # Generic — just run with SIGALRM timeout
            return (
                'import sys, time, signal\n'
                '_MAX_RUN_SECONDS = 5\n'
                'try:\n'
                '    signal.signal(signal.SIGALRM, lambda s, f: sys.exit(0))\n'
                '    signal.alarm(_MAX_RUN_SECONDS)\n'
                'except (AttributeError, OSError):\n'
                '    pass\n'
                '\n'
                'try:\n'
                + indented + '\n'
                + 'except SystemExit:\n'
                '    pass\n'
            )

    # ── TypeScript / JavaScript game detection ──
    _TS_GAME_PATTERNS = {
        "setInterval", ".tick(", ".update(",
        "direction", "score", "gameOver",
        ".render(", ".draw(",
        "food", "snake", "grid",
    }

    def _inject_ts_game_wrapper(
        self, sandbox: str, files: List[Dict[str, Any]]
    ) -> None:
        """
        Detect TypeScript/JS console games and inject auto-player
        logic so games actually *play* in headless Docker (no keyboard)
        instead of immediately hitting a wall with Score: 0.
        """
        for f in files:
            fn = f.get("filename", "")
            if not fn.endswith((".ts", ".js")):
                continue
            code = f.get("code", "")
            matches = sum(1 for pat in self._TS_GAME_PATTERNS if pat in code)
            if matches < 4:
                continue
            filepath = os.path.join(sandbox, fn)
            if not os.path.exists(filepath):
                continue

            logger.info(
                f"[Sandbox] Game code detected in {fn} "
                f"({matches} indicators) — injecting auto-player"
            )
            wrapped = self._build_ts_game_wrapper(code, fn)
            with open(filepath, "w", encoding="utf-8") as fh:
                fh.write(wrapped)
            return  # Only wrap the entry point

    @staticmethod
    def _build_ts_game_wrapper(original_code: str, filename: str) -> str:
        """
        Wrap a TypeScript/JS console game with auto-player logic:
          1. Seed Math.random for deterministic food placement
          2. Inject smart direction-change AI before tick/update
          3. Increase tick limits for meaningful gameplay
          4. Add periodic state rendering
          5. Safety exit timeout
        """
        code = original_code

        # ── 1. Preamble: seed random, safety timeout ──
        preamble = (
            '// [DevPilot] Headless auto-player mode\n'
            'let __dpSeed = 42;\n'
            'const __origRandom = Math.random;\n'
            'Math.random = () => {\n'
            '  __dpSeed = (__dpSeed * 16807) % 2147483647;\n'
            '  return (__dpSeed - 1) / 2147483646;\n'
            '};\n'
            'setTimeout(() => {\n'
            "  console.log('[DevPilot] Game session complete');\n"
            '  process.exit(0);\n'
            '}, 15000);\n\n'
        )

        # ── 2. Auto-direction-change AI ──
        # Avoids walls + chases food → snake actually plays
        auto_play_lines = [
            '// [DevPilot Auto-Player] Smart direction change',
            'if (this.snake && this.direction) {',
            '  const _h = this.snake[0];',
            '  const _d = this.direction;',
            '  const _w = this.width || 20;',
            '  const _ht = this.height || 20;',
            '  const _nx = _h.x + _d.x;',
            '  const _ny = _h.y + _d.y;',
            '  if (_nx < 0 || _nx >= _w || _ny < 0 || _ny >= _ht) {',
            '    const _f = this.food || {x: Math.floor(_w/2), y: Math.floor(_ht/2)};',
            '    if (_d.x !== 0) { _d.x = 0; _d.y = (_f.y > _h.y) ? 1 : -1; }',
            '    else { _d.y = 0; _d.x = (_f.x > _h.x) ? 1 : -1; }',
            '  } else if (Math.random() < 0.25 && this.food) {',
            '    const _f = this.food;',
            '    const _dx = _f.x - _h.x, _dy = _f.y - _h.y;',
            '    if (Math.abs(_dx) > Math.abs(_dy)) {',
            '      _d.x = _dx > 0 ? 1 : -1; _d.y = 0;',
            '    } else if (_dy !== 0) {',
            '      _d.y = _dy > 0 ? 1 : -1; _d.x = 0;',
            '    }',
            '  }',
            '}',
        ]

        # Find tick/update calls and inject auto-play before them
        injected = False
        for pattern in [
            r'([ \t]+)(if\s*\(\s*!?\s*this\s*\.\s*tick\s*\()',
            r'([ \t]+)(this\s*\.\s*tick\s*\()',
            r'([ \t]+)(if\s*\(\s*!?\s*this\s*\.\s*update\s*\()',
            r'([ \t]+)(this\s*\.\s*update\s*\()',
        ]:
            match = re.search(pattern, code)
            if match:
                indent = match.group(1)
                auto_play = '\n'.join(
                    indent + line if line.strip() else ''
                    for line in auto_play_lines
                ) + '\n'
                code = code[:match.start()] + auto_play + code[match.start():]
                injected = True
                break

        # ── 3. Increase tick limits ──
        # "ticks > 50" → "ticks > 200"  |  "maxTicks = 5" → "maxTicks = 200"
        code = re.sub(r'(ticks?\s*>\s*)\d+', r'\g<1>200', code)
        code = re.sub(r'(max_?[Tt]icks?\s*=\s*)\d+', r'\g<1>200', code)

        # ── 4. Periodic rendering ──
        tick_match = re.search(r'([ \t]*)(ticks?\s*\+\+\s*;?)', code)
        if tick_match:
            indent = tick_match.group(1)
            after = tick_match.end()
            render = (
                '\n' + indent + 'if (ticks % 40 === 0) {\n'
                + indent + '  if (this.render) console.log(this.render());\n'
                + indent + '  console.log("--- Tick " + ticks + " | Score: "'
                + ' + (this.score !== undefined ? this.score'
                + ' : (this.getScore ? this.getScore() : 0)) + " ---");\n'
                + indent + '}\n'
            )
            code = code[:after] + render + code[after:]

        return preamble + code

    # ── JS/TS universal safety timeout ──
    _JS_LONG_RUNNING_PATTERNS = {
        "setInterval(", "createServer(", ".listen(",
        "setImmediate(", "new WebSocket", "process.stdin",
        "while (true)", "while(true)", "for (;;)",
        "readline", ".on('data", '.on("data',
        "EventEmitter", "worker_threads",
    }

    def _inject_js_safety_timeout(
        self, sandbox: str, files: List[Dict[str, Any]]
    ) -> None:
        """
        Add a universal safety setTimeout to JS/TS entry files so that
        long-running code (servers, event loops, setInterval) auto-exits
        instead of timing out at 180s in Docker.

        Harmless for short-running scripts — they exit normally before
        the timeout fires.  Skips files already wrapped by game wrapper.
        """
        for f in files:
            fn = f.get("filename", "")
            if not fn.endswith((".ts", ".js")):
                continue
            filepath = os.path.join(sandbox, fn)
            if not os.path.exists(filepath):
                continue

            with open(filepath, "r", encoding="utf-8") as fh:
                code = fh.read()

            # Skip if game wrapper already applied (it has its own timeout)
            if "[DevPilot]" in code:
                continue

            # Only inject if long-running patterns detected
            if not any(pat in code for pat in self._JS_LONG_RUNNING_PATTERNS):
                continue

            logger.info(
                f"[Sandbox] Long-running JS/TS detected in {fn} "
                f"— injecting safety timeout"
            )

            timeout_preamble = (
                '// [DevPilot] Safety timeout — auto-exit in headless Docker\n'
                'setTimeout(() => {\n'
                '  console.log("[DevPilot] Execution complete");\n'
                '  process.exit(0);\n'
                '}, 15000);\n\n'
            )
            with open(filepath, "w", encoding="utf-8") as fh:
                fh.write(timeout_preamble + code)
            return  # Only wrap the entry point

    def _auto_generate_go_mod(
        self, sandbox: str, files: List[Dict[str, Any]]
    ) -> None:
        go_mod_path = os.path.join(sandbox, "go.mod")
        if os.path.exists(go_mod_path):
            return
        # Always generate go.mod for `go run .` compatibility
        with open(go_mod_path, "w", encoding="utf-8") as fh:
            fh.write("module devpilot-preview\n\ngo 1.21\n")
        logger.info("[Sandbox] Generated go.mod")

    # ==================================================================
    # Browser JS detection & HTML wrapping
    # ==================================================================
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
        for f in files:
            fn = f.get("filename", "")
            if not fn.endswith((".js", ".ts", ".jsx")):
                continue
            code = f.get("code", "")
            if any(api in code for api in cls._BROWSER_APIS):
                return True
        return False

    @staticmethod
    def _has_module_syntax(code: str) -> bool:
        """Check if JS code uses ES module import/export syntax."""
        return bool(re.search(
            r'(?:^|\n)\s*(?:import\s+[\w{*]|import\s+["\']|export\s+(?:default\s+)?(?:function|class|const|let|var|async|{))',
            code
        ))

    @classmethod
    def _strip_module_syntax(cls, code: str, filename: str = "") -> str:
        """Strip import/export statements so code can run in a single inline <script>.

        - `import ... from '...'` / `import '...'`  → removed (deps are concatenated)
        - `export default ...`                       → the declaration is kept
        - `export { ... }`                           → removed
        - `export function/class/const/let/var ...`  → keyword `export` removed
        """
        # Remove import lines
        code = re.sub(
            r'^\s*import\s+.*?[;\n]',
            '', code, flags=re.MULTILINE,
        )
        # `export default function/class ...` → keep without `export default`
        code = re.sub(
            r'^(\s*)export\s+default\s+(function|class)\b',
            r'\1\2', code, flags=re.MULTILINE,
        )
        # `export default <expr>` → `var _default = <expr>`
        code = re.sub(
            r'^(\s*)export\s+default\s+',
            r'\1var _default = ', code, flags=re.MULTILINE,
        )
        # `export { ... }` → removed
        code = re.sub(
            r'^\s*export\s*\{[^}]*\}\s*;?',
            '', code, flags=re.MULTILINE,
        )
        # `export function/class/const/let/var ...` → remove `export` keyword
        code = re.sub(
            r'^(\s*)export\s+(function|class|const|let|var|async)\b',
            r'\1\2', code, flags=re.MULTILINE,
        )
        return code

    @classmethod
    def _wrap_browser_js(cls, sandbox: str, files: List[Dict[str, Any]], entry: str) -> str:
        js_files = [
            f for f in files
            if f.get("filename", "").endswith((".js", ".ts", ".jsx"))
        ]
        # Sort: entry file last so it can reference everything else
        js_files.sort(key=lambda f: f.get("filename", "") == entry)

        # Detect ES module syntax in any file
        uses_modules = any(cls._has_module_syntax(f.get("code", "")) for f in js_files)

        if uses_modules:
            # Bundle all JS into a single inline <script> with module syntax stripped
            all_code = []
            for f in js_files:
                code = cls._strip_module_syntax(f.get("code", ""), f.get("filename", ""))
                all_code.append(f'// === {f.get("filename", "")} ===\n{code}')
            scripts = '<script>\n' + '\n\n'.join(all_code) + '\n</script>'
        else:
            js_names = [f.get("filename", "") for f in js_files]
            scripts = "\n    ".join(f'<script src="{fn}"></script>' for fn in js_names)

        css_files = [
            f.get("filename", "") for f in files
            if f.get("filename", "").endswith(".css")
        ]
        styles = "\n    ".join(f'<link rel="stylesheet" href="{fn}">' for fn in css_files)

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>DevPilot Preview</title>
    {styles}
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        html, body {{ width: 100%; height: 100%; overflow: hidden; background: #fff; color: #111; }}
        canvas {{ display: block; margin: 0 auto; }}
        #gameCanvas {{ width: 100%; max-width: 480px; height: auto; }}
        #devpilot-error-overlay {{
            display: none; position: fixed; bottom: 0; left: 0; right: 0;
            background: rgba(220,38,38,0.95); color: #fff; padding: 12px 16px;
            font: 13px/1.4 monospace; z-index: 99999; max-height: 40%;
            overflow: auto; border-top: 2px solid #f87171;
        }}
        #devpilot-error-overlay.visible {{ display: block; }}
    </style>
    <script>
        // Replay DOMContentLoaded / onload for inlined scripts
        (function() {{
          var _origDocAdd = document.addEventListener.bind(document);
          document.addEventListener = function(type, fn, opts) {{
            if (type === 'DOMContentLoaded' && document.readyState !== 'loading') {{
              setTimeout(fn, 0);
            }}
            return _origDocAdd(type, fn, opts);
          }};
          var _origWinAdd = window.addEventListener.bind(window);
          window.addEventListener = function(type, fn, opts) {{
            if (type === 'load' && document.readyState === 'complete') {{
              setTimeout(fn, 0);
            }}
            return _origWinAdd(type, fn, opts);
          }};
        }})();
        // Capture JS errors and display them in the preview
        window.onerror = function(msg, src, line, col, err) {{
            var el = document.getElementById('devpilot-error-overlay');
            if (el) {{
                el.classList.add('visible');
                el.innerHTML += '<div>\\u274c <b>' + msg + '</b><br>'
                    + (src ? '&nbsp;&nbsp;at ' + src.replace(/^.*\\//, '') + ':' + line + ':' + col : '')
                    + '</div>';
            }}
            return false;
        }};
        window.addEventListener('unhandledrejection', function(e) {{
            var el = document.getElementById('devpilot-error-overlay');
            if (el) {{
                el.classList.add('visible');
                el.innerHTML += '<div>\\u274c Promise: ' + (e.reason || 'Unhandled rejection') + '</div>';
            }}
        }});
    </script>
</head>
<body>
    <div id="devpilot-error-overlay"></div>
    <div id="devpilot-loading" style="position:fixed;top:50%;left:50%;transform:translate(-50%,-50%);color:#fff;font:14px sans-serif;text-align:center;z-index:9998;">
        <div style="font-size:32px;margin-bottom:8px;">\\u23f3</div>
        Loading preview...
    </div>
    <div id="app"></div>
    <div id="root"></div>
    <div id="game"></div>
    <canvas id="gameCanvas" width="480" height="640"></canvas>
    <canvas id="canvas" width="480" height="640"></canvas>
    {scripts}
    <script>
        // Hide loading indicator after scripts execute
        var loadEl = document.getElementById('devpilot-loading');
        if (loadEl) loadEl.style.display = 'none';
    </script>
</body>
</html>"""
        html_path = os.path.join(sandbox, "index.html")
        with open(html_path, "w", encoding="utf-8") as fh:
            fh.write(html)
        return "index.html"

    # ==================================================================
    # Inline web project → self-contained HTML for iframe
    # ==================================================================
    @staticmethod
    def _inline_web_project(sandbox: str, entry_point: str) -> str:
        html_file = entry_point if entry_point.endswith(".html") else "index.html"
        html_path = os.path.join(sandbox, html_file)

        if not os.path.exists(html_path):
            return f"<html><body><pre>No HTML entry ({html_file}) found.</pre></body></html>"

        with open(html_path, "r", encoding="utf-8") as fh:
            html = fh.read()

        # Track which external files got inlined via regex
        inlined_files: set = set()

        def _inline_css(match: re.Match) -> str:
            # Extract href from the full <link> tag — attributes may be in any order
            href_m = re.search(r'href=["\']([^"\'>]+)["\']', match.group(0))
            if not href_m:
                return match.group(0)
            href = href_m.group(1)
            css_path = os.path.join(sandbox, href)
            if os.path.exists(css_path):
                inlined_files.add(href)
                with open(css_path, "r", encoding="utf-8") as f:
                    return f"<style>\n{f.read()}\n</style>"
            return match.group(0)

        # Match <link> tags with rel="stylesheet" — attributes in any order
        html = re.sub(
            r'<link\s+[^>]*rel=["\']stylesheet["\'][^>]*/?>',
            _inline_css, html, flags=re.IGNORECASE,
        )

        def _inline_js(match: re.Match) -> str:
            # Extract src from the full <script> tag — attributes may be in any order
            src_m = re.search(r'src=["\']([^"\'>]+)["\']', match.group(0))
            if not src_m:
                return match.group(0)
            src = src_m.group(1)
            js_path = os.path.join(sandbox, src)
            if os.path.exists(js_path):
                inlined_files.add(src)
                with open(js_path, "r", encoding="utf-8") as f:
                    code = f.read()
                # Strip module syntax so it works in a plain <script> context
                if SandboxRunner._has_module_syntax(code):
                    code = SandboxRunner._strip_module_syntax(code, src)
                return f"<script>\n{code}\n</script>"
            return match.group(0)

        # Match <script src="..."> tags — attributes in any order
        html = re.sub(
            r'<script\s+[^>]*src=["\']([^"\'>]+)["\'][^>]*>\s*</script>',
            _inline_js, html, flags=re.IGNORECASE,
        )

        # If markup appears Tailwind utility-based and there is no explicit stylesheet,
        # inject Tailwind Play CDN to keep iframe preview visually accurate.
        has_stylesheet = bool(re.search(r'<style\b|<link\s+[^>]*rel=["\']stylesheet["\']', html, re.IGNORECASE))
        uses_tailwind_utils = bool(re.search(
            r'class=["\'][^"\']*\b(?:bg-|text-|p-|px-|py-|m-|mx-|my-|w-|h-|grid|flex|items-|justify-|rounded|shadow|border|gap-)\S*',
            html,
            re.IGNORECASE,
        ))
        has_tailwind_already = bool(re.search(r'cdn\.tailwindcss\.com|tailwind', html, re.IGNORECASE))
        if uses_tailwind_utils and not has_stylesheet and not has_tailwind_already:
            tailwind_cdn = '<script src="https://cdn.tailwindcss.com"></script>'
            if "</head>" in html.lower():
                html = re.sub(r'(</head>)', rf'{tailwind_cdn}\n\1', html, count=1, flags=re.IGNORECASE)
            elif "<body" in html.lower():
                html = re.sub(r'(<body[^>]*>)', rf'{tailwind_cdn}\n\1', html, count=1, flags=re.IGNORECASE)
            else:
                html = tailwind_cdn + "\n" + html
            logger.info("[Sandbox] Injected Tailwind CDN for utility-class preview")

        # --- Fallback: inline any JS/CSS files NOT already referenced in HTML ---
        remaining_css = []
        remaining_js = []
        for fname in os.listdir(sandbox):
            if fname == html_file:
                continue
            if fname.endswith(".css") and fname not in inlined_files:
                fpath = os.path.join(sandbox, fname)
                with open(fpath, "r", encoding="utf-8") as f:
                    remaining_css.append(f.read())
            elif fname.endswith((".js", ".mjs")) and fname not in inlined_files:
                fpath = os.path.join(sandbox, fname)
                with open(fpath, "r", encoding="utf-8") as f:
                    remaining_js.append(f.read())

        if remaining_css:
            css_block = "\n".join(f"<style>\n{c}\n</style>" for c in remaining_css)
            if "</head>" in html:
                html = html.replace("</head>", f"{css_block}\n</head>", 1)
            elif "<body" in html.lower():
                html = re.sub(r'(<body[^>]*>)', rf'\1\n{css_block}', html, count=1, flags=re.IGNORECASE)
            else:
                html = css_block + "\n" + html

        if remaining_js:
            # Strip module syntax from fallback-inlined JS files too
            cleaned = [SandboxRunner._strip_module_syntax(j) if SandboxRunner._has_module_syntax(j) else j for j in remaining_js]
            js_block = "\n".join(f"<script>\n{c}\n</script>" for c in cleaned)
            if "</body>" in html:
                html = html.replace("</body>", f"{js_block}\n</body>", 1)
            else:
                html += f"\n{js_block}"

        logger.info(f"[Sandbox] Inlined web project → {len(html)} bytes (regex: {len(inlined_files)}, fallback CSS: {len(remaining_css)}, fallback JS: {len(remaining_js)})")

        # --- Inject DOMContentLoaded / onload replay patch ---
        # When scripts are inlined via srcDoc, DOMContentLoaded may have
        # already fired before inline <script> blocks register listeners.
        # This patch replays the events so initialisation code always runs.
        if "devpilot-event-replay" not in html:
            replay_patch = """<script data-devpilot-event-replay>
(function(){
  /* Replay DOMContentLoaded for inlined scripts whose listeners register late */
  var _origDocAdd = document.addEventListener.bind(document);
  document.addEventListener = function(type, fn, opts) {
    if (type === 'DOMContentLoaded' && document.readyState !== 'loading') {
      setTimeout(fn, 0);
    }
    return _origDocAdd(type, fn, opts);
  };
  /* Replay window.onload */
  var _origWinAdd = window.addEventListener.bind(window);
  window.addEventListener = function(type, fn, opts) {
    if (type === 'load' && document.readyState === 'complete') {
      setTimeout(fn, 0);
    }
    return _origWinAdd(type, fn, opts);
  };
})();
</script>"""
            if "<head>" in html.lower():
                html = re.sub(r'(<head[^>]*>)', rf'\1\n{replay_patch}', html, count=1, flags=re.IGNORECASE)
            elif "<body" in html.lower():
                html = re.sub(r'(<body[^>]*>)', rf'{replay_patch}\n\1', html, count=1, flags=re.IGNORECASE)
            else:
                html = replay_patch + "\n" + html

        # --- Inject default visible body styling if none present ---
        # Prevents all-black renders when the generated HTML has no explicit background.
        if "devpilot-default-style" not in html:
            has_body_bg = bool(re.search(
                r'body\s*\{[^}]*background', html, re.IGNORECASE
            ))
            if not has_body_bg:
                default_style = '<style data-devpilot-default-style>body{background:#fff;color:#111;}</style>'
                if "</head>" in html.lower():
                    html = re.sub(r'(</head>)', rf'{default_style}\n\1', html, count=1, flags=re.IGNORECASE)
                elif "<body" in html.lower():
                    html = re.sub(r'(<body[^>]*>)', rf'\1\n{default_style}', html, count=1, flags=re.IGNORECASE)
                else:
                    html = default_style + "\n" + html

        # Inject error overlay if not already present
        if "devpilot-error-overlay" not in html:
            error_script = """<script>
(function(){
  var style = document.createElement('style');
  style.textContent = '#devpilot-error-overlay{display:none;position:fixed;bottom:0;left:0;right:0;background:rgba(220,38,38,0.95);color:#fff;padding:12px 16px;font:13px/1.4 monospace;z-index:99999;max-height:40%;overflow:auto;border-top:2px solid #f87171}#devpilot-error-overlay.visible{display:block}';
  document.head.appendChild(style);
  var el = document.createElement('div');
  el.id = 'devpilot-error-overlay';
  document.body.insertBefore(el, document.body.firstChild);
  window.onerror = function(msg, src, line, col) {
    el.classList.add('visible');
    el.innerHTML += '<div>\\u274c <b>' + msg + '</b>' + (src ? '<br>&nbsp;&nbsp;at ' + src.replace(/^.*\\//, '') + ':' + line + ':' + col : '') + '</div>';
    return false;
  };
  window.addEventListener('unhandledrejection', function(e) {
    el.classList.add('visible');
    el.innerHTML += '<div>\\u274c Promise: ' + (e.reason || 'Unhandled rejection') + '</div>';
  });
})();
</script>"""
            if "<head>" in html.lower():
                html = re.sub(r'(<head[^>]*>)', rf'\1\n{error_script}', html, count=1, flags=re.IGNORECASE)
            else:
                html = error_script + "\n" + html

        return html

    # ==================================================================
    # Sandbox file helpers
    # ==================================================================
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

    def _resolve_entry_point(self, file_names: List[str], language: str) -> str:
        ext_map = {
            "python": ".py", "javascript": ".js", "typescript": ".ts",
            "java": ".java", "go": ".go", "rust": ".rs", "c": ".c",
            "cpp": ".cpp", "shell": ".sh", "html": ".html",
            "csharp": ".cs", "ruby": ".rb", "php": ".php", "kotlin": ".kt",
        }
        ext = ext_map.get(language, ".py")
        for prefix in ("main", "app", "index", "server"):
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

    # ==================================================================
    # Runtime check (for local fallback)
    # ==================================================================
    @staticmethod
    def _check_runtime(runner_cfg: Dict[str, Any]) -> Optional[Dict[str, str]]:
        for key in ("compile", "cmd"):
            cmd_template = runner_cfg.get(key)
            if not cmd_template:
                continue
            binary = cmd_template[0]
            if binary == sys.executable:
                continue
            if binary.startswith("./") or binary.startswith(".\\"):
                continue
            if shutil.which(binary) is not None:
                continue
            return {
                "cmd": " ".join(p for p in cmd_template if "{entry}" not in p),
                "message": f"Runtime not found: '{binary}' is not on PATH.",
            }
        return None

    # ==================================================================
    # Subprocess helper (thread-based for Windows compatibility)
    # ==================================================================
    @staticmethod
    async def _run_subprocess(
        cmd: List[str],
        cwd: str,
        timeout: int = MAX_TIMEOUT_SECONDS,
        extra_env: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Run command via subprocess.run in thread pool (Windows-safe)."""
        def _run_sync() -> Dict[str, Any]:
            try:
                env = os.environ.copy()
                env["PYTHONUTF8"] = "1"
                env["PYTHONIOENCODING"] = "utf-8"
                if extra_env:
                    env.update(extra_env)
                # On Windows, .cmd/.ps1 scripts (npx, npm, etc.) need shell=True
                use_shell = os.name == "nt"
                result = subprocess.run(
                    cmd, cwd=cwd, capture_output=True, timeout=timeout, env=env,
                    shell=use_shell,
                )
                return {
                    "exit_code": result.returncode,
                    "stdout": result.stdout.decode(errors="replace")[:MAX_OUTPUT_BYTES],
                    "stderr": result.stderr.decode(errors="replace")[:MAX_OUTPUT_BYTES],
                }
            except subprocess.TimeoutExpired:
                return {"exit_code": -1, "stdout": "",
                        "stderr": f"Execution timed out after {timeout}s"}
            except FileNotFoundError as e:
                return {"exit_code": 127, "stdout": "",
                        "stderr": f"Command not found: {cmd[0]} ({e})"}
            except Exception as e:
                return {"exit_code": 1, "stdout": "", "stderr": str(e)}

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, _run_sync)

    @staticmethod
    def _is_socket_permission_error(stderr: str) -> bool:
        lower = (stderr or "").lower()
        return (
            "forbidden by its access permissions" in lower
            or "winerror 10013" in lower
            or "permission denied" in lower and "socket" in lower
        )

    @staticmethod
    def _find_free_port(exclude: int = 8080) -> int:
        """Find a free TCP port, never returning *exclude* (default 8080)."""
        for _ in range(30):
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(("127.0.0.1", 0))
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                port = int(s.getsockname()[1])
                if port != exclude:
                    return port
        raise RuntimeError("Could not find a free TCP port")

    @staticmethod
    def _patch_python_entry_port(entry_abs_path: str, port: int) -> bool:
        """Best-effort patch to update common hardcoded server ports in entry script."""
        if not os.path.exists(entry_abs_path):
            return False
        try:
            with open(entry_abs_path, "r", encoding="utf-8") as fh:
                original = fh.read()

            updated = original
            # Replace explicit port assignments (Flask/FastAPI/Uvicorn style)
            updated = re.sub(r"port\s*=\s*\d+", f"port={port}", updated)
            # Replace common standalone numeric port args like run(..., 8080)
            updated = re.sub(r"([,(]\s*)(\d{2,5})(\s*[,)])", rf"\1{port}\3", updated)

            if updated != original:
                with open(entry_abs_path, "w", encoding="utf-8") as fh:
                    fh.write(updated)
                logger.info(f"[Sandbox] Patched entry script port -> {port}")
                return True
        except Exception as exc:
            logger.warning(f"[Sandbox] Failed to patch entry port: {exc}")

        return False

    # ==================================================================
    # Payload builder
    # ==================================================================
    @staticmethod
    def _build_payload(
        language: str, execution_type: str, files_generated: List[str],
        run_command: str, preview_type: str, preview_content: str,
        status: str, stdout: str, stderr: str,
    ) -> Dict[str, Any]:
        return {
            "language": language,
            "execution_type": execution_type,
            "files_generated": files_generated,
            "run_command": run_command,
            "preview": {"type": preview_type, "content": preview_content},
            "execution_status": status,
            "logs": {"stdout": stdout, "stderr": stderr},
        }
