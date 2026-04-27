"""
Preview Generator Module

Post-processes execution results into renderable preview formats.
Handles data/visualization output (plots, tables, reports) and
serialises them into previewable artifacts.
"""

import base64
import json
import os
import re
from typing import Any, Dict, List, Optional

from loguru import logger


class PreviewGenerator:
    """
    Converts raw execution output into structured preview artifacts.

    Supported preview types:
      - text:  plain stdout/stderr
      - url:   dev-server URL
      - html:  rendered HTML content
      - image: base64 encoded image (PNG/SVG from plots)
      - json:  structured data (tables, reports)
    """

    @staticmethod
    def from_execution_result(result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Enhance a raw execution payload with richer preview artifacts
        when the output contains detectable structured data.
        """
        preview = result.get("preview", {})
        stdout = result.get("logs", {}).get("stdout", "")
        language = result.get("language", "")

        # ------ HTML output detection ------
        # If preview already has HTML content (e.g. from inline web project),
        # preserve it. Only override with stdout if stdout actually has HTML.
        if preview.get("type") == "html" and preview.get("content"):
            result["preview"] = preview
            return result
        if language == "html" or ("<html" in stdout.lower() and "</html>" in stdout.lower()):
            if stdout.strip():
                preview["type"] = "html"
                preview["content"] = stdout
            result["preview"] = preview
            return result

        # ------ JSON output detection ------
        try:
            stripped = stdout.strip()
            if stripped.startswith(("{", "[")):
                try:
                    parsed = json.loads(stripped)
                except json.JSONDecodeError as exc:
                    # Some runtimes/tools print "JSON" that contains raw backslashes
                    # (e.g., Windows paths like C:\Users\...) which becomes an invalid
                    # escape sequence in JSON (e.g., "\U" or "\u" without 4 hex digits).
                    msg = str(exc)
                    if "Invalid \\escape" in msg or "bad escape" in msg or "Invalid \\u" in msg:
                        fixed = stripped
                        # Escape backslashes that are not starting a valid JSON escape sequence.
                        fixed = re.sub(r"\\\\(?![\"\\\\/bfnrtu])", r"\\\\\\\\", fixed)
                        # Fix incomplete unicode escapes: \u followed by fewer than 4 hex digits
                        fixed = re.sub(r"\\u(?![0-9a-fA-F]{4})", r"\\\\u", fixed)
                        # Trailing backslash at end of string is always invalid in JSON
                        fixed = re.sub(r"\\\\$", r"\\\\\\\\", fixed)
                        parsed = json.loads(fixed)
                    else:
                        raise
                preview["type"] = "json"
                preview["content"] = json.dumps(parsed, indent=2)
                result["preview"] = preview
                return result
        except (json.JSONDecodeError, ValueError):
            pass

        # ------ Image file detection (matplotlib / chart output) ------
        files_generated = result.get("files_generated", [])
        sandbox_dir = result.get("_sandbox_dir", "")
        for fname in files_generated:
            if fname.lower().endswith((".png", ".jpg", ".jpeg", ".svg")):
                img_path = os.path.join(sandbox_dir, fname) if sandbox_dir else ""
                if img_path and os.path.exists(img_path):
                    with open(img_path, "rb") as f:
                        b64 = base64.b64encode(f.read()).decode()
                    ext = fname.rsplit(".", 1)[-1].lower()
                    mime = {
                        "png": "image/png",
                        "jpg": "image/jpeg",
                        "jpeg": "image/jpeg",
                        "svg": "image/svg+xml",
                    }.get(ext, "image/png")
                    preview["type"] = "image"
                    preview["content"] = f"data:{mime};base64,{b64}"
                    result["preview"] = preview
                    return result

        # ------ Default: plain text ------
        if preview.get("type") not in ("url",):
            preview["type"] = "text"
            preview["content"] = stdout or "(no output)"
        result["preview"] = preview
        return result

    @staticmethod
    def build_error_payload(
        language: str,
        error_message: str,
        files: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Build a failure preview payload for unrecoverable errors."""
        return {
            "language": language,
            "execution_type": "script",
            "files_generated": files or [],
            "run_command": "",
            "preview": {
                "type": "text",
                "content": f"EXECUTION BLOCKED: {error_message}",
            },
            "execution_status": "failure",
            "logs": {
                "stdout": "",
                "stderr": error_message,
            },
        }
